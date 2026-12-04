from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class CrmConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "crm"
    verbose_name = _("CRM")

    def ready(self):
        # Self-hosted only: sidebar entry for the Claude connector. The packaged
        # desktop app does not ship django-oauth-toolkit, so this does nothing there.
        from django.apps import apps

        if apps.is_installed("oauth2_provider"):
            from . import admin_sidebar

            admin_sidebar.install()
