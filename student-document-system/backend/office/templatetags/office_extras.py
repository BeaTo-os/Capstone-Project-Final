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

ACTIVITY_TITLES = {
    "submitted": "New document request",
    "under_verification": "Verification started",
    "for_processing": "Request approved",
    "ready_for_release": "Marked ready for release",
    "released": "Document released",
    "rejected": "Request rejected",
}


@register.filter
def status_badge(status):
    return BADGES.get(status, "bg-outline-secondary")


@register.filter
def get_item(mapping, key):
    if mapping is None:
        return ""
    return mapping.get(key, "")


@register.filter
def status_label(status):
    return LABELS.get(status, status)


@register.filter
def activity_title(history):
    if getattr(history, "from_status", "") == getattr(history, "to_status", "") and history.from_status:
        return "Remarks added"
    return ACTIVITY_TITLES.get(history.to_status, LABELS.get(history.to_status, history.to_status))


@register.simple_tag
def nav_active(active_page, name):
    return "active" if active_page == name else ""


@register.simple_tag(takes_context=True)
def querystring(context, **kwargs):
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()
