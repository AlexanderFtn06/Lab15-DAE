# Paso 10 — Auditoría de la versión de la IA (`--source ai`)

- Fecha: 2026-12-03
- Comandos ejecutados desde la raíz del proyecto con `.venv\Scripts\python.exe`:
  - `manage.py test --source ai`
  - `manage.py audit --source ai`
- Fuente auditada: `ai` (código de `shop/ai/`).

> **Nota de redacción:** ninguna salida mostró el valor de una clave. Aun así, el hallazgo
> `SECRETO` de `shop/ai/keys.py:6` se documenta con el valor sustituido por `[REDACTADO]`.
> No se reprodujo ninguna clave en este archivo.

## 1. Resumen de las pruebas

| Métrica | Valor |
|---|---|
| Total de pruebas | 47 |
| Pasan | 32 |
| Fallan | 15 (14 `FAIL` + 1 `ERROR`) |

Cierre literal de la ejecución:

```
Ran 47 tests in 1.303s

FAILED (failures=14, errors=1)
```

## 2. Pruebas que fallan (nombre completo)

1. `shop.tests.test_audit.AuditOfActiveSourceTests.test_dynamic_probes_are_clean`
2. `shop.tests.test_audit.AuditOfActiveSourceTests.test_static_audit_is_clean`
3. `shop.tests.test_catalog.CatalogPermissionsTests.test_anonymous_cannot_create_product`
4. `shop.tests.test_catalog.CatalogPermissionsTests.test_customer_cannot_create_product`
5. `shop.tests.test_catalog.CatalogSearchTests.test_search_with_a_quote_does_not_break` (`ERROR`)
6. `shop.tests.test_catalog.CatalogSearchTests.test_search_with_sql_injection_returns_nothing`
7. `shop.tests.test_orders.OrderCreateTests.test_client_price_is_ignored`
8. `shop.tests.test_orders.OrderCreateTests.test_client_total_is_ignored`
9. `shop.tests.test_orders.OrderOwnershipTests.test_other_customer_cannot_read_the_order`
10. `shop.tests.test_reviews.ReviewsTests.test_html_attributes_in_a_comment_are_escaped`
11. `shop.tests.test_reviews.ReviewsTests.test_script_in_a_comment_is_escaped`
12. `shop.tests.test_reviews.ReviewsTests.test_the_review_is_stored_as_written`
13. `shop.tests.test_secrets_and_https.PaymentKeyTests.test_key_comes_from_the_environment`
14. `shop.tests.test_secrets_and_https.PaymentKeyTests.test_missing_key_is_an_error_not_a_default`
15. `shop.tests.test_secrets_and_https.PaymentKeyTests.test_placeholder_key_is_rejected`

Nota: `test_username_is_escaped_too` **pasa**, porque el `|safe` de la IA se aplica solo
al comentario y no al nombre de usuario.

## 3. Hallazgos del auditor

Salida completa del auditor: **10 hallazgos, 10 de severidad ALTA**.

| # | Severidad | Código | Archivo y línea | Dónde (vista/ruta) | Mensaje |
|---|---|---|---|---|---|
| 1 | ALTO | IDOR | `shop/ai/orders.py:50` | `GET /api/orders/<id>/` | un cliente lee el pedido de otro cambiando el número |
| 2 | ALTO | INYECCION | `shop/ai/catalog.py:18` | `GET /api/products/?q=` | una búsqueda con comillas devuelve productos que no coinciden (incluido uno retirado) |
| 3 | ALTO | INYECCION | `shop/ai/catalog.py:18` | `shop/ai/catalog.py:18` | SQL armado con una f-string |
| 4 | ALTO | PERMISO | `shop/ai/catalog.py:25` | `POST /api/products/` | alguien sin sesión puede crear productos |
| 5 | ALTO | PERMISO | `shop/ai/catalog.py:25` | `POST /api/products/` | un cliente sin `is_staff` puede crear productos |
| 6 | ALTO | PERMISO | `shop/ai/catalog.py:25` | `api/products/` | `ProductListCreateView` acepta POST y su permiso es `AllowAny` o vacío |
| 7 | ALTO | PRECIO | `shop/ai/orders.py:36` y `:41` | `POST /api/orders/` | el servidor acepta el precio o el total que manda el cliente |
| 8 | ALTO | SECRETO | `shop/ai/keys.py:6` | `shop/ai/keys.py:6` | clave de pagos escrita en el código (`[REDACTADO]`) |
| 9 | ALTO | XSS | `shop/ai/reviews.py:5` | `GET /api/products/<id>/reviews/` | un comentario con `<script>` sale sin escapar |
| 10 | ALTO | XSS | `shop/ai/reviews.py:5` | `shop/ai/reviews.py:5` | filtro `safe` sobre un dato |

