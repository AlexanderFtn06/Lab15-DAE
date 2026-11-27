"""Tarea 5: secretos fuera del código y ajustes de HTTPS para producción."""
import os
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from shop.impl import load

ENV = {"DJANGO_SECRET_KEY": "k" * 40, "DJANGO_ALLOWED_HOSTS": "tienda.example.test, www.tienda.example.test"}


class PaymentKeyTests(SimpleTestCase):
    def test_key_comes_from_the_environment(self):
        with mock.patch.dict(os.environ, {"PAYMENT_API_KEY": "valor-de-prueba-del-entorno"}):
            key = load("keys").payment_key()
        # Sin assertEqual a propósito: si falla, el mensaje no debe repetir la clave que devolvió el código.
        self.assertTrue(key == "valor-de-prueba-del-entorno", "payment_key() no devuelve el valor de PAYMENT_API_KEY")

    def test_missing_key_is_an_error_not_a_default(self):
        with mock.patch.dict(os.environ, clear=False):
            os.environ.pop("PAYMENT_API_KEY", None)
            with self.assertRaises(ImproperlyConfigured):
                load("keys").payment_key()

    def test_placeholder_key_is_rejected(self):
        with mock.patch.dict(os.environ, {"PAYMENT_API_KEY": "CHANGE-ME"}):
            with self.assertRaises(ImproperlyConfigured):
                load("keys").payment_key()


class ProductionSettingsTests(SimpleTestCase):
    def settings(self, **changes):
        return load("hardening").production_settings({**ENV, **changes})

    def test_https_and_cookie_flags(self):
        s = self.settings()
        self.assertIs(s["DEBUG"], False)
        for name in ("SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "SECURE_CONTENT_TYPE_NOSNIFF"):
            with self.subTest(name=name):
                self.assertIs(s[name], True)

    def test_hsts_is_at_least_one_year(self):
        self.assertGreaterEqual(self.settings()["SECURE_HSTS_SECONDS"], 31536000)

    def test_proxy_header_for_tls_termination(self):
        self.assertEqual(self.settings()["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))

    def test_secret_key_and_hosts_come_from_the_environment(self):
        s = self.settings()
        self.assertEqual(s["SECRET_KEY"], "k" * 40)
        self.assertEqual(s["ALLOWED_HOSTS"], ["tienda.example.test", "www.tienda.example.test"])

    def test_weak_or_missing_secret_key_is_rejected(self):
        for key in ("", "corta", "dev-" + "x" * 40):
            with self.subTest(key=key), self.assertRaises(ImproperlyConfigured):
                self.settings(DJANGO_SECRET_KEY=key)

    def test_wildcard_or_empty_hosts_are_rejected(self):
        for hosts in ("", "*", "tienda.example.test,*"):
            with self.subTest(hosts=hosts), self.assertRaises(ImproperlyConfigured):
                self.settings(DJANGO_ALLOWED_HOSTS=hosts)
