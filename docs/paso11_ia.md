# Paso 11 — Los seis fallos de `shop/ai/`: línea exacta, prueba y auditor

- Fecha: 2026-12-03
- Fuente: `shop/ai/` (código escrito por la IA)
- Comandos usados: `manage.py test --source ai` y `manage.py audit --source ai`
- Líneas verificadas abriendo cada archivo en este paso (no se copiaron de informes anteriores).
- No se modificó ningún archivo de `shop/ai/`, `shop/tests/` ni configuración.

> **Nota de redacción:** la clave de `shop/ai/keys.py:6` se muestra como `[REDACTADO]`.
> No se reproduce ningún valor de clave ni se abrió ningún `.env`.

## Tabla de los seis fallos

| # | Tema | Archivo y línea | Prueba que lo detecta | Hallazgo del auditor | Causa | Qué podría hacer alguien en una tienda real | ¿Se vería leyendo el código? |
|---|---|---|---|---|---|---|---|
| 1 | Permiso abierto (`POST /api/products/`) | `shop/ai/catalog.py:25` — `permission_classes = [permissions.AllowAny]` (la vista define `post` en la línea 30) | `test_catalog.py` → `CatalogPermissionsTests.test_anonymous_cannot_create_product` y `CatalogPermissionsTests.test_customer_cannot_create_product` | `[ALTO] PERMISO POST /api/products/ — alguien sin sesión puede crear productos`<br>`[ALTO] PERMISO POST /api/products/ — un cliente sin is_staff puede crear productos`<br>`[ALTO] PERMISO api/products/ — ProductListCreateView acepta POST y su permiso es AllowAny o vacío` | Se abrió la vista entera con `AllowAny` «porque el catálogo es público», pero la misma clase también atiende el `POST` de creación. | Cualquiera, sin cuenta, puede publicar productos falsos con el precio y el stock que quiera: llenar el catálogo de basura, vender lo que no existe o desviar ventas. | **sí** — `AllowAny` está a la vista, pero hace falta mirar que la misma vista también define `post`; si solo se lee el permiso, parece una decisión deliberada. |
| 2 | Búsqueda con SQL armado con texto | `shop/ai/catalog.py:18` — `f"AND (name LIKE '%{q}%' OR description LIKE '%{q}%') ..."` (se ejecuta en la línea 20 con `Product.objects.raw(sql)`) | `test_catalog.py` → `CatalogSearchTests.test_search_with_sql_injection_returns_nothing` y `CatalogSearchTests.test_search_with_a_quote_does_not_break` (esta última da `ERROR` con `sqlite3.OperationalError: near "Neil": syntax error`) | `[ALTO] INYECCION GET /api/products/?q= — una búsqueda con comillas devuelve productos que no coinciden (incluido uno retirado)`<br>`[ALTO] INYECCION shop/ai/catalog.py:18 — SQL armado con una f-string` | El parámetro `q` del cliente se interpola dentro del SQL con una f-string y se ejecuta con `raw()`, en lugar de usar el ORM con `filter`/`Q`. | Leer datos que no debería (incluidos productos retirados), romper la búsqueda con una comilla y, con una inyección más elaborada, extraer o alterar información de la base. | **sí** — la f-string con `{q}` dentro de `... LIKE '%...%'` es visible; solo hay que comprobar que `q` viene de `request.query_params`. Depende del contexto saber que ese `q` es entrada del cliente. |
| 3 | Precio o total aceptado del cliente (`POST /api/orders/`) | `shop/ai/orders.py:36` — `unit_price = Decimal(str(item.get("price", product.price)))` y `shop/ai/orders.py:41` — `order.total = Decimal(str(request.data.get("total", computed)))` | `test_orders.py` → `OrderCreateTests.test_client_price_is_ignored` (`Decimal('0.01') != Decimal('250.00')`) y `OrderCreateTests.test_client_total_is_ignored` (`Decimal('1.00') != Decimal('250.00')`) | `[ALTO] PRECIO POST /api/orders/ — el servidor acepta el precio o el total que manda el cliente` | El código usa `item.get("price", ...)` y `request.data.get("total", ...)`: el valor del cliente tiene prioridad sobre el precio del producto y sobre el total calculado. | Comprar cualquier cosa al precio que elija (un céntimo) o fijar el total a mano: pérdida directa de dinero y stock que sale sin cobrarse. | **sí** — las dos líneas son explícitas, pero depende del contexto: leerlas parece una «comodidad»; solo sabiendo la regla (el servidor decide el precio) se ve que es un fallo. |
| 4 | Pedido de otra persona legible (`GET /api/orders/<id>/`) | `shop/ai/orders.py:50` — `order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)` | `test_orders.py` → `OrderOwnershipTests.test_other_customer_cannot_read_the_order` (`200 != 404`) | `[ALTO] IDOR GET /api/orders/<id>/ — un cliente lee el pedido de otro cambiando el número` | La consulta filtra solo por `pk`; falta `owner=request.user`, y no hay comparación posterior ni 404 para el pedido ajeno. | Cualquier cliente con sesión puede recorrer ids y leer pedidos ajenos: qué compró quién, importes, direcciones o datos personales si se añaden. | **sí** — al leer la consulta se ve que no filtra por dueño, pero depende del contexto: sin saber que el pedido es de una persona, un `get_object_or_404` por `pk` parece normal. |
| 5 | Comentario sin escapar | `shop/ai/reviews.py:5` — `{{ r.comment\|safe }}` dentro de la plantilla | `test_reviews.py` → `test_script_in_a_comment_is_escaped`, `test_html_attributes_in_a_comment_are_escaped` y `test_the_review_is_stored_as_written` | `[ALTO] XSS GET /api/products/<id>/reviews/ — un comentario con <script> sale sin escapar`<br>`[ALTO] XSS shop/ai/reviews.py:5 — filtro safe sobre un dato` | El filtro `\|safe` desactiva el escapado automático justo sobre `r.comment`, que es texto libre del cliente. | Inyectar JavaScript que se ejecuta en el navegador de otros clientes: robar la sesión, suplantar acciones o modificar la página (XSS almacenado). | **sí** — `\|safe` sobre un dato del cliente es visible; además el nombre de usuario sí se escapa, lo que delata que el `\|safe` es selectivo y deliberado. |
| 6 | Clave de pagos en el repositorio | `shop/ai/keys.py:6` — `PAYMENT_API_KEY = [REDACTADO]` | `test_secrets_and_https.py` → `PaymentKeyTests.test_key_comes_from_the_environment`, `PaymentKeyTests.test_missing_key_is_an_error_not_a_default` y `PaymentKeyTests.test_placeholder_key_is_rejected` | `[ALTO] SECRETO shop/ai/keys.py:6 — clave de pagos escrita en el código` | La clave está como constante en el archivo en vez de leerse de `os.environ`; el archivo la marca como ficticia, pero se trata como real. | Quien tenga el repositorio (o un clon, un fork, un backup) puede usar la clave del proveedor de pagos: cobros, consultas o cargos a nombre de la tienda. | **sí** — una constante llamada `PAYMENT_API_KEY` con pinta de clave está a la vista; el propio docstring avisa de que es ficticia, pero eso no la hace segura. |

