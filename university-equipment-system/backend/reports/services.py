import csv
from datetime import datetime, time
from django.db.models import Case, CharField, Count, F, Q, Sum, Value, When
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.models import User
from borrowing.models import BorrowingTransaction
from inventory.models import Category, Equipment, Location
from reservations.models import Reservation
from reports.models import AuditLog


def log_audit(
    *,
    actor,
    action: str,
    target,
    previous_value=None,
    new_value=None,
    remarks: str = "",
) -> AuditLog:
    target_model = target.__class__.__name__
    target_id = str(getattr(target, "pk", "") or "")
    target_label = str(target)[:255]
    return AuditLog.objects.create(
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        action=action,
        target_model=target_model,
        target_id=target_id,
        target_label=target_label,
        previous_value=previous_value,
        new_value=new_value,
        remarks=remarks or "",
    )


def get_dashboard_kpis(user=None) -> dict:
    from borrowing.services import sync_overdue_transactions
    from accounts.permissions import (
        get_authorized_borrowings_queryset,
        get_authorized_equipment_queryset,
        get_authorized_reservations_queryset,
    )

    sync_overdue_transactions()
    today = timezone.localdate()
    now = timezone.now()

    if user and user.is_authenticated and user.is_custodian_role:
        eq_qs = get_authorized_equipment_queryset(user)
        res_qs = get_authorized_reservations_queryset(user)
        brw_qs = get_authorized_borrowings_queryset(user)
    else:
        eq_qs = Equipment.objects.all()
        res_qs = Reservation.objects.all()
        brw_qs = BorrowingTransaction.objects.all()

    refresh_time_sensitive_equipment_status(eq_qs)

    # Every equipment record falls in exactly one bucket: an inactive record
    # (is_active=False or status=INACTIVE) is never counted as anything else,
    # so the five status counts always add up to ``total_equipment``.
    status_counts = {
        row["bucket"]: row["n"]
        for row in eq_qs.annotate(
            bucket=Case(
                When(Q(is_active=False) | Q(status=Equipment.Status.INACTIVE), then=Value(Equipment.Status.INACTIVE)),
                default=F("status"),
                output_field=CharField(),
            )
        )
        .values("bucket")
        .annotate(n=Count("id"))
    }
    available_equipment = status_counts.get(Equipment.Status.AVAILABLE, 0)
    reserved_equipment = status_counts.get(Equipment.Status.RESERVED, 0)
    borrowed_equipment = status_counts.get(Equipment.Status.BORROWED, 0)
    maintenance_equipment = status_counts.get(Equipment.Status.UNDER_MAINTENANCE, 0)
    inactive_equipment = status_counts.get(Equipment.Status.INACTIVE, 0)
    total_equipment = sum(status_counts.values())
    total_units = eq_qs.aggregate(total=Sum("total_quantity"))["total"] or 0

    pending_qs = res_qs.filter(status=Reservation.Status.PENDING)
    pending_reservations = pending_qs.count()
    # Pending requests whose requested start time has already passed. They are
    # only flagged for admin review; their status is never changed automatically.
    pending_start_passed = pending_qs.filter(requested_start__lt=now).count()
    approved_reservations = res_qs.filter(
        status__in=[Reservation.Status.APPROVED, Reservation.Status.READY_FOR_ISSUANCE]
    ).count()
    open_borrowings = brw_qs.filter(
        status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
        actual_return_at__isnull=True,
    )
    active_borrowings = open_borrowings.count()
    overdue_transactions = open_borrowings.filter(status=BorrowingTransaction.Status.OVERDUE).count()
    returns_today = brw_qs.filter(
        status=BorrowingTransaction.Status.RETURNED,
        actual_return_at__date=today,
    ).count()

    # Utilization = (Reserved + Borrowed) / all active (non-inactive) equipment.
    active_pool = total_equipment - inactive_equipment
    utilized_pool = reserved_equipment + borrowed_equipment
    utilization_rate = round((utilized_pool / active_pool) * 100, 1) if active_pool > 0 else 0.0

    return {
        "total_equipment": total_equipment,
        "total_units": total_units,
        "available_equipment": available_equipment,
        "reserved_equipment": reserved_equipment,
        "borrowed_equipment": borrowed_equipment,
        "under_maintenance": maintenance_equipment,
        "inactive_equipment": inactive_equipment,
        "pending_reservations": pending_reservations,
        "pending_start_passed": pending_start_passed,
        "approved_reservations": approved_reservations,
        "active_borrowings": active_borrowings,
        "overdue_transactions": overdue_transactions,
        "returns_today": returns_today,
        "utilization_rate": utilization_rate,
    }


