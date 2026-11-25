from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from accounts.permissions import can_custodian_manage_equipment
from borrowing.models import BorrowingTransaction
from inventory.models import Equipment
from inventory.services import sync_equipment_availability_status
from notifications.models import Notification
from notifications.services import create_notification, notify_custodians_for_equipment
from reports.services import log_audit
from reservations.models import Reservation


@transaction.atomic
def issue_equipment(
    *,
    reservation_id: int,
    custodian,
    expected_return_at,
    condition_before_release: str | None = None,
    accessories_included: str = "",
    release_remarks: str = "",
    issued_at=None,
) -> BorrowingTransaction:
    reservation = (
        Reservation.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=reservation_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=reservation.equipment_id)

    if not can_custodian_manage_equipment(custodian, equipment):
        raise PermissionDenied("You are not authorized to issue this equipment.")

    if not reservation.is_issuable:
        raise ValidationError(
            f"Only Approved or Ready for Issuance reservations can be issued. "
            f"Current status is {reservation.get_status_display()}."
        )

    if hasattr(reservation, "borrowing_transaction"):
        raise ValidationError("A borrowing transaction already exists for this reservation.")

    if not equipment.is_active or equipment.status == Equipment.Status.INACTIVE:
        raise ValidationError("Cannot issue inactive equipment.")

    if equipment.condition in {
        Equipment.Condition.DAMAGED,
        Equipment.Condition.UNDER_MAINTENANCE,
    } or equipment.status == Equipment.Status.UNDER_MAINTENANCE:
        raise ValidationError("Cannot issue equipment that is damaged or under maintenance.")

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
    remaining_stock = equipment.total_quantity - active_borrowed_qty
    if remaining_stock < reservation.quantity:
        raise ValidationError(
            f"Insufficient available stock for issuance ({remaining_stock} available, {reservation.quantity} requested)."
        )

    release_time = issued_at or timezone.now()
    if expected_return_at is None or expected_return_at <= release_time:
        raise ValidationError("Expected return date/time must be after the actual issued date/time.")

    release_cond = condition_before_release or equipment.condition
    borrowing = BorrowingTransaction.objects.create(
        reservation=reservation,
        borrower=reservation.borrower,
        equipment=equipment,
        quantity=reservation.quantity,
        issued_at=release_time,
        expected_return_at=expected_return_at,
        issuing_custodian=custodian,
        condition_before_release=release_cond,
        accessories_included=(accessories_included or "").strip(),
        release_remarks=(release_remarks or "").strip(),
        status=BorrowingTransaction.Status.ACTIVE,
    )

    prev_res_status = reservation.status
    reservation.status = Reservation.Status.ISSUED
    reservation.save(update_fields=["status", "updated_at"])

    if release_cond != equipment.condition:
        equipment.condition = release_cond
        equipment.save(update_fields=["condition", "updated_at"])
    sync_equipment_availability_status(equipment)

    log_audit(
        actor=custodian,
        action="EQUIPMENT_ISSUED",
        target=borrowing,
        previous_value={"reservation_status": prev_res_status},
        new_value={
            "transaction_reference": borrowing.transaction_reference,
            "reservation_status": reservation.status,
            "equipment_status": equipment.status,
            "condition_before_release": release_cond,
            "expected_return_at": expected_return_at.isoformat(),
        },
        remarks=release_remarks or "Equipment issued to borrower",
    )

    create_notification(
        recipient=reservation.borrower,
        notification_type=Notification.NotificationType.EQUIPMENT_ISSUED,
        title=f"Equipment Issued: {borrowing.transaction_reference}",
        message=(
            f"{equipment.name} ({equipment.asset_code}) has been issued to you by "
            f"{custodian.display_name}. Expected return: "
            f"{timezone.localtime(expected_return_at):%b %d, %Y %I:%M %p}."
        ),
        reservation=reservation,
        borrowing=borrowing,
        equipment=equipment,
    )
    return borrowing


