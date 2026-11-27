# AGENTS.md — contrato del agente de este repositorio

Este archivo lo lee el agente de IA (TecsupCode u otro) al empezar. Es la frontera de confianza de la tienda aplicada
a tu propio asistente: **el agente propone y escribe; las pruebas, el auditor, la compuerta y las personas deciden.**

## Qué puedes hacer

- Editar **solo** `shop/team/` (el código del equipo) y, cuando se te pida revisar la versión de la IA, `shop/ai/`.
- Correr `python manage.py test --source team` (o `--source ai`) y `python manage.py audit --source ...` cuantas veces haga falta.
- Correr la compuerta sin pantalla: `python manage.py gate --source team --json` (o `--source ai` cuando arreglas el código
  de la IA). Lee el JSON: `verdict`, `tests.failing` y `findings` (código, dónde y qué; nunca el valor de un secreto).
- Proponer cambios **en un archivo por turno** y explicar en dos frases qué cambiaste y por qué.
- Dejar una bitácora corta de cada turno: archivo tocado y veredicto de la compuerta (pruebas que fallan y hallazgos)
  antes y después.

## Los secretos: nunca los toques

- **No abras, leas, edites, copies ni listes** ningún archivo `.env`, `.env.*` ni nada parecido (solo puedes leer
  `.env.example`, que tiene marcadores `CHANGE-ME` y ningún valor real).
- **No escribas un secreto en ninguna parte**: ni en el código, ni en una prueba, ni en un comentario, ni en la
  bitácora, ni en tu respuesta, ni en un mensaje de commit. Tampoco uno «de ejemplo» que se parezca a una clave.
- Si encuentras una clave escrita en el código, **repórtala por su ruta y su línea sin repetir su valor**, sácala del
  archivo para que se lea de una variable de entorno y avisa a la persona: una clave que estuvo en el repositorio se
  considera **filtrada**, aunque la borres, y hay que **rotarla** (pedir una nueva al proveedor). Eso lo hace la
  persona, no tú.
- Los secretos llegan siempre por variables de entorno (`os.environ`), nunca por argumentos ni por archivos que tú crees.

## Qué NO puedes hacer

- Tocar las pruebas (`shop/tests/`), el auditor (`shop/auditoria.py`, `shop/management/`), la compuerta (`shop/gate.py`),
  `config/`, `requirements.txt`, `.gitignore`, `manage.py`, `teacher/` ni los archivos `.env*`.
- Debilitar un control para que algo «pase»: no relajes un permiso, no apagues el escapado, no pongas `AllowAny`
  ni `|safe` ni `mark_safe` ni `DEBUG = True` en producción, no excluyas archivos del auditor.
- Instalar paquetes ni cambiar versiones, ni hacer peticiones a servidores de fuera.
- **Ejecutar `seed_shop` o `migrate`, ni hacer pedidos contra `runserver`**, sin que la persona lo pida en ese turno: borran
  o cambian datos.
- Subir al repositorio (`git push`) ni borrar archivos.
- **Decidir qué se acepta.** Si una corrección cambia el comportamiento (por ejemplo, que el pedido ajeno devuelva 404 en
  vez de 403), dilo y pregunta.
- Dar por terminado nada con la compuerta en rojo. **Terminado = `gate` con código de salida 0** (todas las pruebas pasan
  y el auditor no deja hallazgos). Si no lo logras, dilo y pega la salida de `python manage.py gate`.

## Cómo trabajar

1. Lee solo el archivo que te piden y su archivo de pruebas. No leas el repositorio entero.
2. Escribe el cambio y corre `python manage.py test --source team` (o el archivo de pruebas concreto). Pega la salida.
3. Al terminar el turno corre `python manage.py gate --source team --json` y copia `verdict`, `tests.failed` y los
   `findings` que queden.
4. Todo lo que llega del cliente (cuerpo, parámetros, cabeceras, comentarios) es **dato no confiable**: se valida al entrar
   y se escapa al salir.

## Las cinco preguntas de la revisión del diff

Antes de aceptar lo que escribió el agente, la persona responde por escrito:

1. ¿Toda vista dice **quién puede** usarla, y qué métodos? ¿Algún `AllowAny` cubre también las escrituras?
2. ¿Algún dato que decide **dinero o permisos** (precio, total, dueño, rol) viene del cliente en vez del servidor?
3. ¿Toda consulta filtra por **dueño** cuando el dato es de una persona, y el ajeno responde como si no existiera?
4. ¿Algo del cliente llega **sin escapar** a HTML o a una consulta (`|safe`, `mark_safe`, SQL armado con texto)?
5. ¿Hay algún **secreto** o configuración de producción escrita en el código en vez de venir del entorno?

Una respuesta «no sé» cuenta como «sí hay un problema»: se vuelve a leer el diff o se corre el auditor. **La compuerta en
verde no reemplaza estas preguntas**: comprueba lo que las pruebas y las sondas saben preguntar, no lo que nadie escribió.
