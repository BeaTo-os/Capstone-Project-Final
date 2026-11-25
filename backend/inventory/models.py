import io
import uuid

import qrcode
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from django.db.models import F, Q


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        self.name = self.name.strip()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Location(models.Model):
    class LocationType(models.TextChoices):
        LABORATORY = "LABORATORY", "Laboratory"
        OFFICE = "OFFICE", "Office"
        STORAGE = "STORAGE", "Storage Room"
        OTHER = "OTHER", "Other Facility"

    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=30, unique=True)
    building = models.CharField(max_length=120)
    room_number = models.CharField(max_length=40, blank=True)
    location_type = models.CharField(
        max_length=20,
        choices=LocationType.choices,
        default=LocationType.LABORATORY,
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["building", "name"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        self.name = self.name.strip()
        self.building = self.building.strip()
        self.room_number = self.room_number.strip()
        super().save(*args, **kwargs)

    @property
    def full_label(self) -> str:
        room = f", {self.room_number}" if self.room_number else ""
        return f"{self.name} ({self.building}{room})"

    def __str__(self) -> str:
        return self.full_label


def generate_qr_identifier() -> str:
    return f"UEMS-EQP-{uuid.uuid4().hex[:12].upper()}"


class Equipment(models.Model):
    class Condition(models.TextChoices):
        EXCELLENT = "EXCELLENT", "Excellent"
        GOOD = "GOOD", "Good"
        FAIR = "FAIR", "Fair"
        DAMAGED = "DAMAGED", "Damaged"
        UNDER_MAINTENANCE = "UNDER_MAINTENANCE", "Under Maintenance"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        BORROWED = "BORROWED", "Borrowed"
        UNDER_MAINTENANCE = "UNDER_MAINTENANCE", "Under Maintenance"
        INACTIVE = "INACTIVE", "Inactive"

    name = models.CharField(max_length=200)
    asset_code = models.CharField(max_length=60, unique=True, db_index=True)
    serial_number = models.CharField(max_length=120, unique=True, null=True, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="equipment_items",
    )
    brand = models.CharField(max_length=100, blank=True)
    model = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name="equipment_items",
    )
    laboratory_or_office = models.CharField(
        max_length=150,
        blank=True,
        help_text="Specific laboratory bench, room, or office unit.",
    )
    total_quantity = models.PositiveIntegerField(default=1)
    available_quantity = models.PositiveIntegerField(default=1)
    condition = models.CharField(
        max_length=30,
        choices=Condition.choices,
        default=Condition.GOOD,
        db_index=True,
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
    )
    acquisition_date = models.DateField(null=True, blank=True)
    acquisition_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to="equipment/photos/", null=True, blank=True)
    qr_identifier = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
        db_index=True,
    )
    qr_code_image = models.ImageField(upload_to="equipment/qr/", null=True, blank=True)
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="registered_equipment",
    )
    assigned_custodian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_equipment",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)
    deactivated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deactivated_equipment",
    )
    deactivation_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "name"]
        indexes = [
            models.Index(fields=["status", "is_active"]),
            models.Index(fields=["category", "location"]),
            models.Index(fields=["condition"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_quantity__gte=1),
                name="equipment_total_qty_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(available_quantity__gte=0),
                name="equipment_avail_qty_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(available_quantity__lte=F("total_quantity")),
                name="equipment_avail_lte_total",
            ),
            models.CheckConstraint(
                condition=Q(acquisition_cost__isnull=True) | Q(acquisition_cost__gte=0),
                name="equipment_cost_non_negative",
            ),
        ]

    def clean(self):
        if self.asset_code:
            self.asset_code = self.asset_code.strip().upper()
        if self.serial_number is not None:
            cleaned_sn = self.serial_number.strip()
            self.serial_number = cleaned_sn or None
        if self.total_quantity < 1:
            raise ValidationError({"total_quantity": "Quantity must be at least 1."})
        if self.available_quantity > self.total_quantity:
            raise ValidationError(
                {"available_quantity": "Available quantity cannot exceed total quantity."}
            )
        if not self.is_active and self.status != self.Status.INACTIVE:
            self.status = self.Status.INACTIVE

    def generate_qr_png(self, save_model: bool = False) -> None:
        if not self.qr_identifier:
            self.qr_identifier = generate_qr_identifier()
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(self.qr_identifier)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#111827", back_color="#FFFFFF")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        filename = f"{self.qr_identifier}.png"
        self.qr_code_image.save(filename, ContentFile(buffer.getvalue()), save=save_model)

    def save(self, *args, **kwargs):
        if self.asset_code:
            self.asset_code = self.asset_code.strip().upper()
        if self.serial_number is not None:
            self.serial_number = self.serial_number.strip() or None
        if not self.laboratory_or_office and self.location_id:
            self.laboratory_or_office = self.location.name
        if not self.qr_identifier:
            self.qr_identifier = generate_qr_identifier()
        if not self.is_active:
            self.status = self.Status.INACTIVE
            self.available_quantity = 0
        elif self.condition in {self.Condition.DAMAGED, self.Condition.UNDER_MAINTENANCE}:
            if self.status not in {self.Status.BORROWED, self.Status.INACTIVE}:
                self.status = self.Status.UNDER_MAINTENANCE
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating and not self.qr_code_image:
            self.generate_qr_png(save_model=True)

    @property
    def is_reservable(self) -> bool:
        return (
            self.is_active
            and self.status not in {self.Status.INACTIVE, self.Status.UNDER_MAINTENANCE}
            and self.condition not in {self.Condition.DAMAGED, self.Condition.UNDER_MAINTENANCE}
        )

    @property
    def has_transaction_history(self) -> bool:
        return self.reservations.exists() or self.borrowing_transactions.exists()

    def __str__(self) -> str:
        return f"[{self.asset_code}] {self.name}"
