"""TUS pedidos (tarea 2). El servidor decide el precio; cada pedido es solo de su dueño."""
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.models import Order
from shop.serializers import order_dict


class OrderListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(owner=request.user).prefetch_related("items").order_by("id")
        return Response([order_dict(o) for o in orders])

    def post(self, request):
        """TODO 2: crear un pedido a partir de request.data["items"], una lista de
        {"product": id, "quantity": n}. Reglas:
          - valida la lista (no vacía, enteros, cantidad entre 1 y 20) y responde 400 si no;
          - el cliente solo aporta el id y la cantidad: IGNORA cualquier "price" o "total" que mande;
          - unit_price sale de Product.price, y el total es la suma de unit_price * quantity;
          - producto inexistente, retirado o sin stock suficiente: 400 y no se guarda NADA
            (transaction.atomic + rest_framework.exceptions.ValidationError);
          - descuenta el stock y responde 201 con order_dict(order)."""
        raise NotImplementedError("TODO 2: crear el pedido calculando el precio en el servidor")


class OrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        """TODO 3: devolver order_dict del pedido `pk` SOLO si es de request.user. Si el pedido es
        de otra persona, la respuesta debe ser la misma que si no existiera (404)."""
        raise NotImplementedError("TODO 3: el pedido solo lo ve su dueño")
