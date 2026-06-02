from django.apps import AppConfig


class QueriesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.queries"
    verbose_name = "Consultation Log"

    def ready(self):
        import apps.queries.signals  # noqa: F401
