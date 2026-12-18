from django.apps import AppConfig


class MonitoringConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'monitoring'
    verbose_name = 'Мониторинг прибыльности'

    def ready(self):
        from . import signals  # noqa: F401  (подключаем обработчики сигналов)
