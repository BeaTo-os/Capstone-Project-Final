from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from notifications.models import Notification


def create_notification(
    *,
    recipient: User,
    notification_type: str,
    title: str,
    message: str,
    reservation=None,
    borrowing=None,
    equipment=None,
) -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title[:200],
        message=message,
        related_reservation=reservation,
        related_borrowing=borrowing,
        related_equipment=equipment,
    )


def notify_custodians_for_equipment(
    *,
    equipment,
    notification_type: str,
    title: str,
    message: str,
    reservation=None,
    borrowing=None,
    exclude_user_id=None,
) -> list[Notification]:
    recipients = User.objects.filter(
        Q(role=User.Role.ADMINISTRATOR, is_active=True)
        | Q(is_superuser=True, is_active=True)
        | Q(pk=equipment.assigned_custodian_id, is_active=True)
        | Q(assigned_locations=equipment.location, role=User.Role.CUSTODIAN, is_active=True)
    ).distinct()

    created = []
    for recipient in recipients:
        if exclude_user_id and recipient.id == exclude_user_id:
            continue
        created.append(
            create_notification(
                recipient=recipient,
                notification_type=notification_type,
                title=title,
                message=message,
                reservation=reservation,
                borrowing=borrowing,
                equipment=equipment,
            )
        )
    return created


def mark_notification_read(notification: Notification) -> Notification:
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
    return notification


def mark_all_notifications_read(user: User) -> int:
    now = timezone.now()
    return Notification.objects.filter(recipient=user, is_read=False).update(
        is_read=True,
        read_at=now,
    )
