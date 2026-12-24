
import cv2


class Visualizer:
    """
    Affichage des détections, identifiants, statuts
    et tableau de bord transparent.
    """

    def __init__(self, dashboard_alpha=0.25):
        self.dashboard_alpha = dashboard_alpha

        self.colors = {
            "CONFORME": (0, 200, 0),
            "NON CONFORME": (0, 0, 255),
            "A VERIFIER": (0, 200, 255)
        }

    def draw_person(
        self,
        frame,
        box,
        stable_id,
        status
    ):
        """
        Dessine le rectangle et l'identifiant d'une personne.
        """

        x1, y1, x2, y2 = map(int, box)

        color = self.colors.get(
            status,
            (255, 255, 255)
        )

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        label = f"ID {stable_id} - {status}"

        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.45
        thickness = 1

        (text_width, text_height), baseline = (
            cv2.getTextSize(
                label,
                font,
                scale,
                thickness
            )
        )

        label_y = max(y1 - 8, text_height + 8)

        cv2.rectangle(
            frame,
            (x1, label_y - text_height - 5),
            (x1 + text_width + 6, label_y + baseline),
            color,
            -1
        )

        cv2.putText(
            frame,
            label,
            (x1 + 3, label_y - 2),
            font,
            scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA
        )

    def draw_dashboard(
        self,
        frame,
        visible_people,
        unique_people,
        non_compliant_people,
        unknown_people,
        compliant_people,
        alert_active=False
    ):
        """
        Affiche un tableau transparent dans une zone
        qui évite autant que possible de masquer les personnes.
        """

        height, width = frame.shape[:2]

        panel_width = min(340, width - 20)
        panel_height = 145

        margin = 10

        # Position en haut à droite pour libérer la zone
        # supérieure gauche de l'image.
        x1 = max(margin, width - panel_width - margin)
        y1 = margin
        x2 = x1 + panel_width
        y2 = y1 + panel_height

        overlay = frame.copy()

        cv2.rectangle(
            overlay,
            (x1, y1),
            (x2, y2),
            (0, 0, 0),
            -1
        )

        cv2.addWeighted(
            overlay,
            self.dashboard_alpha,
            frame,
            1 - self.dashboard_alpha,
            0,
            frame
        )

        white = (255, 255, 255)
        green = (0, 220, 0)
        red = (0, 0, 255)
        orange = (0, 200, 255)

        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.48
        thickness = 1

        lines = [
            ("INDUSTRIAL SAFETY MONITOR", white),
            (f"Personnes visibles : {visible_people}", white),
            (f"Personnes uniques : {unique_people}", white),
            (f"Conformes : {compliant_people}", green),
            (f"Non conformes : {non_compliant_people}", red),
            (f"A verifier : {unknown_people}", orange)
        ]

        y = y1 + 23

        for text, color in lines:
            cv2.putText(
                frame,
                text,
                (x1 + 10, y),
                font,
                scale,
                color,
                thickness,
                cv2.LINE_AA
            )

            y += 21

        if alert_active:
            cv2.putText(
                frame,
                "ALERTE : NON-CONFORMITE DETECTEE",
                (x1 + 10, y2 - 9),
                font,
                0.42,
                red,
                1,
                cv2.LINE_AA
            )

        return frame

    def draw_frame(
        self,
        frame,
        people,
        alert_active=False
    ):
        """
        Dessine toutes les personnes et le tableau de bord.

        Chaque élément de people doit contenir :
            box
            stable_id
            status
        """

        visible = len(people)

        compliant = sum(
            p["status"] == "CONFORME" for p in people
        )

        non_compliant = sum(
            p["status"] == "NON CONFORME" for p in people
        )

        unknown = sum(
            p["status"] == "A VERIFIER" for p in people
        )

        for person in people:
            self.draw_person(
                frame,
                person["box"],
                person["stable_id"],
                person["status"]
            )

        self.draw_dashboard(
            frame,
            visible_people=visible,
            unique_people=0,
            non_compliant_people=non_compliant,
            unknown_people=unknown,
            compliant_people=compliant,
            alert_active=alert_active
        )

        return frame
