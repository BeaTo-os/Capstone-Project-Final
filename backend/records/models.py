from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone

from catalog.models import DocumentRequirement, DocumentType

from .validators import validate_uploaded_file
from .workflow import (
    CLOSED_STATUSES,
    UPLOAD_ALLOWED_STATUSES,
    InvalidTransition,
    RequestStatus,
    validate_transition,
)


def attachment_upload_to(instance, filename):
    folder = instance.request.request_number or "pending"
    return f"attachments/{folder}/{filename}"


class DocumentRequest(models.Model):
    """One student request for one academic document."""

    Status = RequestStatus

    request_number = models.CharField(max_length=20, unique=True, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="document_requests",
        limit_choices_to={"role": "student"},
    )
    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.PROTECT,
        related_name="requests",
    )
    copies = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    purpose = models.TextField()
    status = models.CharField(
        max_length=30,
        choices=RequestStatus.CHOICES,
        default=RequestStatus.SUBMITTED,
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_document_requests",
        null=True,
        blank=True,
        limit_choices_to={"role__in": ["staff", "admin"]},
    )
    review_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    submitted_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(copies__gte=1), name="copies_gte_1"),
        ]
        indexes = [
            models.Index(fields=["status", "submitted_at"]),
            models.Index(fields=["request_number"]),
        ]

    def __str__(self):
        return self.request_number

    def clean(self):
        super().clean()
        if self.student_id and not self.student.is_student():
            raise ValidationError({"student": "A document request must belong to a student account."})
        if self.document_type_id and not self.document_type.is_active and not self.pk:
            raise ValidationError({"document_type": "This document type is not available."})

    @classmethod
    def generate_request_number(cls) -> str:
        year = timezone.localtime().year
        prefix = f"REQ-{year}-"
        with transaction.atomic():
            last = (
                cls.objects.select_for_update()
                .filter(request_number__startswith=prefix)
                .order_by("-request_number")
                .first()
            )
            next_number = 1 if last is None else int(last.request_number.rsplit("-", 1)[-1]) + 1
            return f"{prefix}{next_number:05d}"

    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = self.generate_request_number()
        if not self.submitted_at:
            self.submitted_at = timezone.now()
        super().save(*args, **kwargs)

    @classmethod
    def create_for_student(cls, *, student, document_type, copies, purpose):
        if not student.is_student():
            raise ValidationError("Only students can submit document requests.")
        if not document_type.is_active:
            raise ValidationError("This document type is not available.")
        if copies < 1:
            raise ValidationError({"copies": "At least one copy is required."})
        if not purpose or not purpose.strip():
            raise ValidationError({"purpose": "Please state the purpose of this request."})

        with transaction.atomic():
            request = cls.objects.create(
                student=student,
                document_type=document_type,
                copies=copies,
                purpose=purpose.strip(),
                status=RequestStatus.SUBMITTED,
            )
            RequestHistory.objects.create(
                request=request,
                from_status="",
                to_status=RequestStatus.SUBMITTED,
                notes="Request submitted.",
                performed_by=student,
            )
            from notifications.services import notify

            notify(
                user=student,
                title="Request submitted",
                message=f"Your request {request.request_number} was submitted and is waiting for verification.",
                request=request,
            )
            return request

    def transition(self, *, new_status: str, user, notes: str = ""):
        if not user.can_process_requests():
            raise PermissionDenied("Only records personnel can change a request status.")
        validate_transition(self.status, new_status)
        if new_status == RequestStatus.REJECTED and not notes.strip():
            raise ValidationError({"notes": "A rejection reason is required."})

        old_status = self.status
        now = timezone.now()
        self.status = new_status
        update_fields = ["status", "updated_at"]

        if notes.strip():
            self.review_notes = notes.strip()
            update_fields.append("review_notes")

        if new_status == RequestStatus.UNDER_VERIFICATION:
            self.verified_at = self.verified_at or now
            update_fields.append("verified_at")
        elif new_status == RequestStatus.FOR_PROCESSING:
            self.processed_at = now
            update_fields.append("processed_at")
        elif new_status == RequestStatus.READY_FOR_RELEASE:
            self.ready_at = now
            update_fields.append("ready_at")
        elif new_status == RequestStatus.RELEASED:
            self.released_at = now
            update_fields.append("released_at")
        elif new_status == RequestStatus.REJECTED:
            self.rejected_at = now
            self.rejection_reason = notes.strip()
            update_fields.extend(["rejected_at", "rejection_reason"])

        with transaction.atomic():
            self.save(update_fields=update_fields)
            RequestHistory.objects.create(
                request=self,
                from_status=old_status,
                to_status=new_status,
                notes=notes.strip(),
                performed_by=user,
            )
            from notifications.services import notify_status_change

            notify_status_change(self, old_status=old_status)

        return self

    def assign_to(self, *, staff, assigned_by, notes: str = ""):
        if not assigned_by.can_process_requests():
            raise PermissionDenied("Only records personnel can assign requests.")
        if not staff.can_process_requests():
            raise ValidationError("Requests can only be assigned to records personnel.")
        if self.status in CLOSED_STATUSES:
            raise ValidationError("A closed request cannot be assigned.")

        with transaction.atomic():
            StaffAssignment.objects.filter(request=self, is_active=True).update(is_active=False)
            StaffAssignment.objects.create(
                request=self,
                staff=staff,
                assigned_by=assigned_by,
                notes=notes.strip(),
                is_active=True,
            )
            self.assigned_to = staff
            self.save(update_fields=["assigned_to", "updated_at"])
            RequestHistory.objects.create(
                request=self,
                from_status=self.status,
                to_status=self.status,
                notes=f"Assigned to {staff.get_username()}. {notes}".strip(),
                performed_by=assigned_by,
            )
            from notifications.services import notify

            notify(
                user=staff,
                title="Request assigned",
                message=f"Request {self.request_number} was assigned to you.",
                request=self,
            )
            notify(
                user=self.student,
                title="Request assigned",
                message=f"Request {self.request_number} was assigned to records personnel.",
                request=self,
            )
        return self

    def record_release(self, *, staff, recipient_name: str, delivery_method: str, notes: str = ""):
        if not recipient_name.strip():
            raise ValidationError({"recipient_name": "Recipient name is required."})
        with transaction.atomic():
            self.transition(
                new_status=RequestStatus.RELEASED,
                user=staff,
                notes=notes or "Document released.",
            )
            return ReleaseRecord.objects.create(
                request=self,
                released_by=staff,
                recipient_name=recipient_name.strip(),
                delivery_method=delivery_method,
                notes=notes.strip(),
            )


