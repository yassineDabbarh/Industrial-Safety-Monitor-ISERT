
from collections import defaultdict, deque, Counter


class ComplianceAnalyzer:

    def __init__(self, history_size=5, min_votes=3):

        self.history_size = history_size
        self.min_votes = min_votes

        self.status_history = defaultdict(
            lambda: deque(maxlen=self.history_size)
        )

        self.last_status = {}

    # --------------------------------------------------------
    # CLASSIFICATION D'UNE OBSERVATION
    # --------------------------------------------------------

    def classify_observation(
        self,
        person_class,
        head_class
    ):

        # NON CONFORME uniquement si les deux detections
        # confirment l'absence de casque.
        if (
            person_class == "person_no_helmet"
            and head_class == "head"
        ):
            return "NON CONFORME"

        # CONFORME uniquement si les deux detections
        # confirment le port du casque.
        if (
            person_class == "person_with_helmet"
            and head_class == "head_with_helmet"
        ):
            return "CONFORME"

        # Detection inconnue, masquee ou contradictoire.
        # On ne declenche aucune nouvelle non-conformite.
        return "A VERIFIER"

    # --------------------------------------------------------
    # DECISION TEMPORELLE
    # --------------------------------------------------------

    def determine_status(
        self,
        stable_id,
        person_class,
        head_class
    ):

        observation = self.classify_observation(
            person_class,
            head_class
        )

        # Une detection incertaine ne modifie pas
        # l'historique et conserve le dernier statut connu.
        if observation == "A VERIFIER":

            return self.last_status.get(
                stable_id,
                "A VERIFIER"
            )

        history = self.status_history[stable_id]

        history.append(observation)

        votes = Counter(history)

        # Plusieurs observations confirment la non-conformite.
        if votes["NON CONFORME"] >= self.min_votes:

            status = "NON CONFORME"

        # Plusieurs observations confirment la conformite.
        elif (
            votes["CONFORME"] >= self.min_votes
            and votes["CONFORME"] > votes["NON CONFORME"]
        ):

            status = "CONFORME"

        # Une observation concordante de non-conformite
        # est prise en compte immediatement.
        elif observation == "NON CONFORME":

            status = "NON CONFORME"

        else:

            status = "A VERIFIER"

        self.last_status[stable_id] = status

        return status

    # --------------------------------------------------------
    # REINITIALISATION D'UNE PERSONNE
    # --------------------------------------------------------

    def reset_person(self, stable_id):

        self.status_history.pop(
            stable_id,
            None
        )

        self.last_status.pop(
            stable_id,
            None
        )

    # --------------------------------------------------------
    # RECUPERATION DU DERNIER STATUT
    # --------------------------------------------------------

    def get_status(self, stable_id):

        return self.last_status.get(
            stable_id,
            "A VERIFIER"
        )
