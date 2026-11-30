from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from inventory.models import Equipment
from reports.services import log_audit


def sync_equipment_availability_status(equipment: Equipment) -> Equipment:
    from borrowing.models import BorrowingTransaction
    from reservations.models import Reservation

    if not equipment.is_active:
        equipment.status = Equipment.Status.INACTIVE
        equipment.available_quantity = 0
        equipment.save(update_fields=["status", "available_quantity", "updated_at"])
        return equipment

    active_borrowed_qty = (
        BorrowingTransaction.objects.filter(
            equipment=equipment,
            status__in=[
                BorrowingTransaction.Status.ACTIVE,
                BorrowingTransaction.Status.OVERDUE,
            ],
        ).aggregate(total=Sum("quantity"))["total"]
        or 0
    )

    avail = max(0, equipment.total_quantity - active_borrowed_qty)
    equipment.available_quantity = avail

    if equipment.condition in {
        Equipment.Condition.DAMAGED,
        Equipment.Condition.UNDER_MAINTENANCE,
    }:
        if active_borrowed_qty >= equipment.total_quantity:
            equipment.status = Equipment.Status.BORROWED
        else:
            equipment.status = Equipment.Status.UNDER_MAINTENANCE
    elif avail == 0:
        equipment.status = Equipment.Status.BORROWED
    else:
        now = timezone.now()
        window_end = now + timedelta(hours=24)
        reserved_now_qty = (
            Reservation.objects.filter(
                equipment=equipment,
                status__in=[
                    Reservation.Status.READY_FOR_ISSUANCE,
                    Reservation.Status.APPROVED,
                ],
                requested_start__lte=window_end,
                requested_end__gte=now,
            ).aggregate(total=Sum("quantity"))["total"]
            or 0
        )
        if reserved_now_qty >= avail:
            equipment.status = Equipment.Status.RESERVED
        else:
            equipment.status = Equipment.Status.AVAILABLE

    equipment.save(update_fields=["status", "available_quantity", "updated_at"])
    return equipment


@transaction.atomic
def deactivate_equipment(*, equipment: Equipment, actor, reason: str = "") -> Equipment:
    from borrowing.models import BorrowingTransaction
    from reservations.models import Reservation

    equipment = Equipment.objects.select_for_update().get(pk=equipment.pk)
    if not equipment.is_active:
        raise ValidationError("Equipment is already inactive.")

    if BorrowingTransaction.objects.filter(
        equipment=equipment,
        status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
    ).exists():
        raise ValidationError(
            "Cannot deactivate equipment while it has active or overdue borrowing transactions."
        )

    if Reservation.objects.filter(
        equipment=equipment,
        status__in=[
            Reservation.Status.APPROVED,
            Reservation.Status.READY_FOR_ISSUANCE,
            Reservation.Status.ISSUED,
        ],
    ).exists():
        raise ValidationError(
            "Cannot deactivate equipment while it has approved or ready reservations. Cancel or complete them first."
        )

    prev = {"is_active": equipment.is_active, "status": equipment.status}
    equipment.is_active = False
    equipment.status = Equipment.Status.INACTIVE
    equipment.available_quantity = 0
    equipment.deactivated_at = timezone.now()
    equipment.deactivated_by = actor
    equipment.deactivation_reason = reason.strip()
    equipment.save()

    log_audit(
        actor=actor,
        action="EQUIPMENT_DEACTIVATED",
        target=equipment,
        previous_value=prev,
        new_value={"is_active": False, "status": equipment.status},
        remarks=reason or "Equipment deactivated",
    )
    return equipment


@transaction.atomic
def activate_equipment(*, equipment: Equipment, actor) -> Equipment:
    equipment = Equipment.objects.select_for_update().get(pk=equipment.pk)
    if equipment.is_active:
        raise ValidationError("Equipment is already active.")

    prev = {"is_active": equipment.is_active, "status": equipment.status}
    equipment.is_active = True
    equipment.deactivated_at = None
    equipment.deactivated_by = None
    equipment.deactivation_reason = ""
    equipment.save()
    sync_equipment_availability_status(equipment)

    log_audit(
        actor=actor,
        action="EQUIPMENT_REACTIVATED",
        target=equipment,
        previous_value=prev,
        new_value={"is_active": True, "status": equipment.status},
        remarks="Equipment reactivated",
    )
    return equipment
