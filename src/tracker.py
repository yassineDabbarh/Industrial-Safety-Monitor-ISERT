
from collections import defaultdict
import cv2
import numpy as np


class IdentityTracker:
    """
    Gestion des identités stables inspirée de la V18.

    ByteTrack fournit les identifiants techniques.
    Cette classe construit des identifiants logiques persistants
    en combinant mouvement, géométrie et apparence.
    """

    def __init__(
        self,
        fps,
        history_size=5,
        min_votes=3,
        head_zone_ratio=0.45,
        max_head_score=0.85,
        duplicate_iou=0.80,
        identity_memory_seconds=60.0,
        max_normalized_distance=5.0,
        min_reidentification_score=0.16,
    ):
        self.fps = max(1.0, float(fps))

        self.history_size = history_size
        self.min_votes = min_votes
        self.head_zone_ratio = head_zone_ratio
        self.max_head_score = max_head_score
        self.duplicate_iou = duplicate_iou

        self.identity_memory_seconds = identity_memory_seconds
        self.identity_memory_frames = max(
            1, int(identity_memory_seconds * self.fps)
        )

        self.max_normalized_distance = max_normalized_distance
        self.min_reidentification_score = min_reidentification_score

        self.identities = {}
        self.next_stable_id = 1
        self.track_to_stable = {}
        self.status_history = defaultdict(list)

    # ---------------------------------------------------------
    # 1. OUTILS GEOMETRIQUES
    # ---------------------------------------------------------

    @staticmethod
    def calculate_iou(a, b):
        ax1, ay1, ax2, ay2 = map(float, a)
        bx1, by1, bx2, by2 = map(float, b)

        ix1 = max(ax1, bx1)
        iy1 = max(ay1, by1)
        ix2 = min(ax2, bx2)
        iy2 = min(ay2, by2)

        intersection_width = max(0.0, ix2 - ix1)
        intersection_height = max(0.0, iy2 - iy1)
        intersection = intersection_width * intersection_height

        area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
        area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)

        union = area_a + area_b - intersection

        return intersection / union if union > 0.0 else 0.0

    @staticmethod
    def center_of(box):
        x1, y1, x2, y2 = box
        return np.array(
            [(x1 + x2) / 2.0, (y1 + y2) / 2.0],
            dtype=np.float32,
        )

    @staticmethod
    def size_of(box):
        x1, y1, x2, y2 = box
        return max(1.0, x2 - x1), max(1.0, y2 - y1)

    # ---------------------------------------------------------
    # 2. APPARENCE
    # ---------------------------------------------------------

    @staticmethod
    def appearance_signature(frame, box):
        x1, y1, x2, y2 = map(int, box)
        h, w = frame.shape[:2]

        crop_y1 = int(y1 + 0.20 * max(1, y2 - y1))
        crop_y2 = int(y1 + 0.75 * max(1, y2 - y1))

        crop_x1 = max(0, min(w - 1, x1))
        crop_x2 = max(0, min(w, x2))
        crop_y1 = max(0, min(h - 1, crop_y1))
        crop_y2 = max(crop_y1 + 1, min(h, crop_y2))

        crop = frame[crop_y1:crop_y2, crop_x1:crop_x2]

        if crop.size == 0:
            return None

        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)

        hist = cv2.calcHist(
            [hsv],
            [0, 1],
            None,
            [16, 8],
            [0, 180, 0, 256],
        )

        cv2.normalize(hist, hist)

        return hist.flatten()

    @staticmethod
    def appearance_similarity(sig_a, sig_b):
        if sig_a is None or sig_b is None:
            return 0.5

        similarity = cv2.compareHist(
            sig_a.astype(np.float32),
            sig_b.astype(np.float32),
            cv2.HISTCMP_CORREL,
        )

        return float(np.clip((similarity + 1.0) / 2.0, 0.0, 1.0))

    # ---------------------------------------------------------
    # 3. SUPPRESSION DES DOUBLONS
    # ---------------------------------------------------------

    def remove_duplicate_people(self, people):
        kept = []

        for person in sorted(
            people,
            key=lambda p: p["confidence"],
            reverse=True,
        ):
            duplicate = False

            for existing in kept:
                iou = self.calculate_iou(
                    person["box"],
                    existing["box"],
                )

                if iou >= self.duplicate_iou:
                    duplicate = True
                    break

            if not duplicate:
                kept.append(person)

        return kept

    # ---------------------------------------------------------
    # 4. ASSOCIATION TETE-PERSONNE
    # ---------------------------------------------------------

    def associate_heads_to_people(self, people, head_detections):
        assignments = {
            i: "unknown" for i in range(len(people))
        }

        candidates = []

        for person_index, person in enumerate(people):
            px1, py1, px2, py2 = person["box"]

            pw = max(1.0, px2 - px1)
            ph = max(1.0, py2 - py1)
            pcx = (px1 + px2) / 2.0

            for head_index, head in enumerate(head_detections):
                hx1, hy1, hx2, hy2 = head["box"]

                hcx = (hx1 + hx2) / 2.0
                hcy = (hy1 + hy2) / 2.0

                inside_upper_zone = (
                    px1 <= hcx <= px2
                    and py1 <= hcy <= py1 + self.head_zone_ratio * ph
                )

                if not inside_upper_zone:
                    continue

                horizontal = abs(hcx - pcx) / pw
                vertical = abs(hcy - (py1 + 0.18 * ph)) / ph

                score = horizontal + vertical

                if score <= self.max_head_score:
                    candidates.append(
                        (score, person_index, head_index)
                    )

        candidates.sort(key=lambda x: x[0])

        used_people = set()
        used_heads = set()

        for _, person_index, head_index in candidates:
            if person_index in used_people:
                continue

            if head_index in used_heads:
                continue

            assignments[person_index] = (
                head_detections[head_index]["class"]
            )

            used_people.add(person_index)
            used_heads.add(head_index)

        return assignments

    # ---------------------------------------------------------
    # 5. PREDICTION DU MOUVEMENT
    # ---------------------------------------------------------

    def predict_center(self, info, current_frame):
        elapsed = max(
            0,
            current_frame - info["last_frame"],
        )

        elapsed_for_prediction = min(elapsed, 30)

        return (
            info["center"]
            + info["velocity"] * elapsed_for_prediction
        )

    # ---------------------------------------------------------
    # 6. SCORE DE REIDENTIFICATION
    # ---------------------------------------------------------

    def reidentification_score(
        self,
        person,
        info,
        current_frame,
    ):
        predicted = self.predict_center(info, current_frame)
        current = self.center_of(person["box"])

        distance = float(np.linalg.norm(current - predicted))

        pw, ph = self.size_of(person["box"])
        old_w, old_h = info["size"]

        scale = max(
            1.0,
            (pw + ph + old_w + old_h) / 4.0,
        )

        normalized_distance = distance / scale

        predicted_box = [
            predicted[0] - old_w / 2.0,
            predicted[1] - old_h / 2.0,
            predicted[0] + old_w / 2.0,
            predicted[1] + old_h / 2.0,
        ]

        overlap = self.calculate_iou(
            person["box"],
            predicted_box,
        )

        visual = self.appearance_similarity(
            person["appearance"],
            info["appearance"],
        )

        if (
            normalized_distance > self.max_normalized_distance
            and overlap < 0.02
        ):
            return -1.0

        distance_score = max(
            0.0,
            1.0 - normalized_distance / self.max_normalized_distance,
        )

        geometry = 0.65 * overlap + 0.35 * distance_score

        return 0.55 * geometry + 0.45 * visual

    # ---------------------------------------------------------
    # 7. ATTRIBUTION DES IDENTIFIANTS STABLES
    # ---------------------------------------------------------

    def assign_stable_ids(self, people, frame, current_frame):

        # 1. Expiration des identités anciennes.
        expired = [
            stable_id
            for stable_id, info in self.identities.items()
            if (
                current_frame - info["last_frame"]
                > self.identity_memory_frames
            )
        ]

        for stable_id in expired:
            del self.identities[stable_id]

        valid_ids = set(self.identities)

        for track_id, stable_id in list(
            self.track_to_stable.items()
        ):
            if stable_id not in valid_ids:
                del self.track_to_stable[track_id]

        assigned = {}
        used_stable_ids = set()

        # 2. Continuité ByteTrack avec vérification spatiale.
        for index, person in enumerate(people):
            track_id = person["track_id"]

            if track_id < 0 or track_id not in self.track_to_stable:
                continue

            stable_id = self.track_to_stable[track_id]
            info = self.identities.get(stable_id)

            if info is None or stable_id in used_stable_ids:
                continue

            elapsed = current_frame - info["last_frame"]

            if elapsed <= 0 or elapsed > self.identity_memory_frames:
                continue

            predicted = self.predict_center(info, current_frame)
            current = self.center_of(person["box"])

            distance = float(np.linalg.norm(current - predicted))

            pw, ph = self.size_of(person["box"])
            ow, oh = info["size"]

            scale = max(
                1.0,
                (pw + ph + ow + oh) / 4.0,
            )

            normalized_distance = distance / scale

            predicted_box = [
                predicted[0] - ow / 2.0,
                predicted[1] - oh / 2.0,
                predicted[0] + ow / 2.0,
                predicted[1] + oh / 2.0,
            ]

            overlap = self.calculate_iou(
                person["box"],
                predicted_box,
            )

            if elapsed <= max(1, int(1.0 * self.fps)) and (
                normalized_distance <= 2.2 or overlap >= 0.05
            ):
                assigned[index] = stable_id
                used_stable_ids.add(stable_id)

        # 3. Construire les scores de réidentification.
        remaining_indices = [
            i for i in range(len(people))
            if i not in assigned
        ]

        available_ids = [
            sid
            for sid, info in self.identities.items()
            if (
                sid not in used_stable_ids
                and 0 < current_frame - info["last_frame"]
                <= self.identity_memory_frames
            )
        ]

        candidate_scores = {}

        for row, index in enumerate(remaining_indices):
            person = people[index]

            for col, stable_id in enumerate(available_ids):
                info = self.identities[stable_id]

                elapsed = current_frame - info["last_frame"]

                predicted = self.predict_center(info, current_frame)
                current = self.center_of(person["box"])

                distance = float(np.linalg.norm(current - predicted))

                pw, ph = self.size_of(person["box"])
                ow, oh = info["size"]

                scale = max(
                    1.0,
                    (pw + ph + ow + oh) / 4.0,
                )

                normalized_distance = distance / scale

                predicted_box = [
                    predicted[0] - ow / 2.0,
                    predicted[1] - oh / 2.0,
                    predicted[0] + ow / 2.0,
                    predicted[1] + oh / 2.0,
                ]

                overlap = self.calculate_iou(
                    person["box"],
                    predicted_box,
                )

                distance_gate = min(
                    6.0,
                    self.max_normalized_distance
                    + 0.12 * (elapsed / max(1.0, self.fps)),
                )

                if normalized_distance > distance_gate and overlap < 0.01:
                    continue

                score = self.reidentification_score(
                    person,
                    info,
                    current_frame,
                )

                if score < 0:
                    distance_score = max(
                        0.0,
                        1.0 - normalized_distance / distance_gate,
                    )

                    visual = self.appearance_similarity(
                        person["appearance"],
                        info["appearance"],
                    )

                    geometry = (
                        0.65 * overlap + 0.35 * distance_score
                    )

                    score = 0.55 * geometry + 0.45 * visual

                score -= min(
                    0.10,
                    0.015 * (elapsed / max(1.0, self.fps)),
                )

                if (
                    person["track_id"] >= 0
                    and info.get("last_track_id", -1)
                    == person["track_id"]
                ):
                    score += 0.04

                if score >= self.min_reidentification_score:
                    candidate_scores[(row, col)] = score

        # 4. Association un-à-un déterministe.
        matched_pairs = []

        if remaining_indices and available_ids and candidate_scores:
            ranked_candidates = sorted(
                (
                    (r, c, score)
                    for (r, c), score in candidate_scores.items()
                ),
                key=lambda item: (
                    -item[2],
                    item[0],
                    item[1],
                ),
            )

            chosen_rows = set()
            chosen_cols = set()

            for r, c, score in ranked_candidates:
                if r in chosen_rows or c in chosen_cols:
                    continue

                chosen_rows.add(r)
                chosen_cols.add(c)

                matched_pairs.append((r, c, score))

        for row, col, score in matched_pairs:
            index = remaining_indices[row]
            stable_id = available_ids[col]

            if (
                index not in assigned
                and stable_id not in used_stable_ids
            ):
                assigned[index] = stable_id
                used_stable_ids.add(stable_id)

        # 5. Récupération spatiale de secours.
        still_unassigned = [
            i for i in range(len(people))
            if i not in assigned
        ]

        still_available = [
            sid
            for sid, info in self.identities.items()
            if (
                sid not in used_stable_ids
                and 0 < current_frame - info["last_frame"]
                <= max(1, int(2.0 * self.fps))
            )
        ]

        rescue_candidates = []

        for index in still_unassigned:
            person = people[index]

            current_center = self.center_of(person["box"])
            pw, ph = self.size_of(person["box"])

            for stable_id in still_available:
                info = self.identities[stable_id]

                elapsed = current_frame - info["last_frame"]

                predicted = self.predict_center(
                    info,
                    current_frame,
                )

                distance = float(
                    np.linalg.norm(current_center - predicted)
                )

                ow, oh = info["size"]

                scale = max(
                    1.0,
                    (pw + ph + ow + oh) / 4.0,
                )

                normalized_distance = distance / scale

                width_ratio = pw / max(1.0, ow)
                height_ratio = ph / max(1.0, oh)

                size_ok = (
                    0.45 <= width_ratio <= 2.20
                    and 0.45 <= height_ratio <= 2.20
                )

                if normalized_distance <= 1.80 and size_ok:
                    visual = self.appearance_similarity(
                        person["appearance"],
                        info["appearance"],
                    )

                    rescue_score = (
                        0.75 * (
                            1.0 - normalized_distance / 1.80
                        )
                        + 0.25 * visual
                        - 0.02 * (elapsed / max(1.0, self.fps))
                    )

                    rescue_candidates.append(
                        (rescue_score, index, stable_id)
                    )

        rescue_candidates.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        rescue_used_people = set()
        rescue_used_ids = set()

        for rescue_score, index, stable_id in rescue_candidates:
            if index in assigned or index in rescue_used_people:
                continue

            if (
                stable_id in used_stable_ids
                or stable_id in rescue_used_ids
            ):
                continue

            assigned[index] = stable_id
            rescue_used_people.add(index)
            rescue_used_ids.add(stable_id)
            used_stable_ids.add(stable_id)

        # 6. Création des nouvelles identités.
        new_identity_order = sorted(
            (
                i for i in range(len(people))
                if i not in assigned
            ),
            key=lambda i: (
                float(self.center_of(people[i]["box"])[0]),
                float(self.center_of(people[i]["box"])[1]),
            ),
        )

        for index in new_identity_order:
            assigned[index] = self.next_stable_id
            used_stable_ids.add(self.next_stable_id)
            self.next_stable_id += 1

        # 7. Mise à jour de la mémoire.
        for index, person in enumerate(people):
            stable_id = assigned[index]

            center = self.center_of(person["box"])
            size = self.size_of(person["box"])
            appearance = person["appearance"]

            old = self.identities.get(stable_id)

            if old is not None:
                elapsed = max(
                    1,
                    current_frame - old["last_frame"],
                )

                measured_velocity = (
                    center - old["center"]
                ) / elapsed

                velocity = (
                    0.65 * old["velocity"]
                    + 0.35 * measured_velocity
                )

                if (
                    old["appearance"] is not None
                    and appearance is not None
                ):
                    appearance = (
                        0.85 * old["appearance"]
                        + 0.15 * appearance
                    )

                    cv2.normalize(appearance, appearance)

            else:
                velocity = np.array(
                    [0.0, 0.0],
                    dtype=np.float32,
                )

            self.identities[stable_id] = {
                "box": person["box"],
                "center": center,
                "size": size,
                "velocity": velocity,
                "appearance": appearance,
                "last_frame": current_frame,
                "last_track_id": person["track_id"],
            }

            track_id = person["track_id"]

            if track_id >= 0:
                self.track_to_stable[track_id] = stable_id

        return assigned
