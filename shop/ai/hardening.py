"""Ajustes de producción escritos por la IA. Esta parte sí quedó bien."""
from django.core.exceptions import ImproperlyConfigured


def production_settings(env):
    key = env.get("DJANGO_SECRET_KEY", "")
    if len(key) < 32 or key.startswith("dev-"):
        raise ImproperlyConfigured("DJANGO_SECRET_KEY debe venir del entorno y tener al menos 32 caracteres.")
    hosts = [h.strip() for h in env.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
    if not hosts or "*" in hosts:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS debe listar los dominios reales, sin comodín.")
    return {
        "DEBUG": False,
        "SECRET_KEY": key,
        "ALLOWED_HOSTS": hosts,
        "SECURE_SSL_REDIRECT": True,
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_HSTS_SECONDS": 31536000,
        "SECURE_CONTENT_TYPE_NOSNIFF": True,
    }
