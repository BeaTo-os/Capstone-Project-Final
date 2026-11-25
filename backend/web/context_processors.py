from django.db.models import Q

from borrowing.models import BorrowingTransaction
from notifications.models import Notification
from reports.models import SystemSetting
from reservations.models import Reservation


def global_ui_context(request):
    context = {
        "system_settings": SystemSetting.get_solo(),
        "unread_notifications_count": 0,
        "navbar_notifications": [],
        "pending_approvals_badge": 0,
        "overdue_badge": 0,
    }
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return context

    unread_qs = Notification.objects.filter(recipient=user, is_read=False)
    context["unread_notifications_count"] = unread_qs.count()
    context["navbar_notifications"] = list(
        Notification.objects.filter(recipient=user).order_by("-created_at")[:6]
    )

    if user.is_staff_operator:
        from accounts.permissions import (
            get_authorized_borrowings_queryset,
            get_authorized_reservations_queryset,
        )

        context["pending_approvals_badge"] = get_authorized_reservations_queryset(user).filter(
            status=Reservation.Status.PENDING
        ).count()
        context["overdue_badge"] = get_authorized_borrowings_queryset(user).filter(
            status=BorrowingTransaction.Status.OVERDUE
        ).count()

    return context
