"""TUS ajustes de producción (tarea 5b): HTTPS, cookies, hosts y clave."""


def production_settings(env):
    """TODO 5b: recibe el entorno (un diccionario) y devuelve el diccionario de ajustes de producción.
      - DJANGO_SECRET_KEY: obligatoria, de al menos 32 caracteres y que no empiece por "dev-";
        si no, lanza ImproperlyConfigured. Se devuelve como SECRET_KEY.
      - DJANGO_ALLOWED_HOSTS: lista separada por comas; vacía o con "*" lanza ImproperlyConfigured.
        Se devuelve como ALLOWED_HOSTS (lista).
      - DEBUG apagado y HTTPS: SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE y CSRF_COOKIE_SECURE
        en True; SECURE_HSTS_SECONDS de al menos un año; SECURE_CONTENT_TYPE_NOSNIFF en True;
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") porque la tienda irá
        detrás de un proxy que termina el TLS."""
    raise NotImplementedError("TODO 5b: production_settings")
