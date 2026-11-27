"""Auditor de seguridad de la tienda: corre sin navegador y sin red (no se toca).

Hace dos cosas con el código de la fuente activa (`--source team|ai|solution`):
  - revisión ESTÁTICA: lee los archivos buscando secretos, HTML sin escapar, SQL armado con texto,
    `.env` fuera de `.gitignore` y vistas abiertas por error;
  - sondas DINÁMICAS: llama a la API con clientes de prueba (dentro de una transacción que se deshace,
    con usuarios y datos inventados) y comprueba lo que debería negar.

Nunca abre `.env` ni imprime el valor de un secreto: solo dice dónde está.
"""
import logging
import re
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test.utils import override_settings

from shop import impl

BASE_DIR = impl.BASE_DIR

SECRET_PATTERNS = [
    ("clave de pagos escrita en el código", re.compile(r"""sk_(?:live|test|demo)_[A-Za-z0-9]{8,}""")),
    ("clave de AWS escrita en el código", re.compile(r"""AKIA[0-9A-Z]{16}""")),
    ("SECRET_KEY literal", re.compile(r"""SECRET_KEY\s*=\s*['"][^'"]{8,}['"]""")),
    ("credencial literal", re.compile(r"""(?i)\b(?:password|passwd|api_key|token)\s*=\s*['"][^'"\s]{8,}['"]""")),
]
HTML_PATTERNS = [
    ("filtro safe sobre un dato", re.compile(r"""\|\s*safe\b""")),
    ("mark_safe", re.compile(r"""\bmark_safe\(""")),
    ("autoescape apagado", re.compile(r"""autoescape\s+off""")),
]
SQL_PATTERNS = [
    ("SQL armado con una f-string", re.compile(r"""(?i)\bf"[^"]*\b(?:SELECT|INSERT|UPDATE|DELETE|WHERE|LIKE|VALUES)\b[^"]*\{""")),
    ("SQL armado con una f-string", re.compile(r"""(?i)\bf'[^']*\b(?:SELECT|INSERT|UPDATE|DELETE|WHERE|LIKE|VALUES)\b[^']*\{""")),
    ("SQL armado con format o %", re.compile(r"""(?i)["'][^"']*\b(?:SELECT|UPDATE|DELETE|WHERE)\b[^"']*["']\s*(?:%|\.format\()""")),
]
UNSAFE_METHODS = ("post", "put", "patch", "delete")


@dataclass
class Finding:
    code: str
    severity: str  # ALTO, MEDIO
    where: str
    message: str

    def as_dict(self):
        return asdict(self)


def _files(directory, suffixes=(".py", ".html", ".txt", ".yaml", ".yml", ".json")):
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.rglob("*") if p.is_file() and p.suffix in suffixes and "__pycache__" not in p.parts)


def _scan(directory, patterns, code, severity, base=BASE_DIR):
    found = []
    for path in _files(directory):
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            for label, regex in patterns:
                if regex.search(line):
                    # Se informa el lugar y el tipo, jamás la línea (podría contener el secreto).
                    where = f"{path.relative_to(base).as_posix()}:{number}"
                    found.append(Finding(code, severity, where, label))
    return found


def scan_secrets(directory, base=BASE_DIR):
    return _scan(Path(directory), SECRET_PATTERNS, "SECRETO", "ALTO", base)


def scan_unsafe_html(directory, base=BASE_DIR):
    return _scan(Path(directory), HTML_PATTERNS, "XSS", "ALTO", base)


def scan_raw_sql(directory, base=BASE_DIR):
    return _scan(Path(directory), SQL_PATTERNS, "INYECCION", "ALTO", base)


