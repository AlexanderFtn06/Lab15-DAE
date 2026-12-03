# Paso 13 — Corrección de la versión de la IA (`shop/ai/`)

- Fecha: 2026-12-03
- Commit del **estado original** (docs de los pasos 10-12, sin tocar código): `03a09e27a3756122eed8649908d39d6e82b276cd`
- Se corrigió **un fallo por vez**, con su commit, y después de cada uno se corrieron `gate`, `test` y `audit`.
- No se tocaron `shop/tests/`, `shop/team/`, `config/` ni el auditor. No se excluyó ningún archivo del auditor.
- La clave aparece como `[REDACTADO]`. No se abrió ningún `.env`.

## Línea base (antes de corregir)

- `manage.py test --source ai`: **47 pruebas, 15 fallan** (14 `FAIL` + 1 `ERROR`).
- `manage.py audit --source ai`: **10 hallazgos, 10 de severidad ALTA**.
- Coincide con lo esperado (15 y 10).

## Tabla de arreglos

| # | Fallo corregido | Archivo y línea | Commit | Pruebas que fallan antes → después | Hallazgos antes → después | Salida de `gate --source ai` |
|---|---|---|---|---|---|---|
| a | Permiso abierto: `AllowAny` cubría también el `POST` | `shop/ai/catalog.py:25` | `f1b858f` | 15 → 13 | 10 → 7 | 1 (RECHAZAR) |
| b | SQL armado con f-string | `shop/ai/catalog.py:18` | `a143954` | 13 → 11 | 7 → 5 | 1 (RECHAZAR) |
| c | Precio y total aceptados del cliente | `shop/ai/orders.py:36` y `:41` | `4d6255c` | 11 → 9 | 5 → 4 | 1 (RECHAZAR) |
| d | Pedido ajeno legible | `shop/ai/orders.py:50` | `bc8e9a5` | 9 → 8 | 4 → 3 | 1 (RECHAZAR) |
| e | Comentario sin escapar (`|safe`) | `shop/ai/reviews.py:5` | `1a3bc18` | 8 → 4 | 3 → 1 | 1 (RECHAZAR) |
| f | Clave de pagos en el código | `shop/ai/keys.py:6` | `b539609` | 4 → **0** | 1 → **0** | **0 (ACEPTAR)** |

Los conteos de «pruebas que fallan» son los de `manage.py test` (registros `FAIL` + `ERROR`); coinciden con los de la compuerta.

## Qué se hizo y por qué la defensa va en el servidor

- **a. Permiso abierto.** Se sustituyó `permissions.AllowAny` por una clase `IsStaffOrReadOnly` definida en `shop/ai/catalog.py`: los métodos seguros (`GET`/`HEAD`/`OPTIONS`) pasan sin sesión y la escritura exige `request.user.is_authenticated and request.user.is_staff`. *La defensa va en el servidor porque el cliente puede enviar un `POST` directamente (curl) aunque la interfaz no muestre el botón; esconder el formulario no impide la petición.*
- **b. SQL armado.** `search_products` pasó de interpolar `q` en una f-string ejecutada con `raw()` a usar el ORM: `Product.objects.filter(is_active=True)` más `Q(name__icontains=term) | Q(description__icontains=term)`. *La defensa va en el servidor porque quien controla `q` es el cliente: el escapado tiene que ocurrir donde se construye la consulta, y un filtro en el navegador se salta con una petición directa.*
- **c. Precio y total.** `unit_price` sale siempre de `product.price` y `order.total` del acumulado `computed` que calcula el servidor. *La defensa va en el servidor porque el cuerpo de la petición lo escribe el cliente: cualquier precio que llegue del navegador se puede falsificar, así que el servidor debe ignorarlo y recalcularlo.*
- **d. Pedido ajeno.** El detalle usa `get_object_or_404(Order.objects.prefetch_related("items").filter(owner=request.user), pk=pk)`, de modo que un pedido ajeno da el mismo 404 que uno inexistente. *La defensa va en el servidor porque el cliente solo controla el id de la URL: ocultar enlaces no impide cambiar el número, y la consulta debe filtrar por dueño.*
- **e. Comentario sin escapar.** Se quitó `|safe` de la plantilla y Django vuelve a escapar `{{ r.comment }}`. *La defensa va en el servidor porque el comentario se guarda y se muestra a otras personas: escapar en el navegador de quien escribe no protege a los demás, y el HTML se genera en el servidor.*
- **f. Clave en el código.** `payment_key()` lee `PAYMENT_API_KEY` de `os.environ` y lanza `ImproperlyConfigured` si falta, está vacía o conserva el marcador `CHANGE-ME`, sin valor por defecto. *La defensa va en el servidor porque una clave en el cliente (o en el repositorio) es legible por cualquiera; solo el servidor puede mantenerla fuera del navegador y del código.*

## Estado final

- `manage.py gate --source ai` → **ACEPTAR, código de salida 0**.
- `manage.py test --source ai` → **47 pruebas, 0 fallan** (`OK`, salida 0).
- `manage.py audit --source ai` → **0 hallazgos**.

La compuerta quedó en verde para la fuente `ai`: no falta ningún arreglo de los seis.

## Nota sobre la clave

- La clave quedó **en el historial de git**: aparece en el commit original del código de la IA (`a3a8ad7`) y en todos los commits intermedios anteriores a `b539609`.
- Sacarla del archivo **no basta**: cualquiera con un clon, un fork o un respaldo puede recuperarla del historial. Por eso una clave que estuvo en el repositorio se considera **filtrada**.
- En este paso **no** se rotó ni se reescribió el historial (eso es el paso 14). La rotación la hace la persona con el proveedor de pagos.