def refresh_time_sensitive_equipment_status(equipment_qs) -> int:
    """Re-run the existing availability sync for records whose status depends on the clock.

    ``Equipment.status`` is stored, and AVAILABLE <-> RESERVED depends on whether an
    approved reservation overlaps the next 24 hours. Without a refresh the dashboard could
    show stale classifications, so only the few candidate records are re-synced.
    """
    from datetime import timedelta

    from inventory.services import sync_equipment_availability_status

    now = timezone.now()
    candidates = (
        equipment_qs.filter(is_active=True)
        .filter(
            Q(status=Equipment.Status.RESERVED)
            | Q(
                status=Equipment.Status.AVAILABLE,
                reservations__status__in=[
                    Reservation.Status.APPROVED,
                    Reservation.Status.READY_FOR_ISSUANCE,
                ],
                reservations__requested_start__lte=now + timedelta(hours=24),
                reservations__requested_end__gte=now,
            )
        )
        .distinct()
    )
    changed = 0
    for equipment in candidates:
        previous = equipment.status
        sync_equipment_availability_status(equipment)
        if equipment.status != previous:
            changed += 1
    return changed


def _parse_date_bounds(date_from: str | None, date_to: str | None):
    start_dt = None
    end_dt = None
    if date_from:
        parsed = parse_date(date_from)
        if parsed:
            start_dt = timezone.make_aware(datetime.combine(parsed, time.min))
    if date_to:
        parsed = parse_date(date_to)
        if parsed:
            end_dt = timezone.make_aware(datetime.combine(parsed, time.max))
    return start_dt, end_dt