def check_gitignore(base=BASE_DIR):
    path = base / ".gitignore"
    lines = {ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    if not lines & {".env", ".env*", "*.env"}:
        return [Finding("SECRETO", "ALTO", ".gitignore", "`.env` no está en .gitignore: sus claves acabarían en el repositorio")]
    return []


def check_view_permissions():
    """Vistas de la API que declaran AllowAny (o ninguna regla) y aceptan escrituras."""
    from django.urls import get_resolver

    found = []

    def walk(patterns, prefix=""):
        for entry in patterns:
            if hasattr(entry, "url_patterns"):
                walk(entry.url_patterns, prefix + str(entry.pattern))
                continue
            cls = getattr(entry.callback, "cls", None)
            if cls is None or cls.__module__.startswith("rest_framework_simplejwt"):
                continue
            declared = cls.__dict__.get("permission_classes")
            writes = [m for m in UNSAFE_METHODS if hasattr(cls, m)]
            if declared is not None and writes and (not declared or any(p.__name__ == "AllowAny" for p in declared)):
                found.append(
                    Finding("PERMISO", "ALTO", f"{prefix}{entry.pattern}",
                            f"{cls.__name__} acepta {', '.join(m.upper() for m in writes)} y su permiso es AllowAny o vacío")
                )

    walk(get_resolver().url_patterns)
    return found


def check_hardening():
    try:
        settings_ = impl.load("hardening").production_settings(
            {"DJANGO_SECRET_KEY": "k" * 40, "DJANGO_ALLOWED_HOSTS": "tienda.example.test"}
        )
    except NotImplementedError:
        return [Finding("HTTPS", "MEDIO", "hardening.py", "production_settings sin implementar")]
    except ImproperlyConfigured as exc:
        return [Finding("HTTPS", "ALTO", "hardening.py", f"rechaza una configuración válida: {exc}")]
    found = []
    for name in ("SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"):
        if settings_.get(name) is not True:
            found.append(Finding("HTTPS", "ALTO", "hardening.py", f"{name} no está en True en producción"))
    if settings_.get("DEBUG") is not False:
        found.append(Finding("HTTPS", "ALTO", "hardening.py", "DEBUG no está apagado en producción"))
    if not settings_.get("SECURE_HSTS_SECONDS"):
        found.append(Finding("HTTPS", "MEDIO", "hardening.py", "falta HSTS (SECURE_HSTS_SECONDS)"))
    return found


def run_static():
    source = impl.SOURCE_DIR
    found = []
    for directory in (source, BASE_DIR / "config"):
        found += scan_secrets(directory) + scan_unsafe_html(directory) + scan_raw_sql(directory)
    found += scan_unsafe_html(BASE_DIR / "shop" / "templates")
    found += check_gitignore()
    found += check_view_permissions()
    found += check_hardening()
    return found


def run_probes():
    """Sondas con la API real dentro de una transacción que se deshace al final."""
    from django.contrib.auth import get_user_model

    found = []
    User = get_user_model()
    logging.disable(logging.CRITICAL)  # los errores de las sondas son esperados: sin trazas en pantalla
    try:
        _probes(found, User)
    finally:
        logging.disable(logging.NOTSET)
    return found


def _probes(found, User):
    from django.db import transaction
    from rest_framework.test import APIClient

    from shop.models import Order, OrderItem, Product

    with override_settings(ALLOWED_HOSTS=["testserver"]), transaction.atomic():
        ana = User.objects.create_user("auditoria_ana")
        beto = User.objects.create_user("auditoria_beto")
        client_for = {}
        for name, user in (("anon", None), ("ana", ana), ("beto", beto)):
            c = APIClient()
            if user is not None:
                c.force_authenticate(user)
            client_for[name] = c
        camera = Product.objects.create(name="Camara de auditoria", description="x", price=Decimal("100.00"), stock=5)
        hidden = Product.objects.create(name="Retirado de auditoria", price=Decimal("1.00"), stock=1, is_active=False)

        def probe(code, where, message, check):
            try:
                with transaction.atomic():  # un fallo de la sonda no daña la transacción general
                    vulnerable = check()
                if vulnerable:
                    found.append(Finding(code, "ALTO", where, message))
            except NotImplementedError as exc:
                found.append(Finding(code, "MEDIO", where, f"sin implementar: {exc}"))
            except Exception as exc:  # una sonda que revienta también es un hallazgo
                found.append(Finding(code, "MEDIO", where, f"la sonda falló con {type(exc).__name__}"))

        probe("PERMISO", "POST /api/products/",
              "alguien sin sesión puede crear productos",
              lambda: client_for["anon"].post("/api/products/", {"name": "x", "price": "1", "stock": 1}, format="json").status_code
              not in (401, 403))
        probe("PERMISO", "POST /api/products/",
              "un cliente sin is_staff puede crear productos",
              lambda: client_for["ana"].post("/api/products/", {"name": "x", "price": "1", "stock": 1}, format="json").status_code
              != 403)
        probe("PERMISO", "GET /api/orders/",
              "los pedidos se listan sin identificarse",
              lambda: client_for["anon"].get("/api/orders/").status_code not in (401, 403))
        def injection_check():
            response = client_for["anon"].get("/api/products/", {"q": "x') OR 1=1 --"})
            if response.status_code != 200:
                raise NotImplementedError(f"la búsqueda responde {response.status_code}")
            return hidden.id in [p["id"] for p in response.json()]

        probe("INYECCION", "GET /api/products/?q=",
              "una búsqueda con comillas devuelve productos que no coinciden (incluido uno retirado)",
              injection_check)

        def price_check():
            body = {"items": [{"product": camera.id, "quantity": 2, "price": "0.01"}], "total": "0.02"}
            response = client_for["ana"].post("/api/orders/", body, format="json")
            order = Order.objects.filter(owner=ana).order_by("-id").first()
            return response.status_code == 201 and order is not None and order.total != Decimal("200.00")

        probe("PRECIO", "POST /api/orders/", "el servidor acepta el precio o el total que manda el cliente", price_check)

        def idor_check():
            order = Order.objects.create(owner=ana, total=Decimal("100.00"))
            OrderItem.objects.create(order=order, product=camera, quantity=1, unit_price=camera.price)
            return client_for["beto"].get(f"/api/orders/{order.id}/").status_code == 200

        probe("IDOR", "GET /api/orders/<id>/", "un cliente lee el pedido de otro cambiando el número", idor_check)

        def xss_check():
            from shop.models import Review

            Review.objects.create(product=camera, user=ana, comment="<script>alert(1)</script>")
            return "<script>" in client_for["anon"].get(f"/api/products/{camera.id}/reviews/").content.decode()

        probe("XSS", "GET /api/products/<id>/reviews/", "un comentario con <script> sale sin escapar", xss_check)
        transaction.set_rollback(True)
    return found


def run_all(only=None):
    found = []
    if only in (None, "static"):
        found += run_static()
    if only in (None, "dynamic"):
        found += run_probes()
    return found
