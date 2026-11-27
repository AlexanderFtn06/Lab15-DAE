"""Diccionarios de salida compartidos por las tres fuentes (no se tocan)."""


def product_dict(product):
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": str(product.price),
        "stock": product.stock,
    }


def order_dict(order):
    return {
        "id": order.id,
        "total": str(order.total),
        "items": [
            {"product": i.product_id, "quantity": i.quantity, "unit_price": str(i.unit_price)}
            for i in order.items.all()
        ],
    }
