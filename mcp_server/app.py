"""ASGI entrypoint for the HTTPS Claude connector (self-hosted only).

Run from the repo root (same folder as manage.py):

    PIPELINE_MCP_HTTP=1 uvicorn mcp_server.app:app --host 127.0.0.1 --port 8958

It serves the SAME tools as the desktop stdio server (mcp_server/server.py), over
streamable HTTP with OAuth. Env: MCP_OAUTH_ISSUER (the site's https address),
MCP_RESOURCE_URL (its /mcp address), MCP_ALLOWED_HOSTS (optional host allowlist).
"""
import os

os.environ["PIPELINE_MCP_HTTP"] = "1"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from starlette.requests import Request  # noqa: E402
from starlette.responses import JSONResponse  # noqa: E402
from starlette.routing import Route  # noqa: E402

from mcp_server.server import mcp  # noqa: E402


async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "pipeline-mcp"})


app = mcp.streamable_http_app()
app.router.routes.append(Route("/health", health, methods=["GET"]))