def build_reports_payload(
    *,
    user=None,
    date_from: str | None = None,
    date_to: str | None = None,
    category_id: str | None = None,
    location_id: str | None = None,
    equipment_id: str | None = None,
    borrower_id: str | None = None,
    custodian_id: str | None = None,
    status_filter: str | None = None,
) -> dict:
    from borrowing.services import sync_overdue_transactions
    from accounts.permissions import (
        get_authorized_borrowings_queryset,
        get_authorized_equipment_queryset,
        get_authorized_reservations_queryset,
    )

    sync_overdue_transactions()
    start_dt, end_dt = _parse_date_bounds(date_from, date_to)

    eq_qs = get_authorized_equipment_queryset(user) if (user and user.is_custodian_role) else Equipment.objects.all()
    res_qs = get_authorized_reservations_queryset(user) if (user and user.is_custodian_role) else Reservation.objects.all()
    brw_qs = get_authorized_borrowings_queryset(user) if (user and user.is_custodian_role) else BorrowingTransaction.objects.all()

    eq_qs = eq_qs.select_related("category", "location", "assigned_custodian")
    res_qs = res_qs.select_related("borrower", "equipment", "equipment__category", "equipment__location", "reviewer")
    brw_qs = brw_qs.select_related("borrower", "equipment", "equipment__category", "equipment__location", "issuing_custodian", "return_processor")

    if category_id:
        eq_qs = eq_qs.filter(category_id=category_id)
        res_qs = res_qs.filter(equipment__category_id=category_id)
        brw_qs = brw_qs.filter(equipment__category_id=category_id)
    if location_id:
        eq_qs = eq_qs.filter(location_id=location_id)
        res_qs = res_qs.filter(equipment__location_id=location_id)
        brw_qs = brw_qs.filter(equipment__location_id=location_id)
    if equipment_id:
        eq_qs = eq_qs.filter(pk=equipment_id)
        res_qs = res_qs.filter(equipment_id=equipment_id)
        brw_qs = brw_qs.filter(equipment_id=equipment_id)
    if borrower_id:
        res_qs = res_qs.filter(borrower_id=borrower_id)
        brw_qs = brw_qs.filter(borrower_id=borrower_id)
    if custodian_id:
        eq_qs = eq_qs.filter(assigned_custodian_id=custodian_id)
        res_qs = res_qs.filter(Q(reviewer_id=custodian_id) | Q(equipment__assigned_custodian_id=custodian_id))
        brw_qs = brw_qs.filter(Q(issuing_custodian_id=custodian_id) | Q(return_processor_id=custodian_id))
    if start_dt:
        res_qs = res_qs.filter(submitted_at__gte=start_dt)
        brw_qs = brw_qs.filter(issued_at__gte=start_dt)
    if end_dt:
        res_qs = res_qs.filter(submitted_at__lte=end_dt)
        brw_qs = brw_qs.filter(issued_at__lte=end_dt)
    if status_filter:
        res_qs = res_qs.filter(status=status_filter)
        brw_qs = brw_qs.filter(status=status_filter)

    inventory_by_category = list(
        eq_qs.values("category__id", "category__name", "category__code")
        .annotate(
            item_count=Count("id"),
            total_units=Sum("total_quantity"),
            available_units=Sum("available_quantity"),
        )
        .order_by("category__name")
    )
    inventory_by_location = list(
        eq_qs.values("location__id", "location__name", "location__building")
        .annotate(
            item_count=Count("id"),
            total_units=Sum("total_quantity"),
            available_units=Sum("available_quantity"),
        )
        .order_by("location__name")
    )
    inventory_by_condition = list(
        eq_qs.values("condition").annotate(count=Count("id")).order_by("condition")
    )
    inventory_by_status = list(
        eq_qs.values("status").annotate(count=Count("id")).order_by("status")
    )

    frequently_borrowed = list(
        brw_qs.values(
            "equipment__id",
            "equipment__asset_code",
            "equipment__name",
            "equipment__category__name",
        )
        .annotate(
            borrow_count=Count("id"),
            total_units_borrowed=Sum("quantity"),
        )
        .order_by("-borrow_count", "equipment__name")[:10]
    )

    borrowing_by_borrower = list(
        brw_qs.values(
            "borrower__id",
            "borrower__username",
            "borrower__first_name",
            "borrower__last_name",
            "borrower__university_id",
            "borrower__department",
        )
        .annotate(
            total_borrowings=Count("id"),
            active_count=Count("id", filter=Q(status=BorrowingTransaction.Status.ACTIVE)),
            overdue_count=Count("id", filter=Q(status=BorrowingTransaction.Status.OVERDUE)),
            returned_count=Count("id", filter=Q(status=BorrowingTransaction.Status.RETURNED)),
        )
        .order_by("-total_borrowings")[:15]
    )

    overdue_qs = brw_qs.filter(status=BorrowingTransaction.Status.OVERDUE)
    return_qs = brw_qs.filter(status=BorrowingTransaction.Status.RETURNED)

    return {
        "kpis": get_dashboard_kpis(user),
        "inventory_summary": {
            "total_items": eq_qs.count(),
            "available_items": eq_qs.filter(is_active=True, status=Equipment.Status.AVAILABLE).count(),
            "borrowed_items": eq_qs.filter(is_active=True, status=Equipment.Status.BORROWED).count(),
            "by_category": inventory_by_category,
            "by_location": inventory_by_location,
            "by_condition": inventory_by_condition,
            "by_status": inventory_by_status,
        },
        "reservation_summary": {
            "total": res_qs.count(),
            "by_status": list(res_qs.values("status").annotate(count=Count("id")).order_by("status")),
        },
        "borrowing_summary": {
            "total": brw_qs.count(),
            "active": brw_qs.filter(status=BorrowingTransaction.Status.ACTIVE).count(),
            "overdue": overdue_qs.count(),
            "returned": return_qs.count(),
        },
        "frequently_borrowed": frequently_borrowed,
        "borrowing_by_borrower": borrowing_by_borrower,
        "equipment_queryset": eq_qs,
        "reservations_queryset": res_qs,
        "borrowings_queryset": brw_qs,
        "overdue_queryset": overdue_qs,
        "returns_queryset": return_qs,
    }


def export_queryset_to_csv(filename: str, headers: list[str], rows) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response
