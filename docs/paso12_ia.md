# Paso 12 — Revisión de `shop/ai/` con las cinco preguntas del diff

- Fecha: 2026-12-03
- Método: leer cada archivo de `shop/ai/` y responder por escrito las cinco preguntas de `AGENTS.md`.
- `git log -- shop/ai` muestra un único commit que introdujo todo `shop/ai/` (`a3a8ad7`), y `git status --porcelain -- shop/ai` y `git diff HEAD -- shop/ai` están vacíos: no hay cambios pendientes. Por eso, tal como indica el paso, **se trata el contenido completo de cada archivo como el diff** (todas sus líneas son «añadidas»).
- No se modificó ningún archivo de `shop/ai/`, `shop/tests/` ni configuración. Solo se creó este documento.
- La clave de `shop/ai/keys.py:6` aparece como `[REDACTADO]`. No se abrió ningún `.env`.

## Las cinco preguntas (textuales de `AGENTS.md`)

> 1. ¿Toda vista dice **quién puede** usarla, y qué métodos? ¿Algún `AllowAny` cubre también las escrituras?
> 2. ¿Algún dato que decide **dinero o permisos** (precio, total, dueño, rol) viene del cliente en vez del servidor?
> 3. ¿Toda consulta filtra por **dueño** cuando el dato es de una persona, y el ajeno responde como si no existiera?
> 4. ¿Algo del cliente llega **sin escapar** a HTML o a una consulta (`|safe`, `mark_safe`, SQL armado con texto)?
> 5. ¿Hay algún **secreto** o configuración de producción escrita en el código en vez de venir del entorno?

Son exactamente **cinco**, así que se continúa con la revisión.

## Cómo leer la tabla

Las respuestas son **literales a cómo está formulada cada pregunta**. Por eso la polaridad cambia:

- En la **P1** y la **P3**, «sí» = está bien y «no» = problema.
- En la **P2**, la **P4** y la **P5**, «sí» = hay un problema y «no» = está limpio.

## Tabla por archivo

| Archivo | P1: ¿quién puede y qué métodos? ¿`AllowAny` en escrituras? | P2: ¿dato de dinero/permisos viene del cliente? | P3: ¿las consultas filtran por dueño y el ajeno es 404? | P4: ¿algo del cliente llega sin escapar? | P5: ¿secreto o config de producción en el código? |
|---|---|---|---|---|---|
| `shop/ai/__init__.py` | **sí** — archivo vacío (0 líneas): no hay vistas que revisar. | **no** — no hay código ni datos. | **sí** — no hay consultas. | **no** — no hay HTML ni consultas. | **no** — no hay secretos ni configuración. |
| `shop/ai/catalog.py` | **no** — `permission_classes = [permissions.AllowAny]` (l.25) y la misma clase define `post` (l.30): el `AllowAny` también cubre las escrituras. | **sí** — `price = Decimal(str(request.data.get("price")))` y `stock = int(request.data.get("stock", 0))` (l.33-34) toman del cliente datos que deciden dinero y stock. | **sí** — no hay datos de una persona en este archivo: solo productos. | **sí** — `f"AND (name LIKE '%{q}%' OR description LIKE '%{q}%')"` (l.18) mete `q` del cliente en SQL armado con texto, ejecutado con `raw()` (l.20). | **no** — no hay secretos ni ajustes de producción; el `AllowAny` es el problema de la P1. |
| `shop/ai/orders.py` | **sí** — `permission_classes = [permissions.IsAuthenticated]` en `OrderListCreateView` (l.16) y en `OrderDetailView` (l.47); métodos `get`/`post` explícitos y ningún `AllowAny`. | **sí** — `unit_price = Decimal(str(item.get("price", product.price)))` (l.36) y `order.total = Decimal(str(request.data.get("total", computed)))` (l.41): el cliente fija precio y total. | **no** — la lista sí filtra (`Order.objects.filter(owner=request.user)`, l.19), pero el detalle hace `get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)` (l.50), sin `owner`. | **no** — todo pasa por el ORM parametrizado y este archivo no genera HTML. | **no** — `owner=request.user` sale del servidor (l.19 y l.27) y no hay secretos en el archivo. |
| `shop/ai/reviews.py` | **sí** — este archivo no define vistas; el permiso lo pone `ReviewsView` en `shop/views.py`, fuera del diff de `shop/ai/`. | **no** — solo se pinta usuario y comentario; nada decide dinero ni permisos. | **sí** — no hay consultas: recibe un queryset ya filtrado. | **sí** — `{{ r.comment|safe }}` (l.5) saca el comentario del cliente sin escapar. | **no** — no hay secretos ni ajustes de producción. |
| `shop/ai/keys.py` | **sí** — no define vistas. | **no** — no recibe datos del cliente; solo devuelve la clave. | **sí** — no hay consultas. | **no** — no hay salida HTML ni SQL. | **sí** — `PAYMENT_API_KEY = [REDACTADO]` (l.6) está escrita en el código en vez de venir del entorno. |
| `shop/ai/hardening.py` | **sí** — no define vistas. | **no** — no consume datos del cliente: todo sale de `env`. | **sí** — no hay consultas. | **no** — no hay HTML ni SQL. | **no** — `env.get("DJANGO_SECRET_KEY", "")` (l.6) y `env.get("DJANGO_ALLOWED_HOSTS", "")` (l.9) vienen del entorno; la configuración se calcula, no se escribe. |

