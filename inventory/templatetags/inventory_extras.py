from django import template

register = template.Library()


@register.filter
def sum_quantity(items):
    """Add up the quantity of every item in the list."""
    return sum(item.quantity for item in items)


@register.filter
def count_out_of_stock(items):
    """Count items whose quantity is 0 (or less)."""
    return sum(1 for item in items if item.quantity <= 0)


@register.filter
def field_attrs(field, spec):
    """
    Render a form field with extra HTML attributes.
    Usage: {{ form.name|field_attrs:"class=input;placeholder=Item name" }}
    Attributes are separated by ';' and written as key=value.
    """
    attrs = {}
    for pair in spec.split(';'):
        if '=' in pair:
            key, value = pair.split('=', 1)
            attrs[key.strip()] = value.strip()
    if field.errors:
        attrs['class'] = (attrs.get('class', '') + ' is-invalid').strip()
        attrs['aria-invalid'] = 'true'
    return field.as_widget(attrs=attrs)