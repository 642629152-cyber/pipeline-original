# crm/oauth.py
"""Claude connector pages for the self-hosted install.

* oauth_authorization_server_metadata: RFC 8414 document Claude reads to find the
  OAuth endpoints (django-oauth-toolkit serves them under /o/ but does not
  publish this document).
* connect_claude: owner-only page that creates (or rolls) the OAuth Client ID and
  Secret to paste into Claude's custom connector, and shows the connector URL.
  The secret is hashed on save and can be shown only once, on that response.
"""
from django.contrib.auth.decorators import user_passes_test
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods

APP_NAME = "Claude (MCP connector)"
DEFAULT_REDIRECT = "https://claude.ai/api/mcp/auth_callback"


@require_GET
def oauth_authorization_server_metadata(request):
    base = f"{request.scheme}://{request.get_host()}"
    return JsonResponse(
        {
            "issuer": base,
            "authorization_endpoint": f"{base}/o/authorize/",
            "token_endpoint": f"{base}/o/token/",
            "introspection_endpoint": f"{base}/o/introspect/",
            "revocation_endpoint": f"{base}/o/revoke_token/",
            "scopes_supported": ["mcp"],
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": [
                "client_secret_post",
                "client_secret_basic",
                "none",
            ],
        }
    )


def _superuser_required(user):
    return user.is_authenticated and user.is_superuser and user.is_active


@user_passes_test(_superuser_required, login_url="/admin/login/")
@require_http_methods(["GET", "POST"])
def connect_claude(request):
    from oauth2_provider.generators import generate_client_secret
    from oauth2_provider.models import (
        get_access_token_model,
        get_application_model,
        get_grant_model,
        get_refresh_token_model,
    )

    App = get_application_model()
    app = App.objects.filter(name=APP_NAME).first()
    new_secret = None
    message = ""

    if request.method == "POST":
        action = request.POST.get("action")
        if action in ("generate", "reset"):
            new_secret = generate_client_secret()  # plaintext, hashed by DOT on save
            if app is None:
                app = App(
                    name=APP_NAME,
                    user=request.user,
                    client_type=App.CLIENT_CONFIDENTIAL,
                    authorization_grant_type=App.GRANT_AUTHORIZATION_CODE,
                    redirect_uris=DEFAULT_REDIRECT,
                    client_secret=new_secret,
                )
            else:
                app.client_secret = new_secret
                app.redirect_uris = DEFAULT_REDIRECT
                app.client_type = App.CLIENT_CONFIDENTIAL
                app.authorization_grant_type = App.GRANT_AUTHORIZATION_CODE
                app.user = request.user
            app.save()
        elif action == "disconnect" and app is not None:
            get_refresh_token_model().objects.filter(application=app).delete()
            get_access_token_model().objects.filter(application=app).delete()
            get_grant_model().objects.filter(application=app).delete()
            message = "Disconnected. Claude must sign in again."

    from django.contrib import admin

    return render(
        request,
        "crm/connect_claude.html",
        {
            **admin.site.each_context(request),
            "title": "Connect to Claude",
            "app": app,
            "client_id": app.client_id if app else None,
            "new_secret": new_secret,
            "mcp_url": f"{request.scheme}://{request.get_host()}/mcp",
            "redirect_uri": DEFAULT_REDIRECT,
            "message": message,
        },
    )
