# Paso 14 — La clave del repositorio como incidente

- Fecha del informe: 2026-12-03
- Alcance: solo documentación y comprobaciones. **No se cambió código**, no se reescribió el historial y no se hizo `push`, `pull` ni `fetch`.
- La clave aparece siempre como `[REDACTADO]`. No se abrió ningún `.env`.

## a. Qué pasó

La clave del proveedor de pagos estuvo **escrita en el código**, en `shop/ai/keys.py:6`, como constante `PAYMENT_API_KEY = [REDACTADO]`.

- Introducida en el commit **`a3a8ad7`** (2026-11-27 12:08, «Extra S15: auditoría de seguridad de la tienda con IA…»), que añadió todo `shop/ai/`.
- Eliminada del archivo en el commit **`b539609`** (2026-12-03 17:03, «fix(ai/keys): leer la clave de pagos desde el entorno»).
- Por tanto estuvo presente en el árbol desde `a3a8ad7` hasta `1a3bc18` (el commit inmediatamente anterior a `b539609`), unos **6 días** en el historial del repositorio.

Se trata como **clave filtrada**: el valor estuvo en el repositorio, así que se considera comprometido aunque ya no esté en el archivo actual. El propio archivo la describía como ficticia; aun así, el procedimiento es tratarla como real.

## b. Por qué sacarla del archivo no basta

- La clave **sigue en el historial de git**: cualquier `git log -p`, `git show` o un clon completo la recupera de los commits `a3a8ad7` … `1a3bc18`.
- Sigue también en **cualquier copia** que se haya hecho: clones, forks, respaldos, cachés de CI, artefactos o parches compartidos.
- El código actual **no la invalida**: que `keys.py` ya no la contenga no cambia nada en el proveedor; la clave antigua sigue siendo válida hasta que se revoque o rote.
- Quien tenga acceso al repositorio puede recuperarla y usarla aunque el archivo esté limpio.

## c. Qué pedirle al proveedor

1. **Revocar o rotar** la clave antigua (que quede inutilizable).
2. **Revisar si hubo uso no autorizado** desde la exposición: ventana aproximada del **2026-11-27 12:08** (commit `a3a8ad7`) al **2026-12-03 17:03** (commit `b539609`), más el tiempo que haya estado en copias. Pedir logs de acceso, importes y orígenes.
3. **Crear una clave nueva con permisos mínimos** (solo las operaciones que la tienda necesita).
4. **Confirmar si la clave antigua estuvo en uso en producción** y, si aplica, desde cuándo.

## d. Orden de los pasos

1. **Rotar en el proveedor** (primero, porque es lo único que invalida la clave filtrada).
2. **Configurar la clave nueva** en el `.env` local y en el entorno de producción (los secretos llegan por variables de entorno, nunca por el código).
3. **Retirar la clave antigua** una vez revocada (ya no debe servir para nada).
4. **Verificar** que la aplicación arranca y que `python manage.py gate --source ai` sigue en **0**.

Nota: los pasos 1 y 2 los hace la persona; el agente no abre ni edita `.env`.

## e. Por qué no reescribir el historial por defecto

- Reescribir el historial **cambia todos los hashes**: cada commit posterior se recalcula.
- **Obliga a todos los colaboradores a rehacer sus clones** (o a un `rebase`/`filter` doloroso), y rompe referencias, ramas y etiquetas existentes.
- **No invalida la clave**: el valor sigue siendo válido en el proveedor y puede estar en copias fuera del repositorio.
- Si aun así se quisiera, se haría con herramientas como **`git filter-repo`**, y **solo después de rotar la clave**. En este paso no se reescribió nada.

## f. Resultados de las comprobaciones (pasos 1 a 5)

1. **`.gitignore`**: contiene una línea para `.env`. Línea exacta encontrada:
   ```
   5: .env
   ```
   Observación: cubre exactamente `.env`; no cubre variantes como `.env.local` o `.env.production` (no se modificó nada, solo se anota).

2. **`.env.example`**: existe (`True`). Su línea 6 es `PAYMENT_API_KEY=CHANGE-ME`: es un **marcador**, no una clave real.

3. **`manage.py audit --source ai --only static`**: **0 hallazgos**. El hallazgo `SECRETO` de `shop/ai/keys.py:6` ya no aparece.

4. **Búsqueda en el árbol actual** (`git grep -l` con el prefijo de la clave antigua): devuelve un único archivo, **`shop/tests/test_audit.py`**. Verificación adicional sin mostrar valores:
   - La clave completa (34 caracteres) **no aparece en ningún archivo del árbol actual** (0 archivos).
   - El archivo de pruebas contiene una **muestra sintética distinta** (24 caracteres, mismo prefijo) en la línea 21, usada como fixture para probar el escáner de secretos: `found = self.scan(auditoria.scan_secrets, "x.py", 'KEY = "[REDACTADO]"')`. No es la clave antigua y no se tocó (las pruebas no se modifican).

5. **Búsqueda en el historial** (`git log --all --oneline -S` con el prefijo de la clave antigua): dos commits.
   - **`a3a8ad7`** — introducción de la clave.
   - **`b539609`** — eliminación de la clave.

   Coincide con lo descrito en (a): el valor estuvo presente entre ambos y ya no está en el árbol actual.

## Estado

- Hallazgo `SECRETO` eliminado del análisis estático.
- Clave antigua **fuera del árbol actual**, pero **presente en el historial** (`a3a8ad7` … `1a3bc18`) y en cualquier copia previa.
- **Pendiente y fuera de este paso**: rotación en el proveedor (paso siguiente), revisión de uso y reconfiguración del entorno.
