"""TUS ajustes de producción (tarea 5b): HTTPS, cookies, hosts y clave."""
from django.core.exceptions import ImproperlyConfigured

MIN_SECRET_KEY_LENGTH = 32
HSTS_SECONDS = 31536000  # un año


def production_settings(env):
    """Recibe el entorno (un diccionario) y devuelve el diccionario de ajustes de producción.

    - DJANGO_SECRET_KEY: obligatoria, de al menos 32 caracteres y que no empiece por "dev-";
      si no, lanza ImproperlyConfigured. Se devuelve como SECRET_KEY.
    - DJANGO_ALLOWED_HOSTS: lista separada por comas; vacía o con "*" lanza ImproperlyConfigured.
      Se devuelve como ALLOWED_HOSTS (lista).
    - DEBUG apagado y HTTPS: SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE y CSRF_COOKIE_SECURE
      en True; SECURE_HSTS_SECONDS de al menos un año; SECURE_CONTENT_TYPE_NOSNIFF en True;
      SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") porque la tienda irá
      detrás de un proxy que termina el TLS.

    Los mensajes de error dicen qué corregir y nunca repiten el valor recibido. Aquí no hay
    ninguna clave ni host por defecto ni de ejemplo.
    """
    secret_key = (env.get("DJANGO_SECRET_KEY") or "").strip()
    if len(secret_key) < MIN_SECRET_KEY_LENGTH or secret_key.startswith("dev-"):
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY no sirve para producción: define una clave de al menos "
            f"{MIN_SECRET_KEY_LENGTH} caracteres que no empiece por 'dev-' "
            "(pídela al gestor de secretos; no la escribas en el código)."
        )

    raw_hosts = env.get("DJANGO_ALLOWED_HOSTS") or ""
    allowed_hosts = [host.strip() for host in raw_hosts.split(",") if host.strip()]
    if not allowed_hosts or any("*" in host for host in allowed_hosts):
        raise ImproperlyConfigured(
            "DJANGO_ALLOWED_HOSTS no sirve para producción: define los dominios reales "
            "separados por comas, sin '*' y sin dejar la lista vacía."
        )

    return {
        "SECRET_KEY": secret_key,
        "ALLOWED_HOSTS": allowed_hosts,
        "DEBUG": False,
        "SECURE_SSL_REDIRECT": True,
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_CONTENT_TYPE_NOSNIFF": True,
        "SECURE_HSTS_SECONDS": HSTS_SECONDS,
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
    }
