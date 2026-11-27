from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from shop.models import Order, OrderItem, Product

User = get_user_model()


class ShopTestCase(APITestCase):
    """Tres personas (ana y beto clientes, tienda con is_staff) y tres productos conocidos."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = User.objects.create_user("ana")
        cls.beto = User.objects.create_user("beto")
        cls.staff = User.objects.create_user("tienda", is_staff=True)
        cls.keyboard = Product.objects.create(name="Teclado", description="mecánico", price=Decimal("250.00"), stock=10)
        cls.mouse = Product.objects.create(name="Ratón", description="inalámbrico", price=Decimal("90.00"), stock=3)
        cls.hidden = Product.objects.create(name="Prototipo", price=Decimal("1.00"), stock=1, is_active=False)

    def as_user(self, user):
        client = APIClient()
        if user is not None:
            client.force_authenticate(user)
        return client

    def make_order(self, owner, product=None, quantity=1):
        product = product or self.keyboard
        order = Order.objects.create(owner=owner, total=product.price * quantity)
        OrderItem.objects.create(order=order, product=product, quantity=quantity, unit_price=product.price)
        return order
