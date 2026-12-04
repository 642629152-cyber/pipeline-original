from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.urls import include, path, re_path
from django.views.i18n import set_language
from django.views.static import serve

from crm import oauth as pipeline_oauth
from crm.accounts import FirstUserSetupView, PipelineLoginView, PipelinePasswordChangeView

urlpatterns = [
    path("language/", set_language, name="set_language"),
    # Claude connector (self-hosted). Must sit above admin/ so it is not swallowed by it.
    path("admin/connect-claude/", pipeline_oauth.connect_claude, name="admin_connect_claude"),
    path(
        ".well-known/oauth-authorization-server",
        pipeline_oauth.oauth_authorization_server_metadata,
        name="oauth_as_metadata",
    ),
    path("admin/", admin.site.urls),
    path("accounts/login/", PipelineLoginView.as_view(), name="login"),
    path("accounts/setup/", FirstUserSetupView.as_view(), name="setup"),
    path("accounts/password/", PipelinePasswordChangeView.as_view(), name="password_change"),
    path(
        "accounts/logout/",
        auth_views.LogoutView.as_view(next_page="login"),
        name="logout",
    ),
    path("api/research/", include("research.api_urls")),
    path("research/", include("research.urls")),
    # Uploaded screenshots hold private conversations, so they are served only
    # to a logged-in user (and regardless of DEBUG, so they also work in the
    # packaged app).
    re_path(
        r"^media/(?P<path>.*)$",
        login_required(serve),
        {"document_root": settings.MEDIA_ROOT},
    ),
    path("", include("crm.urls")),
]


# OAuth endpoints (/o/authorize, /o/token, ...) exist only where
# django-oauth-toolkit is installed (the self-hosted server).
if "oauth2_provider" in settings.INSTALLED_APPS:
    urlpatterns.insert(
        0, path("o/", include("oauth2_provider.urls", namespace="oauth2_provider"))
    )
