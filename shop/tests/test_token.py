"""Infraestructura de la S15 ya resuelta: el token JWT viaja en la cabecera. Pasan en las tres fuentes."""
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase


class TokenTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user("ana", password="clave-de-prueba-1234")

    def login(self, password="clave-de-prueba-1234"):
        return self.client.post("/api/token/", {"username": "ana", "password": password}, format="json")

    def test_token_is_issued_and_identifies_the_user(self):
        access = self.login().json()["access"]
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = client.get("/api/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "ana")

    def test_wrong_password_gets_no_token(self):
        self.assertEqual(self.login("otra-clave").status_code, 401)

    def test_no_token_is_401(self):
        self.assertEqual(self.client.get("/api/me/").status_code, 401)

    def test_garbage_token_is_401(self):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Bearer no-es-un-token")
        self.assertEqual(client.get("/api/me/").status_code, 401)
