from django import forms, template
from django.utils import timezone

register = template.Library()


def _humanize_seconds(total_seconds: int) -> str:
    """Compact duration such as ``3d 3h``, ``5h 12m`` or ``12m`` (two largest units)."""
    total_seconds = max(0, int(total_seconds))
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days:
        return f"{days}d {hours}h" if hours else f"{days}d"
    if hours:
        return f"{hours}h {minutes}m" if minutes else f"{hours}h"
    return f"{max(1, minutes)}m"


@register.filter
def elapsed_since(value, until=None):
    """How long ago ``value`` was (relative to ``until`` or now). Empty when not in the past."""
    if not value:
        return ""
    reference = until or timezone.now()
    delta = reference - value
    if delta.total_seconds() <= 0:
        return ""
    return _humanize_seconds(delta.total_seconds())


# ---------- Form components ----------


@register.simple_tag
def render_field(field):
    """Render a bound field's widget, wiring up ``aria-invalid`` and ``aria-describedby``."""
    attrs = {}
    described_by = []
    if field.help_text:
        described_by.append(f"{field.auto_id}_help")
    if field.errors:
        attrs["aria-invalid"] = "true"
        described_by.append(f"{field.auto_id}_error")
    if described_by:
        attrs["aria-describedby"] = " ".join(described_by)
    return field.as_widget(attrs=attrs)


@register.filter
def is_checkbox(field):
    return isinstance(field.field.widget, forms.CheckboxInput)


@register.inclusion_tag("partials/form_field.html")
def form_field(field, hint=""):
    """One labelled form control with required marker, help text and inline errors."""
    return {"field": field, "hint": hint}


@register.inclusion_tag("partials/form_errors.html")
def form_errors(form):
    """Focusable summary shown above a form when validation failed."""
    messages = []
    for error in form.non_field_errors():
        messages.append({"label": "", "text": error})
    for field in form:
        for error in field.errors:
            messages.append({"label": field.label, "text": error, "id": field.id_for_label})
    return {"messages": messages}
