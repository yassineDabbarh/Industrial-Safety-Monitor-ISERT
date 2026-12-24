
import csv
from pathlib import Path


class EventLogger:
    """
    Enregistre les événements de non-conformité
    dans un fichier CSV.
    """

    FIELDNAMES = [
        "ID_travailleur",
        "Horodatage_video",
        "Temps_secondes",
        "Evenement",
        "Statut"
    ]

    def __init__(self, output_dir="results/csv"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.csv_file = None
        self.file_handle = None
        self.writer = None

    def start_video(self, video_name):
        """
        Prépare un fichier CSV pour une vidéo.
        """

        self.close()

        safe_name = Path(video_name).stem
        self.csv_file = (
            self.output_dir /
            f"{safe_name}_non_conformities.csv"
        )

        self.file_handle = open(
            self.csv_file,
            mode="w",
            newline="",
            encoding="utf-8-sig"
        )

        self.writer = csv.DictWriter(
            self.file_handle,
            fieldnames=self.FIELDNAMES,
            delimiter=";"
        )

        self.writer.writeheader()
        self.file_handle.flush()

        return self.csv_file

    def log_non_compliance(
        self,
        stable_id,
        timestamp,
        elapsed_seconds,
        status="NON CONFORME"
    ):
        """
        Ajoute un événement de non-conformité au CSV.
        """

        if self.writer is None:
            raise RuntimeError(
                "Aucune vidéo initialisée. "
                "Appeler start_video() avant la journalisation."
            )

        event = {
            "ID_travailleur": stable_id,
            "Horodatage_video": timestamp,
            "Temps_secondes": round(elapsed_seconds, 3),
            "Evenement": "NON_CONFORMITE",
            "Statut": status
        }

        self.writer.writerow(event)
        self.file_handle.flush()

    def close(self):
        """
        Ferme proprement le fichier CSV.
        """

        if self.file_handle is not None:
            self.file_handle.close()

        self.file_handle = None
        self.writer = None

    def get_output_path(self):
        """
        Retourne le chemin du CSV courant.
        """

        return self.csv_file
