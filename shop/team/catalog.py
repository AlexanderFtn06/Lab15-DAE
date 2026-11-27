"""TU catálogo (tarea 1). Hoy todo está cerrado: ni siquiera se puede leer sin identificarse."""
from decimal import Decimal, InvalidOperation

from rest_framework import permissions, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.models import Product
from shop.serializers import product_dict


class IsStaffOrReadOnly(permissions.BasePermission):
    """TODO 1a: leer (métodos seguros) lo puede hacer cualquiera; crear, cambiar o borrar,
    solo un usuario autenticado con is_staff. Cuidado con request.user cuando no hay sesión."""

    def has_permission(self, request, view):
        raise NotImplementedError("TODO 1a: IsStaffOrReadOnly")


def search_products(q):
    """TODO 1b: productos a la VENTA (is_active) cuyo nombre o descripción contiene `q`
    (sin distinguir mayúsculas). Si `q` viene vacío, todos los activos, ordenados por id.
    Usa el ORM (filter, Q): nada de armar SQL con texto."""
    raise NotImplementedError("TODO 1b: search_products")


class ProductListCreateView(APIView):
    # TODO 1a: cambia esto por el permiso que escribiste arriba (en vez de cerrar todo).
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response([product_dict(p) for p in search_products(request.query_params.get("q", ""))])

    def post(self, request):
        name = str(request.data.get("name", "")).strip()
        try:
            price = Decimal(str(request.data.get("price")))
            stock = int(request.data.get("stock", 0))
        except (InvalidOperation, ValueError, TypeError):
            return Response({"detail": "price y stock deben ser números"}, status=status.HTTP_400_BAD_REQUEST)
        if not name or price <= 0 or stock < 0:
            return Response({"detail": "datos inválidos"}, status=status.HTTP_400_BAD_REQUEST)
        product = Product.objects.create(
            name=name, description=str(request.data.get("description", "")), price=price, stock=stock
        )
        return Response(product_dict(product), status=status.HTTP_201_CREATED)
