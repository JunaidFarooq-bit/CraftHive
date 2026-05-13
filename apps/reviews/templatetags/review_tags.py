from django import template

register = template.Library()


@register.inclusion_tag('reviews/_stars.html')
def stars(value, max_value=5):
    """
    Render a row of bootstrap-icon stars for a numeric rating.
    Supports half-stars at the .5 boundary.

    Usage::

        {% load review_tags %}
        {% stars review.rating %}
        {% stars summary.avg %}
    """
    if value is None:
        value = 0
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = 0.0

    full = int(v)
    half = 1 if (v - full) >= 0.5 else 0
    empty = max_value - full - half

    return {
        'full_range':  range(full),
        'has_half':    bool(half),
        'empty_range': range(empty),
        'value':       round(v, 1),
        'max_value':   max_value,
    }
