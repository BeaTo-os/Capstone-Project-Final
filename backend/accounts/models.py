from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMINISTRATOR = "ADMINISTRATOR", "Administrator"
        CUSTODIAN = "CUSTODIAN", "Custodian"
        BORROWER = "BORROWER", "Borrower"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.BORROWER,
        db_index=True,
    )
    university_id = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
        help_text="Student, faculty, or employee ID number.",
    )
    department = models.CharField(max_length=120, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    assigned_locations = models.ManyToManyField(
        "inventory.Location",
        blank=True,
        related_name="custodians",
        help_text="Laboratories or offices this custodian is authorized to manage.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name", "username"]
        indexes = [
            models.Index(fields=["role", "is_active"]),
        ]

    def save(self, *args, **kwargs):
        if self.university_id is not None:
            cleaned = self.university_id.strip()
            self.university_id = cleaned or None
        if self.is_superuser and self.role == self.Role.BORROWER:
            self.role = self.Role.ADMINISTRATOR
        super().save(*args, **kwargs)

    @property
    def is_admin_role(self) -> bool:
        return self.is_superuser or self.role == self.Role.ADMINISTRATOR

    @property
    def is_custodian_role(self) -> bool:
        return self.role == self.Role.CUSTODIAN

    @property
    def is_borrower_role(self) -> bool:
        return self.role == self.Role.BORROWER and not self.is_superuser

    @property
    def is_staff_operator(self) -> bool:
        return self.is_admin_role or self.is_custodian_role

    @property
    def display_name(self) -> str:
        full = self.get_full_name().strip()
        return full or self.username

    @property
    def initials(self) -> str:
        parts = [p for p in self.display_name.split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.display_name[:2].upper()

    def __str__(self) -> str:
        return f"{self.display_name} ({self.get_role_display()})"
