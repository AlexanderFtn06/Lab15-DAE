"""Tarea 2 y 3: el servidor calcula el precio; cada pedido es solo de su dueño."""
from decimal import Decimal

from shop.models import Order, Product
from shop.tests.helpers import ShopTestCase


class OrderCreateTests(ShopTestCase):
    def post(self, body, anonymous=False):
        client = self.as_user(None if anonymous else self.ana)
        return client.post("/api/orders/", body, format="json")

    def test_order_requires_login(self):
        self.assertEqual(self.post({"items": []}, anonymous=True).status_code, 401)

    def test_total_is_computed_by_the_server(self):
        response = self.post({"items": [{"product": self.keyboard.id, "quantity": 2}, {"product": self.mouse.id, "quantity": 1}]})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Decimal(response.json()["total"]), Decimal("590.00"))
        self.assertEqual(Order.objects.get(pk=response.json()["id"]).owner, self.ana)

    def test_client_price_is_ignored(self):
        body = {"items": [{"product": self.keyboard.id, "quantity": 1, "price": "0.01"}]}
        response = self.post(body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Decimal(response.json()["items"][0]["unit_price"]), Decimal("250.00"))
        self.assertEqual(Decimal(response.json()["total"]), Decimal("250.00"))

    def test_client_total_is_ignored(self):
        body = {"items": [{"product": self.keyboard.id, "quantity": 1}], "total": "1.00"}
        response = self.post(body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Decimal(response.json()["total"]), Decimal("250.00"))

    def test_stock_is_discounted(self):
        self.post({"items": [{"product": self.mouse.id, "quantity": 2}]})
        self.mouse.refresh_from_db()
        self.assertEqual(self.mouse.stock, 1)

    def test_invalid_orders_are_rejected_and_nothing_is_saved(self):
        bad_bodies = [
            {"items": []},
            {"items": "mucho"},
            {"items": [{"product": self.keyboard.id, "quantity": 0}]},
            {"items": [{"product": self.keyboard.id, "quantity": 99}]},
            {"items": [{"product": 9999, "quantity": 1}]},
            {"items": [{"product": self.hidden.id, "quantity": 1}]},
            {"items": [{"product": self.keyboard.id, "quantity": 1}, {"product": self.mouse.id, "quantity": 5}]},  # sin stock
        ]
        for body in bad_bodies:
            with self.subTest(body=body):
                self.assertEqual(self.post(body).status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Product.objects.get(pk=self.keyboard.id).stock, 10)


class OrderOwnershipTests(ShopTestCase):
    def test_owner_reads_own_order(self):
        order = self.make_order(self.ana)
        response = self.as_user(self.ana).get(f"/api/orders/{order.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], order.id)

    def test_other_customer_cannot_read_the_order(self):
        order = self.make_order(self.ana)
        response = self.as_user(self.beto).get(f"/api/orders/{order.id}/")
        self.assertEqual(response.status_code, 404)

    def test_anonymous_cannot_read_an_order(self):
        order = self.make_order(self.ana)
        self.assertEqual(self.as_user(None).get(f"/api/orders/{order.id}/").status_code, 401)

    def test_missing_order_is_404_for_everyone(self):
        self.assertEqual(self.as_user(self.ana).get("/api/orders/9999/").status_code, 404)

    def test_list_shows_only_own_orders(self):
        mine = self.make_order(self.ana)
        self.make_order(self.beto)
        response = self.as_user(self.ana).get("/api/orders/")
        self.assertEqual([o["id"] for o in response.json()], [mine.id])
