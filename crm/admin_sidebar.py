"""Admin sidebar entry for the Claude connector (self-hosted install).

Same approach as every other self-hosted Djangify site: wrap admin.site.get_app_list so
the theme (Adminita) renders an "MCP CONNECTOR" section with a "Connect to Claude" link,
exactly like the built-in sections. The raw "Django OAuth Toolkit" section is hidden,
because the Connect page replaces it. Does nothing where django-oauth-toolkit is not
installed (the desktop app).
"""
from django.contrib import admin
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext as _


def install():
    site = admin.site
    if getattr(site, "_pipeline_sidebar_patched", False):
        return
    original = site.get_app_list

    def get_app_list(request, app_label=None):
        app_list = list(original(request, app_label))
        try:
            app_list = [a for a in app_list if a.get("app_label") != "oauth2_provider"]
            if getattr(request, "user", None) and request.user.is_superuser and app_label is None:
                url = reverse("admin_connect_claude")
                app_list.append(
                    {
                        "name": _("MCP CONNECTOR"),
                        "app_label": "mcp_connector",
                        "app_url": url,
                        "has_module_perms": True,
                        "models": [
                            {
                                "name": _("Connect to Claude"),
                                "object_name": "ConnectClaude",
                                "perms": {"add": False, "change": False, "delete": False, "view": True},
                                "admin_url": url,
                                "add_url": None,
                                "view_only": True,
                            }
                        ],
                    }
                )
                app_list.sort(key=lambda a: (a.get("name") or "").lower())
        except NoReverseMatch:
            pass
        except Exception:
            pass  # cosmetic: never let the sidebar break the admin
        return app_list

    site.get_app_list = get_app_list
    site._pipeline_sidebar_patched = True
