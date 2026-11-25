from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"
        READY_FOR_ISSUANCE = "READY_FOR_ISSUANCE", "Ready for Issuance"
        ISSUED = "ISSUED", "Issued"
        COMPLETED = "COMPLETED", "Completed"

    ACTIVE_HOLD_STATUSES = {
        Status.PENDING,
        Status.APPROVED,
        Status.READY_FOR_ISSUANCE,
    }
    CANCELLABLE_STATUSES = {
        Status.PENDING,
        Status.APPROVED,
        Status.READY_FOR_ISSUANCE,
    }
    ISSUABLE_STATUSES = {
        Status.APPROVED,
        Status.READY_FOR_ISSUANCE,
    }

    reference_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
        db_index=True,
    )
    borrower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    equipment = models.ForeignKey(
        "inventory.Equipment",
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    quantity = models.PositiveIntegerField(default=1)
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    requested_start = models.DateTimeField(db_index=True)
    requested_end = models.DateTimeField(db_index=True)
    purpose = models.TextField()
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_reservations",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_remarks = models.TextField(blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cancelled_reservations",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(fields=["equipment", "status", "requested_start", "requested_end"]),
            models.Index(fields=["borrower", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(requested_end__gt=F("requested_start")),
                name="reservation_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="reservation_qty_gte_1",
            ),
        ]

    @classmethod
    def generate_reference_number(cls) -> str:
        year = timezone.localdate().year
        prefix = f"RES-{year}-"
        last = (
            cls.objects.filter(reference_number__startswith=prefix)
            .order_by("-reference_number")
            .values_list("reference_number", flat=True)
            .first()
        )
        next_num = 1
        if last:
            try:
                next_num = int(last.split("-")[-1]) + 1
            except (ValueError, IndexError):
                next_num = cls.objects.count() + 1
        return f"{prefix}{next_num:05d}"

    def clean(self):
        if self.requested_start and self.requested_end and self.requested_end <= self.requested_start:
            raise ValidationError({"requested_end": "End date/time must be after start date/time."})
        if self.quantity < 1:
            raise ValidationError({"quantity": "Requested quantity must be at least 1."})

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = self.generate_reference_number()
        super().save(*args, **kwargs)

    @property
    def is_cancellable(self) -> bool:
        return self.status in self.CANCELLABLE_STATUSES

    @property
    def is_issuable(self) -> bool:
        return self.status in self.ISSUABLE_STATUSES

    def __str__(self) -> str:
        return f"{self.reference_number} - {self.equipment.asset_code} ({self.get_status_display()})"