class RequestAttachment(models.Model):
    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    requirement = models.ForeignKey(
        DocumentRequirement,
        on_delete=models.SET_NULL,
        related_name="attachments",
        null=True,
        blank=True,
    )
    file = models.FileField(upload_to=attachment_upload_to)
    original_name = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(help_text="Size in bytes.")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_name

    def clean(self):
        super().clean()
        if self.request_id and self.request.status not in UPLOAD_ALLOWED_STATUSES:
            raise ValidationError("Files can only be uploaded while the request is still under verification.")
        if self.requirement_id and self.request_id:
            if self.requirement.document_type_id != self.request.document_type_id:
                raise ValidationError("This requirement does not belong to the requested document type.")
        if self.file:
            extensions = None
            max_mb = None
            if self.requirement_id:
                extensions = self.requirement.extension_list()
                max_mb = self.requirement.max_file_size_mb
            validate_uploaded_file(self.file, allowed_extensions=extensions, max_size_mb=max_mb)

    def save(self, *args, **kwargs):
        if self.file:
            self.original_name = self.original_name or self.file.name
            self.file_size = self.file.size
        self.full_clean()
        super().save(*args, **kwargs)


class RequestHistory(models.Model):
    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="history",
    )
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30, choices=RequestStatus.CHOICES)
    notes = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="request_actions",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "Request history"

    def __str__(self):
        return f"{self.request.request_number}: {self.from_status} -> {self.to_status}"


class StaffAssignment(models.Model):
    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="assignments",
    )
    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="staff_assignments",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assignments_made",
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assigned_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["request"],
                condition=models.Q(is_active=True),
                name="one_active_assignment_per_request",
            ),
        ]

    def __str__(self):
        return f"{self.request.request_number} -> {self.staff.get_username()}"


class ReleaseRecord(models.Model):
    class DeliveryMethod(models.TextChoices):
        CAMPUS_PICKUP = "campus_pickup", "Campus pickup"
        AUTHORIZED_REPRESENTATIVE = "authorized_representative", "Authorized representative"
        COURIER = "courier", "Courier"

    request = models.OneToOneField(
        DocumentRequest,
        on_delete=models.PROTECT,
        related_name="release_record",
    )
    released_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="releases_recorded",
        null=True,
        blank=True,
    )
    recipient_name = models.CharField(max_length=150)
    delivery_method = models.CharField(max_length=40, choices=DeliveryMethod.choices)
    notes = models.TextField(blank=True)
    released_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-released_at"]

    def __str__(self):
        return f"Release {self.request.request_number}"


# Re-export so tests and views can import a single exception name.
InvalidTransition = InvalidTransition
