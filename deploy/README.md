# Self-hosting Pipeline (pipeline.djangify.com)

Files here are the server setup for Pipeline on the Djangify VPS. The desktop app does not use
them. Written 2026-11-14.

| File | Goes to | What it does |
|---|---|---|
| `pipeline.service` | `/etc/systemd/system/` | Web app (gunicorn, port 8016) |
| `pipeline-mcp.service` | `/etc/systemd/system/` | Claude connector over HTTPS (uvicorn, port 8958) |
| `pipeline.caddy` | `/etc/caddy/sites.d/` | HTTPS, static files, connector routes. Uploaded screenshots are not served by Caddy |

`requirements-server.txt` (repo root) is the Linux install list. Keep it in step with
`requirements.txt` (the desktop list).

## First install

1. `/home/pipeline` owned by `corrison:django-devs`, mode 2775. `python3 -m venv venv`, then
   `venv/bin/pip install -r requirements-server.txt`.
2. `.env` from `.env.example`: `DEBUG=False`, `PIPELINE_SERVER=True`, `ALLOWED_HOSTS`,
   `CSRF_TRUSTED_ORIGINS`, `PRIMARY_DOMAIN`, `ALERT_EMAIL_*`, and `PIPELINE_DATA_DIR` (the folder
   holding `db/` and `media/`).
3. `venv/bin/python manage.py migrate`, `collectstatic --noinput`.
4. Copy the unit files, `systemctl daemon-reload`, enable and start `pipeline` and `pipeline-mcp`.
   Copy `pipeline.caddy`, `caddy validate`, reload Caddy.
5. Open https://pipeline.djangify.com/admin/connect-claude/ while signed in as the owner (a
   superuser) to get the connector URL, Client ID and Secret for Claude.

## Updating

Copy or pull the new code, `venv/bin/pip install -r requirements-server.txt` if it changed,
`manage.py migrate`, `collectstatic --noinput`, then `sudo systemctl restart pipeline pipeline-mcp`
(a reload does not re-read `.env` or the connector code).

## Follow-up reminders

`manage.py followup_reminders` emails the follow-ups due. It is not scheduled on the server.