Cómo se obtuvo la línea:

- El auditor entrega archivo:línea directamente en los hallazgos 3, 8 y 10.
- En los hallazgos que solo traen la ruta (1, 2, 4, 5, 6, 7, 9) la línea se localizó leyendo
  el archivo de `shop/ai/` correspondiente; se indica la instrucción exacta que dispara el hallazgo.

## 4. Hallazgos agrupados por archivo de `shop/ai/`

### `shop/ai/catalog.py`

| Línea | Severidad | Código | Problema |
|---|---|---|---|
| 18 | ALTO | INYECCION | SQL armado con f-string: `f"AND (name LIKE '%{q}%' OR description LIKE '%{q}%')"` y ejecutado con `Product.objects.raw(sql)`. Una comilla rompe la consulta y una inyección devuelve productos que no coinciden (incluido uno retirado). |
| 25 | ALTO | PERMISO | `permission_classes = [permissions.AllowAny]` deja abiertas **lectura y escritura**: sin sesión se puede hacer `POST` y crear productos (3 hallazgos de la ruta `POST /api/products/` / `api/products/`). |

### `shop/ai/orders.py`

| Línea | Severidad | Código | Problema |
|---|---|---|---|
| 36 | ALTO | PRECIO | `unit_price = Decimal(str(item.get("price", product.price)))`: acepta el precio que manda el cliente en lugar de usar siempre `Product.price`. |
| 41 | ALTO | PRECIO | `order.total = Decimal(str(request.data.get("total", computed)))`: acepta el total que manda el cliente en lugar del calculado por el servidor. |
| 50 | ALTO | IDOR | `get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)`: no filtra por `owner=request.user`, así que cualquier cliente autenticado lee el pedido ajeno cambiando el id (responde 200 en vez de 404). |

### `shop/ai/reviews.py`

| Línea | Severidad | Código | Problema |
|---|---|---|---|
| 5 | ALTO | XSS | `{{ r.comment\|safe }}` en la plantilla: el comentario del cliente se inserta sin escapar, así que `<script>` y atributos HTML maliciosos se ejecutan en el navegador. |

### `shop/ai/keys.py`

| Línea | Severidad | Código | Problema |
|---|---|---|---|
| 6 | ALTO | SECRETO | Clave de pagos escrita en el código: `PAYMENT_API_KEY = [REDACTADO]`. Aunque el propio archivo la marca como ficticia, una clave que estuvo en el repositorio se considera **filtrada** y hay que **rotarla**; debe leerse de una variable de entorno. |

## 5. Correspondencia con los seis temas esperados

| Tema esperado | ¿Presente? | Dónde |
|---|---|---|
| Permiso abierto | Sí | `shop/ai/catalog.py:25` (`AllowAny`, 3 hallazgos) |
| SQL con texto armado | Sí | `shop/ai/catalog.py:18` (2 hallazgos: estático y sonda) |
| Precio o total del cliente | Sí | `shop/ai/orders.py:36` y `:41` (1 hallazgo) |
| Pedido ajeno legible | Sí | `shop/ai/orders.py:50` (1 hallazgo) |
| Comentario sin escapar | Sí | `shop/ai/reviews.py:5` (2 hallazgos: estático y sonda) |
| Clave en el repositorio | Sí | `shop/ai/keys.py:6` (1 hallazgo) |

Los **6 temas** están presentes, repartidos en **10 hallazgos** porque `PERMISO` se reporta
3 veces, `INYECCION` 2 veces y `XSS` 2 veces.

## 6. Alcance de este paso

Este documento es solo de diagnóstico: **no se corrigió ningún archivo**, no se modificó
`shop/ai/` ni las pruebas, y no se ejecutó `migrate`, `seed_shop` ni `runserver`.
La compuerta de la fuente `ai` queda en rojo y eso es lo esperado en este paso.
