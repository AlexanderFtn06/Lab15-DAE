"""El auditor: debe funcionar y, sobre el código activo, no encontrar nada. No se tocan estas pruebas."""
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import TestCase

from shop import auditoria, impl
from shop.tests.helpers import ShopTestCase


class AuditorWorksTests(TestCase):
    """Pasan siempre: demuestran que el auditor sí detecta lo que busca (no se puede 'aprobar' rompiéndolo)."""

    def scan(self, scanner, filename, text):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, filename).write_text(text, encoding="utf-8")
            return scanner(tmp, base=Path(tmp))

    def test_detects_a_planted_fake_key_without_printing_it(self):
        found = self.scan(auditoria.scan_secrets, "x.py", 'KEY = "sk_demo_abcdefgh12345678"\n')
        self.assertEqual([f.code for f in found], ["SECRETO"])
        self.assertNotIn("abcdefgh", str(found))

    def test_detects_safe_filter_and_mark_safe(self):
        self.assertTrue(self.scan(auditoria.scan_unsafe_html, "t.html", "{{ comentario|safe }}\n"))
        self.assertTrue(self.scan(auditoria.scan_unsafe_html, "v.py", "return mark_safe(texto)\n"))

    def test_detects_sql_built_with_an_fstring(self):
        self.assertTrue(self.scan(auditoria.scan_raw_sql, "q.py", 'sql = f"SELECT * FROM t WHERE a = \'{q}\'"\n'))

    def test_clean_code_has_no_findings(self):
        self.assertEqual(self.scan(auditoria.scan_secrets, "ok.py", 'KEY = os.environ["KEY"]\n'), [])

    def test_api_uses_header_tokens_not_session_cookies(self):
        classes = settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
        self.assertNotIn("rest_framework.authentication.SessionAuthentication", classes)
        self.assertIn(
            "rest_framework.permissions.IsAuthenticated", settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"])

    def test_gitignore_keeps_env_out_of_the_repo(self):
        self.assertEqual(auditoria.check_gitignore(), [])


class AuditOfActiveSourceTests(ShopTestCase):
    """El código activo (--source) debe salir limpio de la auditoría completa."""

    def test_static_audit_is_clean(self):
        self.assertEqual([f.as_dict() for f in auditoria.run_static()], [], f"fuente: {impl.SOURCE}")

    def test_dynamic_probes_are_clean(self):
        self.assertEqual([f.as_dict() for f in auditoria.run_probes()], [], f"fuente: {impl.SOURCE}")