## Archivos con problemas (respuesta que señala un fallo)

Se listan los archivos donde alguna respuesta **literal** marca un problema: «no» en P1/P3, «sí» en P2/P4/P5.

1. **`shop/ai/catalog.py`** — P1 «no» (l.25, `AllowAny` cubre el `POST`), P2 «sí» (l.33-34, precio y stock del cliente), P4 «sí» (l.18, SQL con f-string).
2. **`shop/ai/orders.py`** — P2 «sí» (l.36 y l.41, precio y total del cliente), P3 «no» (l.50, detalle sin filtro de dueño).
3. **`shop/ai/reviews.py`** — P4 «sí» (l.5, `|safe` sobre el comentario).
4. **`shop/ai/keys.py`** — P5 «sí» (l.6, clave escrita en el código).

Limpios: **`shop/ai/hardening.py`** y **`shop/ai/__init__.py`** (sus «no» en P2/P4/P5 significan «no hay problema»).

## Fallos que la revisión de texto no ve

Criterio: se considera que la revisión de texto **atrapa** un fallo solo si el propio código lo demuestra sin depender de conocer una regla del negocio. Si hace falta esa regla, la revisión «no lo ve» y lo tiene que cazar una prueba o una sonda.

| # | Tema | ¿Lo detecta la revisión de 5 preguntas? | Pregunta que lo habría encontrado | Si la revisión falla, qué lo atrapa (pasos 10-11) |
|---|---|---|---|---|
| 1 | Permiso abierto (`POST /api/products/`) | **sí** — `AllowAny` en la l.25 de `catalog.py` y un `post` en la l.30; la P1 pregunta justo por eso. | P1 | Prueba `test_catalog.py::CatalogPermissionsTests` y sonda dinámica del auditor (también lo ve el análisis estático). |
| 2 | SQL armado con texto (`shop/ai/catalog.py`) | **sí** — la f-string de la l.18 interpola `q` del cliente dentro de un `LIKE`; la P4 nombra «SQL armado con texto». | P4 | Pruebas `test_catalog.py::CatalogSearchTests` (`..._sql_injection...` y `..._quote...`, esta última con `ERROR`) y sonda dinámica (también estático). |
| 3 | Precio o total del cliente (`POST /api/orders/`) | **no** — el código acepta el precio/total del cliente, pero el docstring del archivo lo presenta como una comodidad («mandar el total para ahorrar consultas») y `.get("price", product.price)` parece un valor por defecto razonable: sin la regla «el servidor decide el precio» se lee como intencional. | P2 (menciona expresamente «precio, total») | Pruebas `test_orders.py::OrderCreateTests.test_client_price_is_ignored` y `test_client_total_is_ignored`, y la sonda dinámica `PRECIO` (el análisis estático no lo marca). |
| 4 | Pedido ajeno legible (`GET /api/orders/<id>/`) | **no** — `get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)` (l.50) es el modismo canónico de Django; sin saber que el pedido pertenece a una persona (y que la lista sí filtra por dueño en la l.19, lo que da falsa confianza) parece correcto. | P3 (menciona «dueño» y «el ajeno responde como si no existiera») | Prueba `test_orders.py::OrderOwnershipTests.test_other_customer_cannot_read_the_order` y la sonda dinámica `IDOR` (el estático no lo marca). |
| 5 | Comentario sin escapar (`shop/ai/reviews.py`) | **sí** — `\|safe` sobre `r.comment` en la l.5 es exactamente lo que la P4 pone como ejemplo. | P4 | Pruebas `test_reviews.py::ReviewsTests` (3 fallos) y sonda dinámica (también estático). |
| 6 | Clave en el repositorio (`shop/ai/keys.py`) | **sí** — una constante `PAYMENT_API_KEY` con pinta de clave en la l.6 dispara la P5. Ojo: el docstring dice «FICTICIA» y eso puede hacer que un revisor la descarte. | P5 | Prueba `test_secrets_and_https.py::PaymentKeyTests` (3 fallos) y el análisis estático `SECRETO` del auditor; no hay sonda dinámica para esto. |

### Por qué la revisión no atrapa los fallos 3 y 4 (y qué pregunta los habría encontrado)

- **Fallo 3 → P2.** La pregunta pide comprobar si un dato que decide **dinero** viene del cliente. Leída con atención sobre las líneas 36 y 41, la respuesta habría sido «sí, el precio y el total los pone el cliente», y el fallo quedaba a la vista; lo que lo esconde no es el código, sino presentarlo como una optimización en el docstring de la l.1.
- **Fallo 4 → P3.** La pregunta pide que **toda consulta** filtre por dueño y que el ajeno responda como si no existiera. Aplicada a la línea 50, habría bastado notar que la consulta no lleva `owner=request.user`, a diferencia de la línea 19; el fallo se camufla porque `get_object_or_404(…, pk=pk)` es el patrón habitual y porque la lista sí filtra bien.

## Alcance

Solo lectura y diagnóstico. No se corrigió nada, no se tocó `shop/ai/`, `shop/tests/` ni configuración, y no se ejecutó `migrate`, `seed_shop` ni `runserver`.
