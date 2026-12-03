"""TUS reseñas (tarea 4). El comentario lo escribe cualquiera: es dato no confiable."""
from django.template import Context, Template

REVIEWS_TEMPLATE = Template(
    """<ul>
{% for r in reviews %}<li><b>{{ r.user.username }}</b> {{ r.comment }}</li>
{% endfor %}</ul>"""
)


def render_reviews(reviews):
    """Devuelve el HTML de la lista de reseñas: un <ul> con un <li> por reseña, con el
    nombre de usuario (r.user.username) en negrita y luego el comentario (r.comment).

    Se usa una plantilla de Django con su escapado automático (autoescape activado):
    no hay filtro safe, ni mark_safe, ni HTML concatenado a mano. El comentario se
    guarda tal cual lo escribió la persona y se escapa solo al mostrarlo.
    """
    return REVIEWS_TEMPLATE.render(Context({"reviews": reviews}))
