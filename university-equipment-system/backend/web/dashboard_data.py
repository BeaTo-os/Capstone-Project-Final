"""Presentation-layer helpers for the admin/custodian dashboard.

Everything here is derived from live database records; nothing is hard-coded or seeded.
"""

import re

from django.db.models import Count, Q, Sum
from django.urls import reverse
from django.utils import timezone

from inventory.models import Equipment
from reports.models import AuditLog

MAX_CATEGORY_ROWS = 10

STATUS_BREAKDOWN = [
    # key in kpis, label, chart color, hint shown on hover
    # Semantic palette: green = available, blue = reserved (info), brand pink = borrowed,
    # amber = maintenance, neutral = inactive.
    ("available_equipment", "Available", "#3FA66B", "Active and free to reserve or borrow"),
    ("reserved_equipment", "Reserved", "#5B9BD5", "Approved reservation starting within 24 hours"),
    ("borrowed_equipment", "Borrowed", "#E88EAD", "All units currently issued to borrowers"),
    ("under_maintenance", "Under Maintenance", "#F2A93B", "Damaged or in maintenance; not reservable"),
    ("inactive_equipment", "Inactive", "#B9B3BE", "Deactivated; excluded from utilization"),
]


def _percent(part: int, whole: int) -> float:
    return round((part / whole) * 100, 1) if whole else 0.0


def build_status_breakdown(kpis: dict) -> list[dict]:
    """One row per status (zero-value statuses included) with count and share of all equipment."""
    total = kpis["total_equipment"]
    return [
        {
            "label": label,
            "count": kpis[key],
            "percent": _percent(kpis[key], total),
            "color": color,
            "hint": hint,
        }
        for key, label, color, hint in STATUS_BREAKDOWN
    ]


def build_category_rows(eq_qs) -> dict:
    """Equipment records per category (largest first); the tail is grouped as "Other"."""
    stats = list(
        eq_qs.values("category_id", "category__name")
        .annotate(items=Count("id"), units=Sum("total_quantity"))
        .order_by("-items", "category__name")
    )
    total_items = sum(row["items"] for row in stats)
    rows = [
        {
            "id": row["category_id"],
            "name": row["category__name"],
            "items": row["items"],
            "units": row["units"] or 0,
            "percent": _percent(row["items"], total_items),
        }
        for row in stats[:MAX_CATEGORY_ROWS]
    ]
    rest = stats[MAX_CATEGORY_ROWS:]
    if rest:
        items = sum(row["items"] for row in rest)
        rows.append(
            {
                "id": None,
                "name": f"Other ({len(rest)} categories)",
                "items": items,
                "units": sum(row["units"] or 0 for row in rest),
                "percent": _percent(items, total_items),
            }
        )
    peak = max((row["items"] for row in rows), default=0)
    for row in rows:
        row["bar"] = max(4, round(row["items"] / peak * 100)) if peak else 0
    return {"rows": rows, "total_items": total_items, "category_count": len(stats)}


ACTION_META = {
    "EQUIPMENT_ISSUED": ("Issued", "info", "lu-package-open"),
    "EQUIPMENT_RETURNED": ("Returned", "success", "lu-package-check"),
    "RESERVATION_CREATED": ("Reservation submitted", "primary", "lu-calendar-plus"),
    "RESERVATION_APPROVED": ("Reservation approved", "success", "lu-circle-check"),
    "RESERVATION_REJECTED": ("Reservation rejected", "danger", "lu-circle-x"),
    "RESERVATION_CANCELLED": ("Reservation cancelled", "muted", "lu-ban"),
    "OVERDUE_FLAGGED": ("Flagged overdue", "danger", "lu-triangle-alert"),
    "REMINDER_SENT": ("Reminder sent", "warning", "lu-bell-ring"),
    "EQUIPMENT_CREATED": ("Equipment registered", "primary", "lu-circle-plus"),
    "CONDITION_CHANGED": ("Condition updated", "warning", "lu-wrench"),
}

