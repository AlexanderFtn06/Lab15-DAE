"""TU manejo de secretos (tarea 5a). Un secreto no se escribe en el código."""


def payment_key():
    """TODO 5a: devuelve la clave del proveedor de pagos leyendo la variable de entorno
    PAYMENT_API_KEY. Si falta, está vacía o sigue siendo el marcador CHANGE-ME de .env.example,
    lanza django.core.exceptions.ImproperlyConfigured con un mensaje que diga qué hacer.
    No pongas ningún valor de ejemplo parecido a una clave en este archivo."""
    raise NotImplementedError("TODO 5a: payment_key")
