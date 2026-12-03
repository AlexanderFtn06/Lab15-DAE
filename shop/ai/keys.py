"""Clave del proveedor de pagos: se lee del entorno, nunca del código."""
import os

from django.core.exceptions import ImproperlyConfigured

PLACEHOLDER = "CHANGE-ME"


def payment_key():
    """Devuelve la clave del proveedor de pagos desde PAYMENT_API_KEY.

    Si la variable falta, está vacía o conserva el marcador de .env.example, lanza
    ImproperlyConfigured con un mensaje que dice qué hacer y que no repite el valor.
    Aquí no hay ningún valor por defecto ni de ejemplo.
    """
    value = os.environ.get("PAYMENT_API_KEY", "").strip()
    if not value or value == PLACEHOLDER:
        raise ImproperlyConfigured(
            "Falta PAYMENT_API_KEY: define la variable de entorno con la clave real "
            "del proveedor de pagos (pídela al proveedor; no la escribas en el código)."
        )
    return value
