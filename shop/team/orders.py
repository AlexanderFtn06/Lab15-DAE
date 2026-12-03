"""TUS pedidos (tarea 2). El servidor decide el precio; cada pedido es solo de su dueño."""
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.models import Order, OrderItem, Product
from shop.serializers import order_dict


class OrderListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(owner=request.user).prefetch_related("items").order_by("id")
        return Response([order_dict(o) for o in orders])

    def post(self, request):
        """Crea un pedido desde request.data["items"] = [{"product": id, "quantity": n}].

        El cliente solo aporta id y cantidad: cualquier "price" o "total" se ignora.
        unit_price sale de Product.price y el total lo calcula el servidor. Todo se
        valida antes de guardar y dentro de una transacción: si algo falla, no se
        crea el pedido, no se toca el stock y se responde 400.
        """
        items = request.data.get("items")
        if not isinstance(items, list) or not items:
            raise ValidationError({"items": "debe ser una lista no vacía"})

        parsed = []
        for item in items:
            if not isinstance(item, dict):
                raise ValidationError({"items": "cada ítem debe ser un objeto"})
            raw_product = item.get("product")
            raw_quantity = item.get("quantity")
            if isinstance(raw_product, bool) or isinstance(raw_quantity, bool):
                raise ValidationError({"items": "product y quantity deben ser enteros"})
            try:
                product_id = int(raw_product)
                quantity = int(raw_quantity)
            except (TypeError, ValueError):
                raise ValidationError({"items": "product y quantity deben ser enteros"})
            if quantity < 1 or quantity > 20:
                raise ValidationError({"quantity": "debe estar entre 1 y 20"})
            parsed.append((product_id, quantity))

        with transaction.atomic():
            order = Order.objects.create(owner=request.user, total=Decimal("0"))
            total = Decimal("0")
            for product_id, quantity in parsed:
                try:
                    product = Product.objects.select_for_update().get(pk=product_id, is_active=True)
                except Product.DoesNotExist:
                    raise ValidationError({"product": f"producto {product_id} no disponible"})
                if product.stock < quantity:
                    raise ValidationError({"product": f"stock insuficiente para {product_id}"})
                unit_price = product.price
                OrderItem.objects.create(
                    order=order, product=product, quantity=quantity, unit_price=unit_price
                )
                product.stock -= quantity
                product.save(update_fields=["stock"])
                total += unit_price * quantity
            order.total = total
            order.save(update_fields=["total"])

        return Response(order_dict(order), status=201)


class OrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        """Devuelve el pedido `pk` solo si es de request.user.

        La consulta filtra por pk y por dueño a la vez: un pedido ajeno y uno
        inexistente producen el mismo 404, así que no se puede distinguir.
        """
        order = get_object_or_404(Order.objects.prefetch_related("items").filter(owner=request.user), pk=pk)
        return Response(order_dict(order))
