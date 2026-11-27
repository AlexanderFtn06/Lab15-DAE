"""Elige de quién es el código que corre: el tuyo, el de la IA o la solución del docente.

`SHOP_SOURCE` lo fija `manage.py --source ...` (por defecto, `team`). Cada fuente es un paquete con
los mismos módulos: catalog, orders, reviews, keys y hardening.
"""
import importlib
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PACKAGES = {"team": "shop.team", "ai": "shop.ai", "solution": "teacher.solution"}
SOURCE = os.environ.get("SHOP_SOURCE", "team")
if SOURCE not in PACKAGES:
    raise SystemExit(f"--source debe ser uno de {sorted(PACKAGES)}, no «{SOURCE}»")
SOURCE_DIR = BASE_DIR.joinpath(*PACKAGES[SOURCE].split("."))


def load(name):
    if not SOURCE_DIR.is_dir():
        raise SystemExit(f"No hay código de «{SOURCE}»: falta {SOURCE_DIR} (¿se borró teacher/ antes de repartir?)")
    return importlib.import_module(f"{PACKAGES[SOURCE]}.{name}")