# Remarks that merely repeat the event title add no information.
GENERIC_REMARKS = {"equipment issued to borrower", "equipment returned"}

# "BRW-2026-00005 - EQP-MIC-001 (Returned)" -> reference + asset code. The trailing
# "(Status)" is the status *at the time of the event*, so it is dropped from the display.
_TRANSACTION_LABEL = re.compile(r"^(?P<ref>[A-Z]+-\d{4}-\d+) - (?P<asset>[^()]+?)(?: \([^)]*\))?$")
_EQUIPMENT_LABEL = re.compile(r"^\[(?P<asset>[^\]]+)\]\s*(?P<name>.*)$")
_DETAIL_URLS = {
    "BorrowingTransaction": "web:borrowing_detail",
    "Reservation": "web:reservation_detail",
    "Equipment": "web:equipment_detail",
}


def build_activity_feed(user, *, eq_qs, res_qs, brw_qs, limit: int = 8) -> list[dict]:
    """Newest-first audit events, de-duplicated, scoped to what ``user`` may see."""
    logs = AuditLog.objects.select_related("actor")
    if getattr(user, "is_custodian_role", False):
        logs = logs.filter(
            Q(actor=user)
            | Q(target_model="Equipment", target_id__in=[str(i) for i in eq_qs.values_list("id", flat=True)])
            | Q(target_model="Reservation", target_id__in=[str(i) for i in res_qs.values_list("id", flat=True)])
            | Q(
                target_model="BorrowingTransaction",
                target_id__in=[str(i) for i in brw_qs.values_list("id", flat=True)],
            )
        )
    candidates = list(logs.order_by("-created_at", "-id")[: limit * 4])

    entries, seen = [], set()
    for log in candidates:
        # Collapse repeats of the same event on the same record within the same minute.
        key = (log.action, log.target_model, log.target_id, log.created_at.replace(second=0, microsecond=0))
        if key in seen:
            continue
        seen.add(key)
        entries.append(log)
        if len(entries) == limit:
            break

    asset_codes = set()
    parsed = {}
    for log in entries:
        match = _TRANSACTION_LABEL.match(log.target_label)
        if match and log.target_model in {"BorrowingTransaction", "Reservation"}:
            parsed[log.pk] = ("transaction", match.group("ref"), match.group("asset").strip())
            asset_codes.add(match.group("asset").strip())
            continue
        match = _EQUIPMENT_LABEL.match(log.target_label)
        if match and log.target_model == "Equipment":
            parsed[log.pk] = ("equipment", match.group("asset"), match.group("name").strip())
    names = dict(Equipment.objects.filter(asset_code__in=asset_codes).values_list("asset_code", "name"))

    feed = []
    for log in entries:
        title, tone, icon = ACTION_META.get(
            log.action, (log.action.replace("_", " ").capitalize(), "primary", "lu-history")
        )
        kind = parsed.get(log.pk)
        if kind and kind[0] == "transaction":
            reference, subject = kind[1], f"{names.get(kind[2], kind[2])} ({kind[2]})"
        elif kind:
            reference, subject = kind[1], kind[2]
        else:
            reference, subject = log.target_model, log.target_label

        url_name = _DETAIL_URLS.get(log.target_model)
        url = reverse(url_name, args=[log.target_id]) if url_name and log.target_id.isdigit() else ""
        remarks = (log.remarks or "").strip()
        feed.append(
            {
                "title": title,
                "tone": tone,
                "icon": icon,
                "reference": reference,
                "subject": subject,
                "url": url,
                "actor": log.actor.display_name if log.actor else "System",
                "remarks": "" if remarks.lower() in GENERIC_REMARKS else remarks,
                "created_at": log.created_at,
            }
        )
    return feed


def annotate_pending_queue(reservations) -> list:
    """Flag pending reservations whose requested start time has already passed."""
    now = timezone.now()
    items = list(reservations)
    for res in items:
        res.start_passed = res.requested_start < now
    return items
