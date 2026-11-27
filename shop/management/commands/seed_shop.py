from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from shop import seed_data
from shop.models import Order, OrderItem, Product, Review


class Command(BaseCommand):
    help = "Borra y vuelve a cargar los datos fijos de la tienda (siempre iguales)."

    def handle(self, *args, **options):
        User = get_user_model()
        Review.objects.all().delete()
        Order.objects.all().delete()
        Product.objects.all().delete()
        User.objects.filter(username__in=[u for u, _ in seed_data.USERS]).delete()
        users = {}
        for name, is_staff in seed_data.USERS:
            users[name] = User.objects.create_user(name, password=seed_data.DEMO_PASSWORD, is_staff=is_staff)
        products = [
            Product.objects.create(name=n, description=d, price=p, stock=s, is_active=a)
            for n, d, p, s, a in seed_data.PRODUCTS
        ]
        for pos, who, comment in seed_data.REVIEWS:
            Review.objects.create(product=products[pos - 1], user=users[who], comment=comment)
        order = Order.objects.create(owner=users["ana"], total=products[0].price + 2 * products[1].price)
        OrderItem.objects.create(order=order, product=products[0], quantity=1, unit_price=products[0].price)
        OrderItem.objects.create(order=order, product=products[1], quantity=2, unit_price=products[1].price)
        self.stdout.write("Tienda cargada: 3 usuarios, 6 productos (1 retirado), 2 reseñas y 1 pedido de ana.")
