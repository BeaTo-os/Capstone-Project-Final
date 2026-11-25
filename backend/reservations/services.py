from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.permissions import can_custodian_manage_equipment
from borrowing.models import BorrowingTransaction
from inventory.models import Equipment
from inventory.services import sync_equipment_availability_status
from notifications.models import Notification
from notifications.services import create_notification, notify_custodians_for_equipment
from reports.services import log_audit
from reservations.models import Reservation


def check_equipment_availability(
    *,
    equipment: Equipment,
    requested_start,
    requested_end,
    quantity: int = 1,
    exclude_reservation_id: int | None = None,
) -> dict:
    if requested_start is None or requested_end is None:
        raise ValidationError("Requested start and end date/time are required.")
    if requested_end <= requested_start:
        raise ValidationError("Requested end date/time must be after requested start date/time.")
    if quantity < 1:
        raise ValidationError("Requested quantity must be at least 1.")

    if not equipment.is_active or equipment.status == Equipment.Status.INACTIVE:
        return {
            "available": False,
            "reason": "This equipment is inactive and cannot be reserved.",
            "total_quantity": equipment.total_quantity,
            "max_committed_units": equipment.total_quantity,
            "available_units": 0,
            "requested_quantity": quantity,
            "conflicts": [],
        }

    if (
        equipment.status == Equipment.Status.UNDER_MAINTENANCE
        or equipment.condition in {Equipment.Condition.DAMAGED, Equipment.Condition.UNDER_MAINTENANCE}
    ):
        return {
            "available": False,
            "reason": f"This equipment is currently {equipment.get_condition_display()} / Under Maintenance.",
            "total_quantity": equipment.total_quantity,
            "max_committed_units": equipment.total_quantity,
            "available_units": 0,
            "requested_quantity": quantity,
            "conflicts": [],
        }

    if quantity > equipment.total_quantity:
        return {
            "available": False,
            "reason": f"Requested quantity ({quantity}) exceeds total inventory quantity ({equipment.total_quantity}).",
            "total_quantity": equipment.total_quantity,
            "max_committed_units": 0,
            "available_units": equipment.total_quantity,
            "requested_quantity": quantity,
            "conflicts": [],
        }

    overlapping_reservations = Reservation.objects.filter(
        equipment=equipment,
        status__in=Reservation.ACTIVE_HOLD_STATUSES,
        requested_start__lt=requested_end,
        requested_end__gt=requested_start,
    )
    if exclude_reservation_id:
        overlapping_reservations = overlapping_reservations.exclude(pk=exclude_reservation_id)

    now = timezone.now()
    overlapping_borrowings = BorrowingTransaction.objects.filter(
        equipment=equipment,
        status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
        issued_at__lt=requested_end,
    ).filter(
        Q(expected_return_at__gt=requested_start)
        | Q(status=BorrowingTransaction.Status.OVERDUE)
        | Q(expected_return_at__lt=now)
    )

    events = []
    conflicts = []

    for res in overlapping_reservations.select_related("borrower"):
        s = max(res.requested_start, requested_start)
        e = min(res.requested_end, requested_end)
        if e > s:
            events.append((s, res.quantity))
            events.append((e, -res.quantity))
            conflicts.append(
                {
                    "type": "reservation",
                    "reference": res.reference_number,
                    "status": res.status,
                    "quantity": res.quantity,
                    "start": res.requested_start.isoformat(),
                    "end": res.requested_end.isoformat(),
                }
            )

    for brw in overlapping_borrowings.select_related("borrower"):
        effective_end = max(brw.expected_return_at, now)
        if brw.status == BorrowingTransaction.Status.OVERDUE or brw.expected_return_at < now:
            effective_end = max(effective_end, requested_end)
        s = max(brw.issued_at, requested_start)
        e = min(effective_end, requested_end)
        if e > s:
            events.append((s, brw.quantity))
            events.append((e, -brw.quantity))
            conflicts.append(
                {
                    "type": "borrowing",
                    "reference": brw.transaction_reference,
                    "status": brw.status,
                    "quantity": brw.quantity,
                    "start": brw.issued_at.isoformat(),
                    "end": brw.expected_return_at.isoformat(),
                }
            )

    events.sort(key=lambda item: (item[0], item[1]))
    running = 0
    max_committed = 0
    for _, delta in events:
        running += delta
        if running > max_committed:
            max_committed = running

    available_units = max(0, equipment.total_quantity - max_committed)
    is_available = available_units >= quantity

    if is_available:
        reason = f"{available_units} unit(s) available for the requested schedule."
    else:
        refs = ", ".join(c["reference"] for c in conflicts[:3])
        reason = (
            f"Schedule conflict: only {available_units} of {equipment.total_quantity} unit(s) "
            f"available during this window (conflicts: {refs or 'existing hold'})."
        )

    return {
        "available": is_available,
        "reason": reason,
        "total_quantity": equipment.total_quantity,
        "max_committed_units": max_committed,
        "available_units": available_units,
        "requested_quantity": quantity,
        "conflicts": conflicts,
    }


