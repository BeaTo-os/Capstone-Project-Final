import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, TestCase, override_settings

from catalog.models import DocumentType
from records.models import DocumentRequest, ReleaseRecord, RequestHistory
from records.workflow import RequestStatus, validate_transition


User = get_user_model()


class WorkflowRuleTests(SimpleTestCase):
    def test_happy_path_is_allowed(self):
        validate_transition(RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION)
        validate_transition(RequestStatus.UNDER_VERIFICATION, RequestStatus.FOR_PROCESSING)
        validate_transition(RequestStatus.FOR_PROCESSING, RequestStatus.READY_FOR_RELEASE)
        validate_transition(RequestStatus.READY_FOR_RELEASE, RequestStatus.RELEASED)

    def test_rejection_from_verification_is_allowed(self):
        validate_transition(RequestStatus.UNDER_VERIFICATION, RequestStatus.REJECTED)

    def test_return_for_correction_is_allowed(self):
        validate_transition(RequestStatus.UNDER_VERIFICATION, RequestStatus.SUBMITTED)

    def test_skipping_a_step_is_blocked(self):
        with self.assertRaises(ValidationError):
            validate_transition(RequestStatus.SUBMITTED, RequestStatus.RELEASED)

    def test_released_request_cannot_change(self):
        with self.assertRaises(ValidationError):
            validate_transition(RequestStatus.RELEASED, RequestStatus.SUBMITTED)


class DocumentRequestTests(TestCase):
    def setUp(self):
        media_dir = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media_dir))
        self.student = User.objects.create_user(
            username="student1",
            password="TestPass123",
            role=User.Role.STUDENT,
        )
        self.student.profile.student_number = "2026-0001"
        self.student.profile.save()
        self.staff = User.objects.create_user(
            username="staff1",
            password="TestPass123",
            role=User.Role.STAFF,
        )
        self.staff.profile.employee_id = "EMP-001"
        self.staff.profile.save()
        self.admin = User.objects.create_user(
            username="admin1",
            password="TestPass123",
            role=User.Role.ADMIN,
        )
        self.document_type = DocumentType.objects.create(
            code="coe",
            name="Certificate of Enrollment",
            description="Proof of enrollment.",
            guidelines="Upload a school ID.",
            processing_days=3,
        )

    def _submit(self):
        request = DocumentRequest.create_for_student(
            student=self.student,
            document_type=self.document_type,
            copies=2,
            purpose="Scholarship application",
        )
        request.assign_to(staff=self.staff, assigned_by=self.admin, notes="Triage")
        return request

    def test_request_number_format(self):
        request = self._submit()
        self.assertRegex(request.request_number, r"^REQ-\d{4}-\d{5}$")

    def test_student_cannot_change_status(self):
        request = self._submit()
        with self.assertRaises(PermissionDenied):
            request.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=self.student)

    def test_full_happy_path_creates_history_and_release(self):
        request = self._submit()
        request.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=self.staff, notes="Checking files")
        request.transition(new_status=RequestStatus.FOR_PROCESSING, user=self.staff, notes="Complete")
        request.transition(new_status=RequestStatus.READY_FOR_RELEASE, user=self.staff, notes="Printed")
        release = request.record_release(
            staff=self.staff,
            recipient_name="Jane Student",
            delivery_method=ReleaseRecord.DeliveryMethod.CAMPUS_PICKUP,
            notes="Claimed at window 2",
        )
        request.refresh_from_db()
        self.assertEqual(request.status, RequestStatus.RELEASED)
        self.assertEqual(release.recipient_name, "Jane Student")
        statuses = list(RequestHistory.objects.filter(request=request).values_list("to_status", flat=True))
        self.assertEqual(
            statuses,
            [
                RequestStatus.SUBMITTED,
                RequestStatus.SUBMITTED,  # assignment history keeps same status
                RequestStatus.UNDER_VERIFICATION,
                RequestStatus.FOR_PROCESSING,
                RequestStatus.READY_FOR_RELEASE,
                RequestStatus.RELEASED,
            ],
        )

    def test_rejection_requires_a_reason(self):
        request = self._submit()
        request.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=self.staff)
        with self.assertRaises(ValidationError):
            request.transition(new_status=RequestStatus.REJECTED, user=self.staff, notes="")

    def test_staff_cannot_assign_requests(self):
        request = DocumentRequest.create_for_student(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Clearance",
        )
        with self.assertRaises(PermissionDenied):
            request.assign_to(staff=self.staff, assigned_by=self.staff, notes="Should fail")

    def test_admin_cannot_verify_process_or_release(self):
        request = self._submit()
        with self.assertRaises(PermissionDenied):
            request.transition(
                new_status=RequestStatus.UNDER_VERIFICATION,
                user=self.admin,
                notes="Admin should not process",
            )

    def test_return_for_corrections_and_student_resubmit(self):
        from catalog.models import DocumentRequirement
        from django.core.files.uploadedfile import SimpleUploadedFile

        from records.models import RequestAttachment

        requirement = DocumentRequirement.objects.create(
            document_type=self.document_type,
            name="School ID",
            description="Clear photo",
            is_mandatory=True,
        )
        request = self._submit()
        RequestAttachment.objects.create(
            request=request,
            requirement=requirement,
            file=SimpleUploadedFile("id.pdf", b"%PDF-1.4 id", content_type="application/pdf"),
            original_name="id.pdf",
            file_size=12,
        )
        request.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=self.staff, notes="Checking")
        request.return_for_correction(user=self.staff, notes="Blurry School ID, please re-upload")
        request.refresh_from_db()
        self.assertEqual(request.status, RequestStatus.SUBMITTED)
        self.assertTrue(request.awaiting_student_correction)

        RequestAttachment.objects.filter(request=request).delete()
        RequestAttachment.objects.create(
            request=request,
            requirement=requirement,
            file=SimpleUploadedFile("id-clear.pdf", b"%PDF-1.4 clear", content_type="application/pdf"),
            original_name="id-clear.pdf",
            file_size=14,
        )
        request.resubmit_corrections(user=self.student)
        request.refresh_from_db()
        self.assertEqual(request.status, RequestStatus.UNDER_VERIFICATION)
        self.assertFalse(request.awaiting_student_correction)
