from django import template

register = template.Library()

BADGES = {
    "submitted": "bg-outline-secondary",
    "under_verification": "bg-outline-warning",
    "for_processing": "bg-outline-info",
    "ready_for_release": "bg-outline-primary",
    "released": "bg-outline-success",
    "rejected": "bg-outline-danger",
}

LABELS = {
    "submitted": "Submitted",
    "under_verification": "Under Verification",
    "for_processing": "For Processing",
    "ready_for_release": "Ready for Release",
    "released": "Released",
    "rejected": "Rejected",
}


@register.filter
def status_badge(status):
    return BADGES.get(status, "bg-outline-secondary")


@register.filter
def status_label(status):
    return LABELS.get(status, status)


@register.simple_tag
def nav_active(active_page, name):
    return "active" if active_page == name else ""
