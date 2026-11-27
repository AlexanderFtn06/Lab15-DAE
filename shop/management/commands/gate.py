"""La compuerta: corre las pruebas y el auditor contra la fuente activa y decide (no se toca).

    python manage.py gate --source team          # juzga tu código
    python manage.py gate --source ai --json     # juzga el de la IA; JSON para un agente o un script

Código de salida: 0 aceptar, 1 rechazar, 2 no disponible. La regla está en shop/gate.py.
"""
import json
import os
import re
import subprocess
import sys

from django.core.management.base import BaseCommand
from django.db import connection

from shop import gate, impl

ROOT = impl.BASE_DIR
FAILING = re.compile(r"^(?:FAIL|ERROR): \w+ \(([^)]+)\)", flags=re.M)
RAN = re.compile(r"^Ran (\d+) tests?", flags=re.M)


def _run(args):
    """Corre manage.py en otro proceso con la misma fuente y devuelve (código, salida, errores)."""
    env = {**os.environ, "SHOP_SOURCE": impl.SOURCE, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout, proc.stderr


def run_tests():
    """Pruebas de shop/tests: (corridas, nombres distintos que fallan). Un subTest cuenta una vez."""
    _, out, err = _run(["test", "--noinput"])
    text = out + "\n" + err
    ran = RAN.search(text)
    return (int(ran.group(1)) if ran else 0), sorted(set(FAILING.findall(text)))


def run_audit():
    """Hallazgos del auditor completo (estático y sondas), o None si no pudo correr."""
    code, out, _ = _run(["audit", "--json"])
    if code != 0:
        return None
    try:
        return json.loads(out)["findings"]
    except (ValueError, KeyError):
        return None


def why_unavailable():
    if not impl.SOURCE_DIR.is_dir():
        return f"no hay código de «{impl.SOURCE}» en esta copia (¿se borró teacher/ antes de repartir?)"
    if "shop_product" not in connection.introspection.table_names():
        return "la base no tiene las tablas de la tienda: ejecuta python manage.py migrate"
    return ""


class Command(BaseCommand):
    help = ("Compuerta sin pantalla: corre las pruebas y el auditor contra la fuente activa (--source) y "
            "decide aceptar (código 0), rechazar (1) o no disponible (2).")
    # Sin las comprobaciones de arranque: cargan shop/urls.py, que corta con código 1 si falta la fuente.
    # La compuerta lo comprueba ella misma para responder «no disponible» con su código 2.
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", help="salida en JSON, para un agente o un script")

    def handle(self, *args, **options):
        reason = why_unavailable()
        available = not reason
        tests = {"total": 0, "passed": 0, "failed": 0, "failing": []}
        findings = None
        if available:
            ran, failing = run_tests()
            tests = {"total": ran, "passed": max(ran - len(failing), 0), "failed": len(failing), "failing": failing}
            findings = run_audit()
            if not ran:
                reason = "la suite de pruebas no llegó a correr (mira la salida de python manage.py test)"
            elif findings is None:
                reason = "el auditor no pudo correr (mira la salida de python manage.py audit)"
        verdict, code = gate.verdict(available, tests["total"], tests["failed"], findings)

        if options["json"]:
            self.stdout.write(json.dumps({
                "source": impl.SOURCE, "tests": tests, "findings": findings or [],
                "verdict": verdict, "exit_code": code, "reason": reason,
            }, ensure_ascii=False, indent=2))
        else:
            self.stdout.write(f"\nCompuerta: código de {impl.SOURCE}\n")
            if verdict == "no_disponible":
                self.stdout.write(f"  no se pudo juzgar: {reason}")
            else:
                if not tests["total"]:
                    self.stdout.write(f"  pruebas     {reason}")
                else:
                    self.stdout.write(f"  pruebas     pasan {tests['passed']:>3}   fallan {tests['failed']:>3}")
                for name in tests["failing"][:8]:
                    self.stdout.write(f"              {name.removeprefix('shop.tests.')}")
                if len(tests["failing"]) > 8:
                    self.stdout.write(f"              … y {len(tests['failing']) - 8} más")
                if findings is None:
                    self.stdout.write("  auditor     no pudo correr (mira la salida de python manage.py audit)")
                else:
                    altos = sum(1 for f in findings if f["severity"] == "ALTO")
                    self.stdout.write(f"  auditor     {len(findings)} hallazgo(s), {altos} de severidad ALTA")
                    for f in sorted(findings, key=lambda f: (f["severity"] != "ALTO", f["code"], f["where"])):
                        self.stdout.write(f"              [{f['severity']:<5}] {f['code']:<10} {f['where']}")
            self.stdout.write(f"  veredicto   {verdict.upper().replace('_', ' ')} (código de salida {code})\n")
        sys.exit(code)
