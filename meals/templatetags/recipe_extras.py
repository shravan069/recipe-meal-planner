from django import template

register = template.Library()


@register.filter
def qty(value):
    """Drop trailing zeros: 2.0 -> 2, 1.50 -> 1.5."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    if number == int(number):
        return int(number)
    return round(number, 2)