@transaction.atomic
def process_return(
    *,
    borrowing_id: int,
    custodian,
    condition_on_return: str,
    missing_accessories: str = "",
    damage_reported: bool = False,
    damage_notes: str = "",
    return_remarks: str = "",
    return_photo=None,
    actual_return_at=None,
) -> BorrowingTransaction:
    borrowing = (
        BorrowingTransaction.objects.select_for_update()
        .select_related("equipment", "borrower")
        .get(pk=borrowing_id)
    )
    equipment = Equipment.objects.select_for_update().get(pk=borrowing.equipment_id)

    if not can_custodian_manage_equipment(custodian, equipment):
        raise PermissionDenied("You are not authorized to process returns for this equipment.")

    if borrowing.status == BorrowingTransaction.Status.RETURNED or borrowing.actual_return_at is not None:
        raise ValidationError("This borrowing transaction has already been returned.")

    if not condition_on_return:
        raise ValidationError("Returned equipment condition is required.")

    if damage_reported and not (damage_notes or "").strip():
        raise ValidationError("Please provide damage notes when damage is reported.")

    return_time = actual_return_at or timezone.now()
    if return_time < borrowing.issued_at:
        raise ValidationError("Actual return time cannot be earlier than issuance time.")

    prev_brw_status = borrowing.status
    prev_eq_condition = equipment.condition
    prev_eq_status = equipment.status

    borrowing.actual_return_at = return_time
    borrowing.return_processor = custodian
    borrowing.condition_on_return = condition_on_return
    borrowing.missing_accessories = (missing_accessories or "").strip()
    borrowing.damage_reported = bool(damage_reported)
    borrowing.damage_notes = (damage_notes or "").strip()
    borrowing.return_remarks = (return_remarks or "").strip()
    if return_photo is not None:
        borrowing.return_photo = return_photo
    borrowing.status = BorrowingTransaction.Status.RETURNED
    borrowing.save()

    if borrowing.reservation_id:
        res = Reservation.objects.select_for_update().get(pk=borrowing.reservation_id)
        res.status = Reservation.Status.COMPLETED
        res.save(update_fields=["status", "updated_at"])

    new_condition = condition_on_return
    if damage_reported and new_condition not in {
        Equipment.Condition.DAMAGED,
        Equipment.Condition.UNDER_MAINTENANCE,
    }:
        new_condition = Equipment.Condition.DAMAGED

    equipment.condition = new_condition
    equipment.save(update_fields=["condition", "updated_at"])
    sync_equipment_availability_status(equipment)

    log_audit(
        actor=custodian,
        action="EQUIPMENT_RETURNED",
        target=borrowing,
        previous_value={
            "borrowing_status": prev_brw_status,
            "equipment_condition": prev_eq_condition,
            "equipment_status": prev_eq_status,
        },
        new_value={
            "borrowing_status": borrowing.status,
            "condition_on_return": condition_on_return,
            "damage_reported": borrowing.damage_reported,
            "equipment_condition": equipment.condition,
            "equipment_status": equipment.status,
        },
        remarks=borrowing.return_remarks or borrowing.damage_notes or "Equipment returned",
    )

    if prev_eq_condition != equipment.condition:
        log_audit(
            actor=custodian,
            action="CONDITION_CHANGED",
            target=equipment,
            previous_value={"condition": prev_eq_condition, "status": prev_eq_status},
            new_value={"condition": equipment.condition, "status": equipment.status},
            remarks=f"Updated upon return of {borrowing.transaction_reference}",
        )

    create_notification(
        recipient=borrowing.borrower,
        notification_type=Notification.NotificationType.EQUIPMENT_RETURNED,
        title=f"Equipment Returned: {borrowing.transaction_reference}",
        message=(
            f"Return of {equipment.name} ({equipment.asset_code}) was recorded by "
            f"{custodian.display_name} in {equipment.get_condition_display()} condition."
        ),
        reservation=borrowing.reservation,
        borrowing=borrowing,
        equipment=equipment,
    )
    return borrowing


@transaction.atomic
def sync_overdue_transactions() -> int:
    now = timezone.now()
    overdue_candidates = (
        BorrowingTransaction.objects.select_for_update()
        .select_related("equipment", "borrower", "equipment__location")
        .filter(
            status=BorrowingTransaction.Status.ACTIVE,
            actual_return_at__isnull=True,
            expected_return_at__lt=now,
        )
    )

    updated_count = 0
    for brw in overdue_candidates:
        brw.status = BorrowingTransaction.Status.OVERDUE
        should_notify = brw.overdue_notified_at is None
        if should_notify:
            brw.overdue_notified_at = now
        brw.save(update_fields=["status", "overdue_notified_at", "updated_at"])
        updated_count += 1

        if should_notify:
            log_audit(
                actor=None,
                action="OVERDUE_FLAGGED",
                target=brw,
                previous_value={"status": BorrowingTransaction.Status.ACTIVE},
                new_value={"status": BorrowingTransaction.Status.OVERDUE},
                remarks="Automatically flagged overdue after expected return timestamp.",
            )
            create_notification(
                recipient=brw.borrower,
                notification_type=Notification.NotificationType.OVERDUE_NOTICE,
                title=f"Overdue Notice: {brw.transaction_reference}",
                message=(
                    f"{brw.equipment.name} ({brw.equipment.asset_code}) was due on "
                    f"{timezone.localtime(brw.expected_return_at):%b %d, %Y %I:%M %p}. "
                    f"Please return it immediately."
                ),
                reservation=brw.reservation,
                borrowing=brw,
                equipment=brw.equipment,
            )
            notify_custodians_for_equipment(
                equipment=brw.equipment,
                notification_type=Notification.NotificationType.OVERDUE_NOTICE,
                title=f"Overdue Equipment Alert: {brw.transaction_reference}",
                message=(
                    f"{brw.borrower.display_name} has an overdue return for "
                    f"{brw.equipment.name} ({brw.equipment.asset_code})."
                ),
                reservation=brw.reservation,
                borrowing=brw,
            )
    return updated_count


@transaction.atomic
def send_return_reminder(*, borrowing_id: int, actor) -> Notification:
    borrowing = BorrowingTransaction.objects.select_related("equipment", "borrower", "reservation").get(
        pk=borrowing_id
    )
    if not can_custodian_manage_equipment(actor, borrowing.equipment):
        raise PermissionDenied("You are not authorized to send reminders for this transaction.")
    if borrowing.status == BorrowingTransaction.Status.RETURNED:
        raise ValidationError("Equipment has already been returned.")

    notif = create_notification(
        recipient=borrowing.borrower,
        notification_type=Notification.NotificationType.RETURN_REMINDER,
        title=f"Return Reminder: {borrowing.transaction_reference}",
        message=(
            f"Reminder to return {borrowing.equipment.name} ({borrowing.equipment.asset_code}) "
            f"due on {timezone.localtime(borrowing.expected_return_at):%b %d, %Y %I:%M %p}."
        ),
        reservation=borrowing.reservation,
        borrowing=borrowing,
        equipment=borrowing.equipment,
    )
    log_audit(
        actor=actor,
        action="REMINDER_SENT",
        target=borrowing,
        remarks=f"Return reminder sent to {borrowing.borrower.display_name}",
    )
    return notif
