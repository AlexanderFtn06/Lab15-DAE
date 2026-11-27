"""Compuerta sin pantalla de la tienda: el agente propone, la compuerta decide (no se toca).

Junta dos oráculos que nunca abren un navegador:

1. las pruebas de shop/tests, corridas contra la fuente activa (--source team|ai|solution);
2. el auditor (manage.py audit): la revisión estática y las sondas que actúan como otro usuario.

Este módulo es lógica pura (sin Django ni archivos): el comando shop/management/commands/gate.py corre
las pruebas y el auditor y le pide aquí el veredicto. Un hallazgo MEDIO («sin implementar») también
rechaza: lo que no está escrito todavía no se acepta.
"""

VERDICTS = {
    "aceptar": 0,        # todas las pruebas pasan y el auditor no deja ningún hallazgo
    "rechazar": 1,       # alguna prueba falla, la suite no llegó a correr o el auditor deja hallazgos
    "no_disponible": 2,  # no se puede juzgar: falta la fuente en esta copia o la base no está migrada
}


def verdict(available, tests_ran, tests_failed, findings):
    """Devuelve (veredicto, código de salida).

    available    -- False si la fuente no existe en esta copia o la base no tiene las tablas.
    tests_ran    -- cuántas pruebas corrió la suite (0 si no llegó a correr).
    tests_failed -- cuántas pruebas distintas fallaron o dieron error.
    findings     -- lista de hallazgos del auditor (None si el auditor no pudo correr).
    """
    if not available:
        return "no_disponible", VERDICTS["no_disponible"]
    if tests_ran and tests_failed == 0 and findings == []:
        return "aceptar", VERDICTS["aceptar"]
    return "rechazar", VERDICTS["rechazar"]
