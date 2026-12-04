# crm/alerts.py
"""Error alerts for the self-hosted install.

Unhandled errors are emailed through one central alert mailbox (ALERT_EMAIL_*),
independent of this app's own mail settings, so an alert still arrives when the
app's SMTP is broken. Same handler every other self-hosted Djangify site uses.

It does nothing unless ALERT_EMAIL_HOST_USER is set, so the packaged desktop app
never tries to send mail. It fails silently by design: prove any change with a
real test send (see knowledge/vps-map.md in the brain).
"""
import logging

from django.utils.log import AdminEmailHandler


class DisallowedHostFilter(logging.Filter):
    """Drop DisallowedHost errors (internet scanners) so they don't flood the inbox."""

    def filter(self, record):
        if record.exc_info:
            from django.core.exceptions import DisallowedHost

            if record.exc_info[0] is DisallowedHost:
                return False
        return True


class CentralAdminEmailHandler(AdminEmailHandler):
    def emit(self, record):
        from django.conf import settings as s

        if not getattr(s, "ALERT_EMAIL_HOST_USER", ""):
            return
        super().emit(record)

    def connection(self):
        from django.conf import settings as s
        from django.core.mail import get_connection

        return get_connection(
            backend="django.core.mail.backends.smtp.EmailBackend",
            host=s.ALERT_EMAIL_HOST,
            port=s.ALERT_EMAIL_PORT,
            username=s.ALERT_EMAIL_HOST_USER,
            password=s.ALERT_EMAIL_HOST_PASSWORD,
            use_tls=s.ALERT_EMAIL_USE_TLS,
            fail_silently=True,
            # Fires inside error handling for any 500: cap it so a stalled
            # mailbox connection cannot hang the request that triggered it.
            timeout=10,
        )
