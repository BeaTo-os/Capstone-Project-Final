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
    awaiting_student_correction = models.BooleanField(
        default=False,
        help_text="True after Return for Corrections until the student resubmits.",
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
        if not user.is_records_staff():
            raise PermissionDenied(
                "Only assigned records personnel can verify, process, or release requests."
            )
        if not self.staff_can_handle(user):
            raise PermissionDenied("This request is assigned to another staff member.")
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
            self.awaiting_student_correction = False
            update_fields.extend(["verified_at", "awaiting_student_correction"])
        elif new_status == RequestStatus.FOR_PROCESSING:
            self.processed_at = now
            self.awaiting_student_correction = False
            update_fields.extend(["processed_at", "awaiting_student_correction"])
        elif new_status == RequestStatus.READY_FOR_RELEASE:
            self.ready_at = now
            update_fields.append("ready_at")
        elif new_status == RequestStatus.RELEASED:
            self.released_at = now
            update_fields.append("released_at")
        elif new_status == RequestStatus.REJECTED:
            self.rejected_at = now
            self.rejection_reason = notes.strip()
            self.awaiting_student_correction = False
            update_fields.extend(["rejected_at", "rejection_reason", "awaiting_student_correction"])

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

    def staff_can_handle(self, user) -> bool:
        """Only the assigned records personnel may verify/process/release this request."""
        if not user or not user.is_authenticated:
            return False
        if user.is_records_staff():
            return self.assigned_to_id == user.id
        return False

    def assign_to(self, *, staff, assigned_by, notes: str = ""):
        if not assigned_by.is_administrator():
            raise PermissionDenied("Only administrators can assign or route requests.")
        if not staff.is_records_staff():
            raise ValidationError("Requests can only be assigned to records personnel.")
        if self.status not in {RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION}:
            raise ValidationError("Staff assignment is a triage action for Submitted (or verification) requests.")
        if self.status in CLOSED_STATUSES:
            raise ValidationError("A closed request cannot be assigned.")

        notes = (notes or "").strip()
        with transaction.atomic():
            active = (
                StaffAssignment.objects.select_for_update()
                .filter(request=self, is_active=True)
                .select_related("staff")
                .first()
            )
            # Same active assignee: update notes only — do not duplicate history/notifications.
            if active and active.staff_id == staff.id:
                if notes and active.notes != notes:
                    active.notes = notes
                    active.save(update_fields=["notes"])
                if self.assigned_to_id != staff.id:
                    self.assigned_to = staff
                    self.save(update_fields=["assigned_to", "updated_at"])
                return self

            StaffAssignment.objects.filter(request=self, is_active=True).update(is_active=False)
            StaffAssignment.objects.create(
                request=self,
                staff=staff,
                assigned_by=assigned_by,
                notes=notes,
                is_active=True,
            )
            self.assigned_to = staff
            self.save(update_fields=["assigned_to", "updated_at"])
            history_note = f"Assigned to {staff.get_username()}."
            if notes:
                history_note = f"{history_note} {notes}"
            RequestHistory.objects.create(
                request=self,
                from_status=self.status,
                to_status=self.status,
                notes=history_note,
                performed_by=assigned_by,
            )
            from notifications.services import notify

            # One notification per assignment action (assignee).
            notify(
                user=staff,
                title="Request assigned",
                message=f"Request {self.request_number} was assigned to you.",
                request=self,
            )
        return self

    def add_remark(self, *, user, notes: str):
        if not self.staff_can_handle(user):
            raise PermissionDenied("Only the assigned records personnel (or an administrator) can add remarks.")
        notes = (notes or "").strip()
        if not notes:
            raise ValidationError({"notes": "Remarks are required."})
        with transaction.atomic():
            self.review_notes = notes
            self.save(update_fields=["review_notes", "updated_at"])
            RequestHistory.objects.create(
                request=self,
                from_status=self.status,
                to_status=self.status,
                notes=notes,
                performed_by=user,
            )
        return self

    def set_requirement_check(self, *, requirement, is_complete: bool, user, remarks: str = ""):
        if not self.staff_can_handle(user):
            raise PermissionDenied("Only the assigned records personnel (or an administrator) can update requirement checks.")
        if self.status not in {RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION}:
            raise ValidationError("Requirements can only be checked during verification.")
        if requirement.document_type_id != self.document_type_id:
            raise ValidationError("This requirement does not belong to the requested document type.")
        remarks = (remarks or "").strip()
        if is_complete:
            remarks = ""
        elif not remarks:
            raise ValidationError({"remarks": "Remarks are required when a requirement is incomplete."})
        with transaction.atomic():
            check, _created = RequestRequirementCheck.objects.update_or_create(
                request=self,
                requirement=requirement,
                defaults={
                    "is_complete": is_complete,
                    "remarks": remarks,
                    "checked_by": user,
                },
            )
            state = "complete" if is_complete else "incomplete"
            RequestHistory.objects.create(
                request=self,
                from_status=self.status,
                to_status=self.status,
                notes=f"Requirement '{requirement.name}' marked {state}. {remarks}".strip(),
                performed_by=user,
            )
        return check

    def return_for_correction(self, *, user, notes: str):
        """Send the same request back to the student for corrected uploads."""
        if not self.staff_can_handle(user):
            raise PermissionDenied("Only the assigned records personnel (or an administrator) can return this request.")
        notes = (notes or "").strip()
        if not notes:
            raise ValidationError({"notes": "Remarks are required when returning a request for correction."})
        if self.status not in {RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION}:
            raise ValidationError("Only verification-stage requests can be returned for correction.")
        with transaction.atomic():
            if self.status == RequestStatus.UNDER_VERIFICATION:
                self.transition(
                    new_status=RequestStatus.SUBMITTED,
                    user=user,
                    notes=notes,
                )
            else:
                RequestHistory.objects.create(
                    request=self,
                    from_status=self.status,
                    to_status=self.status,
                    notes=f"Returned for student corrections. {notes}",
                    performed_by=user,
                )
            self.review_notes = notes
            self.awaiting_student_correction = True
            self.save(update_fields=["review_notes", "awaiting_student_correction", "updated_at"])
            from notifications.services import notify

            notify(
                user=self.student,
                title="Corrections needed",
                message=(
                    f"{self.request_number}: Please correct and re-upload the required files, "
                    f"then tap Resubmit Request. {notes}"
                ),
                request=self,
            )
        return self

    def resubmit_corrections(self, *, user):
        """Student re-uploads files and returns the request to Under Verification."""
        if user != self.student:
            raise PermissionDenied("Only the requesting student can resubmit this request.")
        if self.status != RequestStatus.SUBMITTED or not self.awaiting_student_correction:
            raise ValidationError("This request is not waiting for student corrections.")
        missing = []
        for requirement in self.document_type.requirements.filter(is_mandatory=True):
            if not self.attachments.filter(requirement=requirement).exists():
                missing.append(requirement.name)
        if missing:
            raise ValidationError(
                {"attachments": f"Upload required file(s) before resubmitting: {', '.join(missing)}"}
            )

        old_status = self.status
        now = timezone.now()
        with transaction.atomic():
            self.status = RequestStatus.UNDER_VERIFICATION
            self.awaiting_student_correction = False
            self.verified_at = self.verified_at or now
            self.save(
                update_fields=[
                    "status",
                    "awaiting_student_correction",
                    "verified_at",
                    "updated_at",
                ]
            )
            RequestHistory.objects.create(
                request=self,
                from_status=old_status,
                to_status=RequestStatus.UNDER_VERIFICATION,
                notes="Student resubmitted corrected attachments.",
                performed_by=user,
            )
            from notifications.services import notify

            if self.assigned_to_id:
                notify(
                    user=self.assigned_to,
                    title="Corrections resubmitted",
                    message=(
                        f"{self.request_number}: The student re-uploaded files and resubmitted "
                        "the request for verification."
                    ),
                    request=self,
                )
            notify(
                user=self.student,
                title="Request resubmitted",
                message=f"{self.request_number}: Your corrected files were sent back for verification.",
                request=self,
            )
        return self

    def mandatory_requirements_complete(self) -> bool:
        mandatory_ids = set(
            self.document_type.requirements.filter(is_mandatory=True).values_list("id", flat=True)
        )
        if not mandatory_ids:
            return True
        complete_ids = set(
            self.requirement_checks.filter(is_complete=True, requirement_id__in=mandatory_ids).values_list(
                "requirement_id",
                flat=True,
            )
        )
        return mandatory_ids <= complete_ids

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


class RequestRequirementCheck(models.Model):
    """Staff completeness check for one requirement on one request."""

    request = models.ForeignKey(
        DocumentRequest,
        on_delete=models.CASCADE,
        related_name="requirement_checks",
    )
    requirement = models.ForeignKey(
        DocumentRequirement,
        on_delete=models.CASCADE,
        related_name="request_checks",
    )
    is_complete = models.BooleanField(default=False)
    remarks = models.TextField(blank=True)
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="requirement_checks",
        null=True,
        blank=True,
    )
    checked_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["requirement__display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "requirement"],
                name="unique_requirement_check_per_request",
            ),
        ]

    def __str__(self):
        state = "complete" if self.is_complete else "incomplete"
        return f"{self.request.request_number}: {self.requirement.name} ({state})"


class ReleaseRecord(models.Model):
    class DeliveryMethod(models.TextChoices):
        CAMPUS_PICKUP = "campus_pickup", "Student Pickup (In-Person)"
        AUTHORIZED_REPRESENTATIVE = "authorized_representative", "Authorized Representative"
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

    def delete(self, *args, **kwargs):
        raise PermissionDenied("Release records are permanent transaction history and cannot be deleted.")


# Re-export so tests and views can import a single exception name.
InvalidTransition = InvalidTransition