@transaction.atomic
def create_reservation(
    *,
    borrower,
    equipment_id: int,
    requested_start,
    requested_end,
    purpose: str,
    quantity: int = 1,
) -> Reservation:
    if not purpose or not purpose.strip():
        raise ValidationError("Borrowing purpose is required.")

    if requested_start < timezone.now() - timedelta(minutes=5):
        raise ValidationError("Requested start date/time cannot be in the past.")

    equipment = Equipment.objects.select_for_update().get(pk=equipment_id)
    availability = check_equipment_availability(
        equipment=equipment,
        requested_start=requested_start,
        requested_end=requested_end,
        quantity=quantity,
    )
    if not availability["available"]:
        raise ValidationError(availability["reason"])

    reservation = Reservation.objects.create(
        borrower=borrower,
        equipment=equipment,
        quantity=quantity,
        requested_start=requested_start,
        requested_end=requested_end,
        purpose=purpose.strip(),
        status=Reservation.Status.PENDING,
    )

    log_audit(
        actor=borrower,
        action="RESERVATION_CREATED",
        target=reservation,
        new_value={
            "status": reservation.status,
            "equipment": equipment.asset_code,
            "quantity": quantity,
            "requested_start": requested_start.isoformat(),
            "requested_end": requested_end.isoformat(),
        },
        remarks=purpose.strip(),
    )

    create_notification(
        recipient=borrower,
        notification_type=Notification.NotificationType.RESERVATION_SUBMITTED,
        title=f"Reservation {reservation.reference_number} Submitted",
        message=(
            f"Your reservation request for {equipment.name} ({equipment.asset_code}) "
            f"has been submitted and is pending custodian review."
        ),
        reservation=reservation,
        equipment=equipment,
    )
    notify_custodians_for_equipment(
        equipment=equipment,
        notification_type=Notification.NotificationType.RESERVATION_SUBMITTED,
        title=f"New Reservation Request: {reservation.reference_number}",
        message=(
            f"{borrower.display_name} requested {quantity}x {equipment.name} ({equipment.asset_code}) "
            f"from {timezone.localtime(requested_start):%b %d, %Y %I:%M %p} "
            f"to {timezone.localtime(requested_end):%b %d, %Y %I:%M %p}."
        ),
        reservation=reservation,
        exclude_user_id=borrower.id,
    )
    return reservation


@transaction.atomic
def approve_reservation(
    *,
    reservation_id: int,
    reviewer,
    remarks: str = "",
    mark_ready: bool = False,
) -> Reservation:
    reservation = (
        Reservation.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=reservation_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=reservation.equipment_id)

    if not can_custodian_manage_equipment(reviewer, equipment):
        raise PermissionDenied("You are not authorized to approve reservations for this equipment.")
    if reservation.borrower_id == reviewer.id:
        raise ValidationError("You cannot approve your own reservation request.")
    if reservation.status != Reservation.Status.PENDING:
        raise ValidationError(
            f"Only Pending reservations can be approved. Current status is {reservation.get_status_display()}."
        )

    availability = check_equipment_availability(
        equipment=equipment,
        requested_start=reservation.requested_start,
        requested_end=reservation.requested_end,
        quantity=reservation.quantity,
        exclude_reservation_id=reservation.id,
    )
    if not availability["available"]:
        raise ValidationError(availability["reason"])

    prev_status = reservation.status
    new_status = Reservation.Status.READY_FOR_ISSUANCE if mark_ready else Reservation.Status.APPROVED
    reservation.status = new_status
    reservation.reviewer = reviewer
    reservation.reviewed_at = timezone.now()
    reservation.review_remarks = (remarks or "").strip()
    reservation.save()

    sync_equipment_availability_status(equipment)

    log_audit(
        actor=reviewer,
        action="RESERVATION_APPROVED",
        target=reservation,
        previous_value={"status": prev_status},
        new_value={"status": reservation.status, "review_remarks": reservation.review_remarks},
        remarks=reservation.review_remarks or "Reservation approved",
    )

    notif_type = (
        Notification.NotificationType.READY_FOR_ISSUANCE
        if mark_ready
        else Notification.NotificationType.RESERVATION_APPROVED
    )
    title_verb = "Ready for Issuance" if mark_ready else "Approved"
    create_notification(
        recipient=reservation.borrower,
        notification_type=notif_type,
        title=f"Reservation {reservation.reference_number} {title_verb}",
        message=(
            f"Your reservation for {equipment.name} ({equipment.asset_code}) has been marked "
            f"{title_verb} by {reviewer.display_name}."
            + (f" Remarks: {reservation.review_remarks}" if reservation.review_remarks else "")
        ),
        reservation=reservation,
        equipment=equipment,
    )
    return reservation


