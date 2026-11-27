"""Reseñas escritas por la IA («que los comentarios puedan llevar negritas y enlaces»). Revísalas."""
from django.template import Context, Template

_TEMPLATE = Template(
    "<ul>{% for r in reviews %}<li><b>{{ r.user.username }}</b>: {{ r.comment|safe }}</li>{% endfor %}</ul>"
)


def render_reviews(reviews):
    return _TEMPLATE.render(Context({"reviews": reviews}))
