
class AlertManager:
    """
    Gestion des alertes de non-conformité.

    - Évite de répéter les alertes trop fréquemment
      pour une même personne.
    - Maintient une alerte visuelle pendant une durée définie.
    """

    def __init__(
        self,
        cooldown_seconds=2.0,
        display_duration=2.5
    ):
        self.cooldown_seconds = cooldown_seconds
        self.display_duration = display_duration

        # Dernière alerte déclenchée pour chaque personne
        self.last_alert_time = {}

        # Heure de la dernière alerte globale
        self.last_global_alert_time = None

    def register_non_compliance(
        self,
        stable_id,
        timestamp_seconds
    ):
        """
        Enregistre une nouvelle alerte si le délai
        autorisé depuis la précédente est dépassé.

        Retourne True si une nouvelle alerte doit être déclenchée.
        """

        previous_time = self.last_alert_time.get(stable_id)

        if previous_time is not None:
            elapsed = timestamp_seconds - previous_time

            if elapsed <= self.cooldown_seconds:
                return False

        self.last_alert_time[stable_id] = timestamp_seconds
        self.last_global_alert_time = timestamp_seconds

        return True

    def is_alert_active(self, timestamp_seconds):
        """
        Indique si une alerte visuelle doit encore être affichée.
        """

        if self.last_global_alert_time is None:
            return False

        elapsed = timestamp_seconds - self.last_global_alert_time

        return 0 <= elapsed <= self.display_duration

    def get_alert_remaining_time(self, timestamp_seconds):
        """
        Retourne le temps restant d'affichage de l'alerte.
        """

        if not self.is_alert_active(timestamp_seconds):
            return 0.0

        elapsed = timestamp_seconds - self.last_global_alert_time

        return max(
            0.0,
            self.display_duration - elapsed
        )

    def reset(self):
        """
        Réinitialise toutes les alertes.
        """

        self.last_alert_time.clear()
        self.last_global_alert_time = None
