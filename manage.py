#!/usr/bin/env python
"""Punto de entrada de Django.

Añade una opción propia, `--source {team,ai,solution}`, que elige qué código se ejecuta
(el tuyo, el de la IA o la solución del docente) en cualquier comando:

    python manage.py test --source ai
    python manage.py audit --source team
"""
import os
import sys


def _take_source(argv):
    """Quita `--source X` de argv y lo deja en SHOP_SOURCE antes de que arranque Django."""
    for i, arg in enumerate(argv):
        if arg == "--source" and i + 1 < len(argv):
            os.environ["SHOP_SOURCE"] = argv[i + 1]
            del argv[i : i + 2]
            return
        if arg.startswith("--source="):
            os.environ["SHOP_SOURCE"] = arg.split("=", 1)[1]
            del argv[i]
            return


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    _take_source(sys.argv)
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