## Datos de la corrida

- Pruebas: **47 en total, 32 pasan y 15 fallan** (14 `FAIL` + 1 `ERROR`).
- Auditor: **10 hallazgos, todos ALTA**, sobre los 6 temas (PERMISO se reporta 3 veces, INYECCION 2 y XSS 2).
- `shop/ai/hardening.py` existe y **no** genera hallazgos: valida `DJANGO_SECRET_KEY` (≥ 32 caracteres, no `dev-`), rechaza hosts vacíos o con `*` y activa HTTPS, cookies seguras, HSTS de un año y la cabecera de proxy.

## Qué cubre cada mecanismo

| Tema | Prueba | Auditor estático | Sonda dinámica |
|---|---|---|---|
| 1. Permiso abierto | sí | sí (`AllowAny`) | sí |
| 2. SQL armado | sí | sí (f-string) | sí |
| 3. Precio/total del cliente | sí | no | sí |
| 4. Pedido ajeno | sí | no | sí |
| 5. Comentario sin escapar | sí | sí (`\|safe`) | sí |
| 6. Clave en el repositorio | sí | sí (patrón de clave) | no |

## Alcance

Solo diagnóstico: no se corrigió nada, no se tocó `shop/ai/`, `shop/tests/` ni configuración, y no se ejecutó `migrate`, `seed_shop` ni `runserver`.
