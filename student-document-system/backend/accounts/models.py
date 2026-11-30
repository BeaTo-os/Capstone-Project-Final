from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.core.exceptions import ValidationError
from django.db import models


class UserManager(DjangoUserManager):
    """Makes sure an administrator account is created with the admin role."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """
    One login account for students, records personnel, and administrators.

    The role field is the main switch for permissions. Django's built-in
    is_staff / is_superuser flags are still used for the default Django admin.
    """

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Records Personnel"
        ADMIN = "admin", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text="Controls which screens and records this user may access.",
    )

    objects = UserManager()

    class Meta:
        ordering = ["username"]

    def get_full_name(self):
        middle = ""
        try:
            profile = self.profile
        except Exception:
            profile = None
        if profile is not None:
            middle = (getattr(profile, "middle_name", None) or "").strip()
        parts = [self.first_name.strip(), middle, self.last_name.strip()]
        return " ".join(part for part in parts if part)

    def is_student(self) -> bool:
        return self.role == self.Role.STUDENT

    def is_records_staff(self) -> bool:
        return self.role == self.Role.STAFF

    def is_administrator(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    def can_process_requests(self) -> bool:
        """Office access: administrators (assign/monitor) and records personnel (process)."""
        return self.role in {self.Role.STAFF, self.Role.ADMIN} or self.is_superuser


class Profile(models.Model):
    """Extra personal details attached to a login account."""

    class YearLevel(models.TextChoices):
        FIRST = "1st_year", "1st Year"
        SECOND = "2nd_year", "2nd Year"
        THIRD = "3rd_year", "3rd Year"
        FOURTH = "4th_year", "4th Year"
        FIFTH = "5th_year", "5th Year"
        GRADUATE = "graduate", "Graduate"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    student_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        help_text="Required for students. Leave empty for staff and administrators.",
    )
    middle_name = models.CharField(max_length=150, blank=True)
    employee_id = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        help_text="Required for records personnel.",
    )
    course = models.CharField(max_length=150, blank=True)
    year_level = models.CharField(max_length=20, choices=YearLevel.choices, blank=True)
    contact_number = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    photo = models.ImageField(upload_to="profiles/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return f"Profile of {self.user.get_username()}"

    def clean(self):
        super().clean()
        if not self.user_id:
            return
        if self.user.is_student() and not self.student_number:
            raise ValidationError({"student_number": "A student number is required for student accounts."})
        if self.user.is_records_staff() and not self.employee_id:
            raise ValidationError({"employee_id": "An employee ID is required for records personnel."})
