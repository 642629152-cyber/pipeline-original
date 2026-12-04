"""Resource-Server auth for the HTTPS Claude connector (self-hosted only).

Same design as every other self-hosted Djangify site: Django
(django-oauth-toolkit) is the Authorization Server and issues the tokens; this
process only VERIFIES the bearer token Claude presents and resolves it to the
owner. One owner: a token not tied to an active superuser is refused.

Optional MCP_DEV_TOKEN (local testing only): a constant-time static token that
resolves to the first superuser. Leave unset on the server.
"""
import hmac
import os

from asgiref.sync import sync_to_async
from mcp.server.auth.provider import AccessToken, TokenVerifier

MCP_SCOPE = "mcp"


def _superuser():
    from django.contrib.auth import get_user_model

    return (
        get_user_model().objects.filter(is_superuser=True, is_active=True).order_by("pk").first()
    )


def _verify_sync(token: str) -> AccessToken | None:
    if not token:
        return None

    from oauth2_provider.models import get_access_token_model

    dot_token = (
        get_access_token_model().objects.filter(token=token).select_related("user").first()
    )
    if dot_token is not None:
        if not dot_token.is_valid([MCP_SCOPE]):
            return None
        user = dot_token.user
        if user is None or not user.is_active or not user.is_superuser:
            return None
        return AccessToken(
            token=token,
            client_id=str(getattr(dot_token.application, "client_id", "") or ""),
            scopes=dot_token.scope.split() if dot_token.scope else [],
            expires_at=int(dot_token.expires.timestamp()) if dot_token.expires else None,
            subject=str(user.pk),
        )

    expected = os.environ.get("MCP_DEV_TOKEN", "").strip()
    if expected and hmac.compare_digest(token, expected):
        user = _superuser()
        if user is not None:
            return AccessToken(
                token=token, client_id="dev-token", scopes=[MCP_SCOPE],
                expires_at=None, subject=str(user.pk),
            )
    return None


class DjangoOAuthTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        return await sync_to_async(_verify_sync, thread_sensitive=True)(token)


def http_settings() -> dict:
    """Extra FastMCP constructor arguments for the HTTPS transport."""
    from mcp.server.auth.settings import AuthSettings
    from mcp.server.transport_security import TransportSecuritySettings
    from pydantic import AnyHttpUrl

    issuer = os.environ.get("MCP_OAUTH_ISSUER", "http://localhost:8000")
    resource = os.environ.get("MCP_RESOURCE_URL", "http://localhost:8957/mcp")
    allowed = [h.strip() for h in os.environ.get("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    return dict(
        stateless_http=True,
        json_response=True,
        streamable_http_path="/mcp",
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=bool(allowed),
            allowed_hosts=allowed,
            allowed_origins=[],
        ),
        token_verifier=DjangoOAuthTokenVerifier(),
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(issuer),
            resource_server_url=AnyHttpUrl(resource),
            required_scopes=[MCP_SCOPE],
        ),
    )
