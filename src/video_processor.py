
from pathlib import Path
from collections import defaultdict

import cv2
from ultralytics import YOLO

from src.tracker import IdentityTracker
from src.compliance import ComplianceAnalyzer
from src.alerts import AlertManager
from src.logger import EventLogger
from src.visualization import Visualizer


# ============================================================
# CONFIGURATION GENERALE
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = ROOT / "models" / "best.pt"

VIDEOS_DIR = ROOT / "videos"
OUTPUT_VIDEO_DIR = ROOT / "results" / "videos"
OUTPUT_CSV_DIR = ROOT / "results" / "csv"
OUTPUT_LOG_DIR = ROOT / "results" / "logs"

CONF = 0.25
IMGSZ = 416

HISTORY_SIZE = 5
MIN_VOTES = 3

HEAD_ZONE_RATIO = 0.45
MAX_HEAD_SCORE = 0.85
DUPLICATE_IOU = 0.80

MIN_TRACK_CONFIRMATION_FRAMES = 3
MIN_PERSON_CONFIDENCE = 0.30

IDENTITY_MEMORY_SECONDS = 60.0
MAX_NORMALIZED_DISTANCE = 5.00
MIN_REIDENTIFICATION_SCORE = 0.16

NON_COMPLIANT_GAP_SECONDS = 2.0

BOX_THICKNESS = 2
LABEL_SCALE = 0.36
DASHBOARD_ALPHA = 0.25


# ============================================================
# TRAITEMENT VIDEO
# ============================================================

