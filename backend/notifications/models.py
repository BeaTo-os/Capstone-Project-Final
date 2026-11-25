from django.conf import settings
from django.db import models


class Notification(models.Model):
    class NotificationType(models.TextChoices):
        RESERVATION_SUBMITTED = "RESERVATION_SUBMITTED", "Reservation Submitted"
        RESERVATION_APPROVED = "RESERVATION_APPROVED", "Reservation Approved"
        RESERVATION_REJECTED = "RESERVATION_REJECTED", "Reservation Rejected"
        RESERVATION_CANCELLED = "RESERVATION_CANCELLED", "Reservation Cancelled"
        READY_FOR_ISSUANCE = "READY_FOR_ISSUANCE", "Ready for Issuance"
        EQUIPMENT_ISSUED = "EQUIPMENT_ISSUED", "Equipment Issued"
        RETURN_REMINDER = "RETURN_REMINDER", "Return Reminder"
        OVERDUE_NOTICE = "OVERDUE_NOTICE", "Overdue Notice"
        EQUIPMENT_RETURNED = "EQUIPMENT_RETURNED", "Equipment Returned"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=40,
        choices=NotificationType.choices,
        db_index=True,
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_reservation = models.ForeignKey(
        "reservations.Reservation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    related_borrowing = models.ForeignKey(
        "borrowing.BorrowingTransaction",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    related_equipment = models.ForeignKey(
        "inventory.Equipment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.notification_type}] {self.recipient.username}: {self.title}"
