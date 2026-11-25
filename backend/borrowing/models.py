from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from inventory.models import Equipment


class BorrowingTransaction(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        OVERDUE = "OVERDUE", "Overdue"
        RETURNED = "RETURNED", "Returned"

    transaction_reference = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
        db_index=True,
    )
    reservation = models.OneToOneField(
        "reservations.Reservation",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="borrowing_transaction",
    )
    borrower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="borrowing_transactions",
    )
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.PROTECT,
        related_name="borrowing_transactions",
    )
    quantity = models.PositiveIntegerField(default=1)
    issued_at = models.DateTimeField(db_index=True)
    expected_return_at = models.DateTimeField(db_index=True)
    issuing_custodian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_borrowings",
    )
    condition_before_release = models.CharField(
        max_length=30,
        choices=Equipment.Condition.choices,
    )
    accessories_included = models.TextField(blank=True)
    release_remarks = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    # Return tracking (preserves issuance record)
    actual_return_at = models.DateTimeField(null=True, blank=True, db_index=True)
    return_processor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_returns",
    )
    condition_on_return = models.CharField(
        max_length=30,
        choices=Equipment.Condition.choices,
        blank=True,
    )
    missing_accessories = models.TextField(blank=True)
    damage_reported = models.BooleanField(default=False)
    damage_notes = models.TextField(blank=True)
    return_remarks = models.TextField(blank=True)
    return_photo = models.ImageField(
        upload_to="borrowing/returns/",
        null=True,
        blank=True,
    )
    overdue_notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issued_at"]
        indexes = [
            models.Index(fields=["status", "expected_return_at"]),
            models.Index(fields=["borrower", "status"]),
            models.Index(fields=["equipment", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(expected_return_at__gt=F("issued_at")),
                name="borrowing_expected_return_after_issue",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="borrowing_qty_gte_1",
            ),
        ]

    @classmethod
    def generate_reference_number(cls) -> str:
        year = timezone.localdate().year
        prefix = f"BRW-{year}-"
        last = (
            cls.objects.filter(transaction_reference__startswith=prefix)
            .order_by("-transaction_reference")
            .values_list("transaction_reference", flat=True)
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
        if self.issued_at and self.expected_return_at and self.expected_return_at <= self.issued_at:
            raise ValidationError(
                {"expected_return_at": "Expected return date/time must be after issued date/time."}
            )
        if self.quantity < 1:
            raise ValidationError({"quantity": "Borrowed quantity must be at least 1."})

    def save(self, *args, **kwargs):
        if not self.transaction_reference:
            self.transaction_reference = self.generate_reference_number()
        super().save(*args, **kwargs)

    @property
    def is_overdue(self) -> bool:
        if self.status == self.Status.RETURNED or self.actual_return_at is not None:
            if self.actual_return_at and self.expected_return_at:
                return self.actual_return_at > self.expected_return_at
            return False
        return timezone.now() > self.expected_return_at

    @property
    def overdue_days(self) -> int:
        if not self.expected_return_at:
            return 0
        ref = self.actual_return_at or timezone.now()
        if ref <= self.expected_return_at:
            return 0
        delta = ref - self.expected_return_at
        return max(1, delta.days if delta.days > 0 else 1)

    @property
    def computed_status(self) -> str:
        if self.status == self.Status.RETURNED or self.actual_return_at is not None:
            return self.Status.RETURNED
        if timezone.now() > self.expected_return_at:
            return self.Status.OVERDUE
        return self.Status.ACTIVE

    def __str__(self) -> str:
        return f"{self.transaction_reference} - {self.equipment.asset_code} ({self.get_status_display()})"
