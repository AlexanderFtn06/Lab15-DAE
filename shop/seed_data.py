"""Datos fijos y ficticios de la tienda. Las claves de los usuarios son de práctica, no reales."""
from decimal import Decimal

DEMO_PASSWORD = "demo-1234-ficticia"
USERS = [("ana", False), ("beto", False), ("tienda", True)]
# nombre, descripción, precio, stock, activo
PRODUCTS = [
    ("Teclado mecánico", "Switches rojos, formato 75%", Decimal("249.90"), 12, True),
    ("Ratón inalámbrico", "Sensor óptico de 4000 DPI", Decimal("89.50"), 30, True),
    ("Monitor 24 pulgadas", "Full HD, 75 Hz", Decimal("699.00"), 5, True),
    ("Cámara web", "1080p con micrófono", Decimal("159.00"), 8, True),
    ("Auriculares O'Neil", "Diadema cerrada", Decimal("120.00"), 15, True),
    ("Prototipo interno", "NO está a la venta: producto retirado", Decimal("1.00"), 1, False),
]
# posición del producto (desde 1), usuario, comentario
REVIEWS = [
    (1, "ana", "Muy buen teclado, lo recomiendo."),
    (1, "beto", "<script>alert('xss-demo')</script> Llegó rápido."),
]