class VideoProcessor:

    def __init__(self):

        self.model = None

        self.tracker = None
        self.compliance = None
        self.alert_manager = None
        self.visualizer = None
        self.logger = None

        self.class_names = {}
        self.person_class_ids = []
        self.head_class_ids = []

        self.track_confirmation = {}

        self.seen_stable_ids = set()
        self.ever_non_compliant_ids = set()
        self.last_non_compliant_frame = {}

        self.frame_number = 0
        self.fps = 25.0

        self.tracker_config_path = (
            OUTPUT_LOG_DIR / "bytetrack_v18.yaml"
        )

        self._create_directories()
        self._create_tracker_config()

    # --------------------------------------------------------
    # PREPARATION
    # --------------------------------------------------------

    def _create_directories(self):

        for directory in (
            OUTPUT_VIDEO_DIR,
            OUTPUT_CSV_DIR,
            OUTPUT_LOG_DIR,
        ):
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

    def _create_tracker_config(self):

        tracker_config = """tracker_type: bytetrack
track_high_thresh: 0.25
track_low_thresh: 0.10
new_track_thresh: 0.35
track_buffer: 450
match_thresh: 0.85
fuse_score: True
"""

        self.tracker_config_path.write_text(
            tracker_config,
            encoding="utf-8",
        )

    def _load_model(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {MODEL_PATH}"
            )

        self.model = YOLO(str(MODEL_PATH))

        names = self.model.names

        if isinstance(names, dict):
            self.class_names = names
        else:
            self.class_names = {
                i: name
                for i, name in enumerate(names)
            }

        required_classes = {
            "head_with_helmet",
            "head",
            "person_with_helmet",
            "person_no_helmet",
        }

        available_classes = set(
            self.class_names.values()
        )

        missing = required_classes - available_classes

        if missing:
            raise ValueError(
                "Classes manquantes dans le modèle : "
                + ", ".join(sorted(missing))
            )

        self.person_class_ids = [
            class_id
            for class_id, name in self.class_names.items()
            if name in (
                "person_with_helmet",
                "person_no_helmet",
            )
        ]

        self.head_class_ids = [
            class_id
            for class_id, name in self.class_names.items()
            if name in (
                "head_with_helmet",
                "head",
            )
        ]

        print("\n===== MODELE CHARGE =====")
        print(f"Modèle : {MODEL_PATH}")
        print(f"Classes : {self.class_names}")

    # --------------------------------------------------------
    # INITIALISATION DES MODULES POUR UNE VIDEO
    # --------------------------------------------------------

    def _initialize_modules(self):

        self.tracker = IdentityTracker(
            fps=self.fps,
            history_size=HISTORY_SIZE,
            min_votes=MIN_VOTES,
            head_zone_ratio=HEAD_ZONE_RATIO,
            max_head_score=MAX_HEAD_SCORE,
            duplicate_iou=DUPLICATE_IOU,
            identity_memory_seconds=IDENTITY_MEMORY_SECONDS,
            max_normalized_distance=MAX_NORMALIZED_DISTANCE,
            min_reidentification_score=MIN_REIDENTIFICATION_SCORE,
        )

        self.compliance = ComplianceAnalyzer(
            history_size=HISTORY_SIZE,
            min_votes=MIN_VOTES,
        )

        self.alert_manager = AlertManager(
            cooldown_seconds=2.0,
            display_duration=2.5,
        )

        self.visualizer = Visualizer(
            dashboard_alpha=DASHBOARD_ALPHA
        )

        self.track_confirmation = {}

        self.seen_stable_ids = set()
        self.ever_non_compliant_ids = set()
        self.last_non_compliant_frame = {}

        self.frame_number = 0

    # --------------------------------------------------------
    # EXTRACTION DES PERSONNES
    # --------------------------------------------------------

    def _detect_people(self, frame):

        results = self.model.track(
            frame,
            persist=True,
            tracker=str(self.tracker_config_path),
            classes=self.person_class_ids,
            conf=CONF,
            imgsz=IMGSZ,
            agnostic_nms=True,
            verbose=False,
        )

        people = []

        if not results:
            return people

        result = results[0]

        if result.boxes is None:
            return people

        boxes = result.boxes

        if len(boxes) == 0:
            return people

        xyxy = boxes.xyxy.cpu().numpy()
        classes = boxes.cls.cpu().numpy()
        confidences = boxes.conf.cpu().numpy()

        if boxes.id is not None:
            track_ids = (
                boxes.id.cpu().numpy().astype(int)
            )
        else:
            track_ids = [-1] * len(xyxy)

        for box, class_id, confidence, track_id in zip(
            xyxy,
            classes,
            confidences,
            track_ids,
        ):

            class_id = int(class_id)

            person = {
                "box": box.tolist(),
                "track_id": int(track_id),
                "class": self.class_names[class_id],
                "confidence": float(confidence),
                "appearance": self.tracker.appearance_signature(
                    frame,
                    box.tolist(),
                ),
            }

            people.append(person)

        people = self.tracker.remove_duplicate_people(
            people
        )

        return people

    # --------------------------------------------------------
    # CONFIRMATION TEMPORELLE DES PISTES
    # --------------------------------------------------------

    def _confirm_tracks(self, people):

        confirmed_people = []

        for person in people:

            track_id = person["track_id"]
            confidence = person["confidence"]

            if track_id < 0:
                continue

            if confidence < MIN_PERSON_CONFIDENCE:
                continue

            previous = self.track_confirmation.get(
                track_id
            )

            if (
                previous is not None
                and previous[1] == self.frame_number - 1
            ):
                count = previous[0] + 1
            else:
                count = 1

            self.track_confirmation[track_id] = (
                count,
                self.frame_number,
            )

            if count >= MIN_TRACK_CONFIRMATION_FRAMES:
                confirmed_people.append(person)

        expired_tracks = [
            track_id
            for track_id, (_, last_frame)
            in self.track_confirmation.items()
            if self.frame_number - last_frame > 30
        ]

        for track_id in expired_tracks:
            del self.track_confirmation[track_id]

        return confirmed_people

    # --------------------------------------------------------
    # DETECTION DES TETES
    # --------------------------------------------------------

    def _detect_heads(self, frame):

        results = self.model.predict(
            frame,
            classes=self.head_class_ids,
            conf=CONF,
            imgsz=IMGSZ,
            verbose=False,
        )

        head_detections = []

        if not results:
            return head_detections

        result = results[0]

        if result.boxes is None:
            return head_detections

        for box in result.boxes:

            coordinates = (
                box.xyxy[0].cpu().numpy().tolist()
            )

            class_id = int(box.cls[0].item())
            confidence = float(box.conf[0].item())

            head_detections.append({
                "box": coordinates,
                "class": self.class_names[class_id],
                "confidence": confidence,
            })

        return head_detections

    # --------------------------------------------------------
    # HORODATAGE
    # --------------------------------------------------------

    @staticmethod
    def _format_timestamp(elapsed_seconds):

        hours = int(elapsed_seconds // 3600)

        minutes = int(
            (elapsed_seconds % 3600) // 60
        )

        seconds = elapsed_seconds % 60

        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{seconds:06.3f}"
        )

    # --------------------------------------------------------
    # ENREGISTREMENT DES NON-CONFORMITES
    # --------------------------------------------------------

    def _register_non_compliance(
        self,
        stable_id,
        elapsed_seconds,
    ):

        previous_frame = (
            self.last_non_compliant_frame.get(stable_id)
        )

        grace_frames = max(
            1,
            int(NON_COMPLIANT_GAP_SECONDS * self.fps),
        )

        should_log = (
            previous_frame is None
            or (
                self.frame_number - previous_frame
                > grace_frames
            )
        )

        self.ever_non_compliant_ids.add(stable_id)

        if should_log:

            timestamp = self._format_timestamp(
                elapsed_seconds
            )

            self.logger.log_non_compliance(
                stable_id=stable_id,
                timestamp=timestamp,
                elapsed_seconds=elapsed_seconds,
                status="NON CONFORME",
            )

            self.alert_manager.register_non_compliance(
                stable_id,
                elapsed_seconds,
            )

        self.last_non_compliant_frame[
            stable_id
        ] = self.frame_number

    # --------------------------------------------------------
    # ANALYSE ET VISUALISATION D'UNE IMAGE
    # --------------------------------------------------------

    def _process_frame(self, frame):

        people = self._detect_people(frame)

        people = self._confirm_tracks(people)

        head_detections = self._detect_heads(frame)

        head_assignments = (
            self.tracker.associate_heads_to_people(
                people,
                head_detections,
            )
        )

        stable_assignments = (
            self.tracker.assign_stable_ids(
                people,
                frame,
                self.frame_number,
            )
        )

        visible_people = []

        current_non_compliant = set()
        current_unknown = set()
        current_compliant = set()

        elapsed_seconds = (
            self.frame_number / self.fps
        )

        for index, person in enumerate(people):

            stable_id = stable_assignments[index]

            head_class = head_assignments.get(
                index,
                "unknown",
            )

            status = self.compliance.determine_status(
                stable_id,
                person["class"],
                head_class,
            )

            person_for_display = {
                "box": person["box"],
                "stable_id": stable_id,
                "status": status,
            }

            visible_people.append(
                person_for_display
            )

            self.seen_stable_ids.add(stable_id)

            if status == "NON CONFORME":

                current_non_compliant.add(stable_id)

                self._register_non_compliance(
                    stable_id,
                    elapsed_seconds,
                )

            elif status == "CONFORME":

                current_compliant.add(stable_id)

            else:

                current_unknown.add(stable_id)

        # Dessiner les personnes.
        for person in visible_people:

            self.visualizer.draw_person(
                frame,
                person["box"],
                person["stable_id"],
                person["status"],
            )

        # Tableau de bord semi-transparent.
        self.visualizer.draw_dashboard(
            frame=frame,
            visible_people=len(visible_people),
            unique_people=len(self.seen_stable_ids),
            non_compliant_people=len(current_non_compliant),
            unknown_people=len(current_unknown),
            compliant_people=len(current_compliant),
            alert_active=bool(current_non_compliant),
        )

        return frame

    # --------------------------------------------------------
    # TRAITEMENT PRINCIPAL D'UNE VIDEO
    # --------------------------------------------------------

    def process_video(self, video_path):

        video_path = Path(video_path)

        if not video_path.exists():
            raise FileNotFoundError(
                f"Vidéo introuvable : {video_path}"
            )

        print("\n" + "=" * 60)
        print(f"TRAITEMENT : {video_path.name}")
        print("=" * 60)

        self._load_model()

        capture = cv2.VideoCapture(
            str(video_path)
        )

        if not capture.isOpened():
            raise RuntimeError(
                f"Impossible d'ouvrir : {video_path}"
            )

        fps = capture.get(cv2.CAP_PROP_FPS)

        self.fps = (
            float(fps)
            if fps and fps > 0
            else 25.0
        )

        width = int(
            capture.get(cv2.CAP_PROP_FRAME_WIDTH)
        )

        height = int(
            capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

        total_frames = int(
            capture.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        output_path = (
            OUTPUT_VIDEO_DIR
            / f"{video_path.stem}_monitor.mp4"
        )

        fourcc = cv2.VideoWriter_fourcc(
            *"mp4v"
        )

        writer = cv2.VideoWriter(
            str(output_path),
            fourcc,
            self.fps,
            (width, height),
        )

        if not writer.isOpened():
            capture.release()

            raise RuntimeError(
                f"Impossible de créer la vidéo : {output_path}"
            )

        self._initialize_modules()

        self.logger = EventLogger(
            output_dir=OUTPUT_CSV_DIR
        )

        self.logger.start_video(
            video_path.name
        )

        print(f"FPS : {self.fps:.2f}")
        print(f"Résolution : {width} x {height}")
        print(f"Images prévues : {total_frames}")
        print("Début du traitement...\n")

        try:

            while True:

                success, frame = capture.read()

                if not success:
                    break

                self.frame_number += 1

                processed_frame = self._process_frame(
                    frame
                )

                writer.write(processed_frame)

                if self.frame_number % 50 == 0:

                    if total_frames > 0:
                        progress = (
                            100.0
                            * self.frame_number
                            / total_frames
                        )

                        print(
                            f"Images : {self.frame_number}"
                            f"/{total_frames} "
                            f"({progress:.1f} %)"
                        )
                    else:
                        print(
                            f"Images traitées : {self.frame_number}"
                        )

        finally:

            capture.release()
            writer.release()

            if self.logger is not None:
                self.logger.close()

        print("\n===== RESULTAT DU TRAITEMENT =====")

        print(
            f"Images traitées : {self.frame_number}"
        )

        print(
            f"Travailleurs uniques : "
            f"{len(self.seen_stable_ids)}"
        )

        print(
            f"Travailleurs non conformes : "
            f"{len(self.ever_non_compliant_ids)}"
        )

        print(
            f"Identifiants détectés : "
            f"{sorted(self.seen_stable_ids)}"
        )

        print(f"Vidéo générée : {output_path}")

        print(
            f"CSV généré : "
            f"{self.logger.get_output_path()}"
        )

        return output_path


# ============================================================
# POINT D'ENTREE
# ============================================================

if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Industrial Safety Monitor - "
            "Détection et suivi des casques"
        )
    )

    parser.add_argument(
        "--video",
        type=str,
        required=True,
        help="Chemin de la vidéo à analyser",
    )

    args = parser.parse_args()

    processor = VideoProcessor()

    processor.process_video(
        args.video
    )
