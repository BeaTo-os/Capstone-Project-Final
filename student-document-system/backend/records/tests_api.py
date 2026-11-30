import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import DocumentRequirement, DocumentType
from records.models import DocumentRequest
from records.workflow import RequestStatus


User = get_user_model()


class RequestAPITests(APITestCase):
    def setUp(self):
        media_dir = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media_dir))
        self.student = User.objects.create_user(
            username="api-student",
            password="StrongPass123",
            first_name="Bea",
            last_name="Student",
            role=User.Role.STUDENT,
        )
        self.student.profile.student_number = "2026-2001"
        self.student.profile.save()
        self.other_student = User.objects.create_user(
            username="other-student",
            password="StrongPass123",
            role=User.Role.STUDENT,
        )
        self.staff = User.objects.create_user(
            username="api-staff",
            password="StrongPass123",
            role=User.Role.STAFF,
        )
        self.staff.profile.employee_id = "EMP-200"
        self.staff.profile.save()
        self.admin = User.objects.create_user(
            username="api-admin",
            password="StrongPass123",
            role=User.Role.ADMIN,
        )
        self.document_type = DocumentType.objects.create(
            code="cog",
            name="Certificate of Grades",
            description="Grade summary.",
            guidelines="State the term in the purpose.",
        )
        self.requirement = DocumentRequirement.objects.create(
            document_type=self.document_type,
            name="Valid school ID",
            description="Front of ID",
            display_order=1,
        )

    def _auth(self, user):
        self.client.force_authenticate(user=user)

    def _create_request(self, user=None):
        self._auth(user or self.student)
        response = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 2,
                "purpose": "Scholarship application",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response

    def test_student_creates_request_with_unique_number(self):
        response = self._create_request()
        self.assertRegex(response.data["request_number"], r"^REQ-\d{4}-\d{5}$")
        self.assertEqual(response.data["status"], RequestStatus.SUBMITTED)
        self.assertEqual(DocumentRequest.objects.count(), 1)

    def test_student_cannot_see_another_student_request(self):
        created = self._create_request()
        self._auth(self.other_student)
        response = self.client.get(f"/api/requests/{created.data['id']}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_student_cannot_change_status(self):
        created = self._create_request()
        response = self.client.post(
            f"/api/requests/{created.data['id']}/status/",
            {"status": RequestStatus.UNDER_VERIFICATION},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_file_upload_and_staff_workflow(self):
        created = self._create_request()
        request_id = created.data["id"]
        upload = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("school-id.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(upload.status_code, status.HTTP_201_CREATED)
        self.assertEqual(upload.data["original_name"], "school-id.pdf")

        self._auth(self.admin)
        assign = self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"staff_id": self.staff.id, "notes": "Window 2"},
            format="json",
        )
        self.assertEqual(assign.status_code, status.HTTP_200_OK)

        self._auth(self.staff)
        verify = self.client.post(
            f"/api/requests/{request_id}/verify/",
            {"decision": "accept", "notes": "Complete"},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK)
        self.assertEqual(verify.data["status"], RequestStatus.FOR_PROCESSING)

        skip = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": RequestStatus.RELEASED},
            format="json",
        )
        self.assertEqual(skip.status_code, status.HTTP_400_BAD_REQUEST)

        process = self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": RequestStatus.READY_FOR_RELEASE, "notes": "Printed"},
            format="json",
        )
        self.assertEqual(process.status_code, status.HTTP_200_OK)

        release = self.client.post(
            f"/api/requests/{request_id}/release/",
            {
                "recipient_name": "Bea Student",
                "delivery_method": "campus_pickup",
                "notes": "Claimed with ID",
            },
            format="json",
        )
        self.assertEqual(release.status_code, status.HTTP_201_CREATED)

        history = self.client.get(f"/api/requests/{request_id}/history/")
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(history.data), 5)

        self._auth(self.student)
        notifications = self.client.get("/api/notifications/")
        self.assertEqual(notifications.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(notifications.data["count"], 1)

        reports = self.client.get("/api/reports/summary/")
        self.assertEqual(reports.status_code, status.HTTP_403_FORBIDDEN)

        self._auth(self.staff)
        reports = self.client.get("/api/reports/summary/")
        self.assertEqual(reports.status_code, status.HTTP_200_OK)
        self.assertEqual(reports.data["by_status"].get(RequestStatus.RELEASED), 1)

    def test_rejection_requires_notes(self):
        created = self._create_request()
        self._auth(self.admin)
        self.client.post(
            f"/api/requests/{created.data['id']}/assign/",
            {"staff_id": self.staff.id, "notes": "Triage"},
            format="json",
        )
        self._auth(self.staff)
        response = self.client.post(
            f"/api/requests/{created.data['id']}/verify/",
            {"decision": "reject", "notes": ""},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_staff_cannot_assign_via_api(self):
        created = self._create_request()
        self._auth(self.staff)
        response = self.client.post(
            f"/api/requests/{created.data['id']}/assign/",
            {"staff_id": self.staff.id, "notes": "Should fail"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_view_but_cannot_verify_via_api(self):
        created = self._create_request()
        self._auth(self.admin)
        detail = self.client.get(f"/api/requests/{created.data['id']}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["status"], RequestStatus.SUBMITTED)
        verify = self.client.post(
            f"/api/requests/{created.data['id']}/verify/",
            {"decision": "accept", "notes": "Complete"},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_cannot_upload_student_attachment(self):
        created = self._create_request()
        self._auth(self.admin)
        self.client.post(
            f"/api/requests/{created.data['id']}/assign/",
            {"staff_id": self.staff.id, "notes": "Route"},
            format="json",
        )
        self._auth(self.staff)
        upload = self.client.post(
            f"/api/requests/{created.data['id']}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("staff.pdf", b"%PDF-1.4 bad", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(upload.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_directory_excludes_administrators_and_assign_rejects_admin(self):
        created = self._create_request()
        self._auth(self.admin)
        directory = self.client.get("/api/staff/")
        self.assertEqual(directory.status_code, status.HTTP_200_OK)
        usernames = [item["username"] for item in directory.data["results"]]
        self.assertIn(self.staff.username, usernames)
        self.assertNotIn(self.admin.username, usernames)

        assign_admin = self.client.post(
            f"/api/requests/{created.data['id']}/assign/",
            {"staff_id": self.admin.id, "notes": "Invalid"},
            format="json",
        )
        self.assertEqual(assign_admin.status_code, status.HTTP_400_BAD_REQUEST)

    def test_return_for_correction_and_resubmit_via_api(self):
        created = self._create_request()
        request_id = created.data["id"]
        self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("blurry.pdf", b"%PDF-1.4 v1", content_type="application/pdf"),
            },
            format="multipart",
        )
        self._auth(self.admin)
        self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"staff_id": self.staff.id, "notes": "Check ID"},
            format="json",
        )
        self._auth(self.staff)
        self.client.post(
            f"/api/requests/{request_id}/status/",
            {"status": RequestStatus.UNDER_VERIFICATION, "notes": "Checking"},
            format="json",
        )
        returned = self.client.post(
            f"/api/requests/{request_id}/return-for-correction/",
            {"notes": "Blurry ID, please re-upload."},
            format="json",
        )
        self.assertEqual(returned.status_code, status.HTTP_200_OK)
        self.assertEqual(returned.data["status"], RequestStatus.SUBMITTED)
        self.assertTrue(returned.data["awaiting_student_correction"])

        self._auth(self.student)
        self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("clear.pdf", b"%PDF-1.4 v2", content_type="application/pdf"),
            },
            format="multipart",
        )
        resubmitted = self.client.post(f"/api/requests/{request_id}/resubmit/")
        self.assertEqual(resubmitted.status_code, status.HTTP_200_OK)
        self.assertEqual(resubmitted.data["status"], RequestStatus.UNDER_VERIFICATION)
        self.assertFalse(resubmitted.data["awaiting_student_correction"])
        self.assertEqual(resubmitted.data["attachments"][0]["original_name"], "clear.pdf")

        self._auth(self.staff)
        accepted = self.client.post(
            f"/api/requests/{request_id}/verify/",
            {"decision": "accept", "notes": ""},
            format="json",
        )
        self.assertEqual(accepted.status_code, status.HTTP_200_OK)
        self.assertEqual(accepted.data["status"], RequestStatus.FOR_PROCESSING)
        self.assertEqual(accepted.data["review_notes"], "Requirements complete.")
