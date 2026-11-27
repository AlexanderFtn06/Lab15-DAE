"""Tarea 1: autorización del catálogo y búsqueda sin inyección."""
from shop.tests.helpers import ShopTestCase

NEW_PRODUCT = {"name": "Alfombrilla", "price": "19.90", "stock": 4}


class CatalogPermissionsTests(ShopTestCase):
    def test_anonymous_can_read_catalog(self):
        response = self.as_user(None).get("/api/products/")
        self.assertEqual(response.status_code, 200)
        names = [p["name"] for p in response.json()]
        self.assertEqual(names, ["Teclado", "Ratón"])  # el retirado no aparece

    def test_anonymous_cannot_create_product(self):
        response = self.as_user(None).post("/api/products/", NEW_PRODUCT, format="json")
        self.assertIn(response.status_code, (401, 403))

    def test_customer_cannot_create_product(self):
        response = self.as_user(self.ana).post("/api/products/", NEW_PRODUCT, format="json")
        self.assertEqual(response.status_code, 403)

    def test_staff_can_create_product(self):
        response = self.as_user(self.staff).post("/api/products/", NEW_PRODUCT, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name"], "Alfombrilla")


class CatalogSearchTests(ShopTestCase):
    def search(self, q):
        response = self.as_user(None).get("/api/products/", {"q": q})
        self.assertEqual(response.status_code, 200)
        return [p["name"] for p in response.json()]

    def test_search_finds_by_name_ignoring_case(self):
        self.assertEqual(self.search("tecl"), ["Teclado"])

    def test_search_finds_by_description(self):
        self.assertEqual(self.search("inalámbrico"), ["Ratón"])

    def test_search_never_returns_retired_products(self):
        self.assertEqual(self.search("Prototipo"), [])

    def test_search_with_sql_injection_returns_nothing(self):
        self.assertEqual(self.search("x') OR 1=1 --"), [])

    def test_search_with_a_quote_does_not_break(self):
        self.assertEqual(self.search("O'Neil"), [])