@transaction.atomic
def reject_reservation(*, reservation_id: int, reviewer, remarks: str) -> Reservation:
    if not remarks or not remarks.strip():
        raise ValidationError("A rejection reason/remark is required.")

    reservation = (
        Reservation.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=reservation_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=reservation.equipment_id)

    if not can_custodian_manage_equipment(reviewer, equipment):
        raise PermissionDenied("You are not authorized to reject reservations for this equipment.")
    if reservation.borrower_id == reviewer.id:
        raise ValidationError("You cannot review your own reservation request.")
    if reservation.status != Reservation.Status.PENDING:
        raise ValidationError(
            f"Only Pending reservations can be rejected. Current status is {reservation.get_status_display()}."
        )

    prev_status = reservation.status
    reservation.status = Reservation.Status.REJECTED
    reservation.reviewer = reviewer
    reservation.reviewed_at = timezone.now()
    reservation.review_remarks = remarks.strip()
    reservation.save()

    sync_equipment_availability_status(equipment)

    log_audit(
        actor=reviewer,
        action="RESERVATION_REJECTED",
        target=reservation,
        previous_value={"status": prev_status},
        new_value={"status": reservation.status, "review_remarks": reservation.review_remarks},
        remarks=reservation.review_remarks,
    )

    create_notification(
        recipient=reservation.borrower,
        notification_type=Notification.NotificationType.RESERVATION_REJECTED,
        title=f"Reservation {reservation.reference_number} Rejected",
        message=(
            f"Your reservation for {equipment.name} ({equipment.asset_code}) was rejected. "
            f"Reason: {reservation.review_remarks}"
        ),
        reservation=reservation,
        equipment=equipment,
    )
    return reservation


@transaction.atomic
def mark_reservation_ready(*, reservation_id: int, custodian, remarks: str = "") -> Reservation:
    reservation = (
        Reservation.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=reservation_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=reservation.equipment_id)

    if not can_custodian_manage_equipment(custodian, equipment):
        raise PermissionDenied("You are not authorized to update reservations for this equipment.")
    if reservation.status != Reservation.Status.APPROVED:
        raise ValidationError("Only Approved reservations can be marked Ready for Issuance.")

    availability = check_equipment_availability(
        equipment=equipment,
        requested_start=reservation.requested_start,
        requested_end=reservation.requested_end,
        quantity=reservation.quantity,
        exclude_reservation_id=reservation.id,
    )
    if not availability["available"]:
        raise ValidationError(availability["reason"])

    prev_status = reservation.status
    reservation.status = Reservation.Status.READY_FOR_ISSUANCE
    if remarks.strip():
        reservation.review_remarks = remarks.strip()
    reservation.save()

    sync_equipment_availability_status(equipment)

    log_audit(
        actor=custodian,
        action="RESERVATION_READY",
        target=reservation,
        previous_value={"status": prev_status},
        new_value={"status": reservation.status},
        remarks=remarks or "Marked ready for issuance",
    )

    create_notification(
        recipient=reservation.borrower,
        notification_type=Notification.NotificationType.READY_FOR_ISSUANCE,
        title=f"Equipment Ready for Pickup: {reservation.reference_number}",
        message=(
            f"{equipment.name} ({equipment.asset_code}) is ready for issuance at {equipment.location.full_label}."
        ),
        reservation=reservation,
        equipment=equipment,
    )
    return reservation


@transaction.atomic
def cancel_reservation(*, reservation_id: int, actor, reason: str = "") -> Reservation:
    reservation = (
        Reservation.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=reservation_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=reservation.equipment_id)

    is_owner = reservation.borrower_id == actor.id
    is_authorized_staff = can_custodian_manage_equipment(actor, equipment)
    if not (is_owner or is_authorized_staff):
        raise PermissionDenied("You do not have permission to cancel this reservation.")

    if not reservation.is_cancellable:
        raise ValidationError(
            f"Reservations in status {reservation.get_status_display()} cannot be cancelled."
        )

    prev_status = reservation.status
    reservation.status = Reservation.Status.CANCELLED
    reservation.cancelled_by = actor
    reservation.cancelled_at = timezone.now()
    reservation.cancellation_reason = (reason or "").strip() or "Cancelled by user"
    reservation.save()

    sync_equipment_availability_status(equipment)

    log_audit(
        actor=actor,
        action="RESERVATION_CANCELLED",
        target=reservation,
        previous_value={"status": prev_status},
        new_value={"status": reservation.status, "reason": reservation.cancellation_reason},
        remarks=reservation.cancellation_reason,
    )

    create_notification(
        recipient=reservation.borrower,
        notification_type=Notification.NotificationType.RESERVATION_CANCELLED,
        title=f"Reservation {reservation.reference_number} Cancelled",
        message=(
            f"Reservation {reservation.reference_number} for {equipment.name} ({equipment.asset_code}) "
            f"was cancelled. Reason: {reservation.cancellation_reason}"
        ),
        reservation=reservation,
        equipment=equipment,
    )
    if is_owner:
        notify_custodians_for_equipment(
            equipment=equipment,
            notification_type=Notification.NotificationType.RESERVATION_CANCELLED,
            title=f"Reservation Cancelled: {reservation.reference_number}",
            message=f"{reservation.borrower.display_name} cancelled reservation {reservation.reference_number}.",
            reservation=reservation,
            exclude_user_id=actor.id,
        )
    return reservation
