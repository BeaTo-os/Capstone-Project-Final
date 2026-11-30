import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from catalog.models import DocumentRequirement, DocumentType
from records.models import DocumentRequest, RequestHistory
from records.workflow import RequestStatus


User = get_user_model()


class TokenAuthEndToEndTests(APITestCase):
    """Mimics the Flutter app: Token header, student request, staff processing."""

    def setUp(self):
        media_dir = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=media_dir))
        self.staff = User.objects.create_user(
            username="window2",
            password="StaffPass123",
            first_name="Records",
            last_name="Clerk",
            role=User.Role.STAFF,
        )
        self.staff.profile.employee_id = "EMP-E2E"
        self.staff.profile.save()
        self.admin = User.objects.create_user(
            username="e2e-admin",
            password="AdminPass123",
            role=User.Role.ADMIN,
        )
        self.document_type = DocumentType.objects.create(
            code="coe",
            name="Certificate of Enrollment",
            description="Proof of enrollment.",
            guidelines="Upload a school ID.",
            processing_days=3,
        )
        self.requirement = DocumentRequirement.objects.create(
            document_type=self.document_type,
            name="School ID",
            description="Front of ID",
            display_order=1,
        )

    def _token_login(self, username, password):
        response = self.client.post(
            "/api/auth/login/",
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        return response.data

    def test_full_student_staff_release_cycle(self):
        register = self.client.post(
            "/api/auth/register/",
            {
                "username": "bea",
                "password": "StrongPass123",
                "password_confirm": "StrongPass123",
                "email": "bea@example.com",
                "first_name": "Bea",
                "last_name": "Student",
                "student_number": "2026-E2E-01",
                "course": "BSIT",
                "year_level": "3rd_year",
                "contact_number": "09170000000",
            },
            format="json",
        )
        self.assertEqual(register.status_code, status.HTTP_201_CREATED)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {register.data['token']}")

        profile = self.client.patch(
            "/api/profile/me/",
            {"contact_number": "09171111111", "address": "Main Campus"},
            format="json",
        )
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["profile"]["contact_number"], "09171111111")

        catalog = self.client.get("/api/document-types/")
        self.assertEqual(catalog.status_code, status.HTTP_200_OK)
        codes = [item["code"] for item in catalog.data["results"]]
        self.assertIn("coe", codes)

        created = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Board exam application",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertRegex(created.data["request_number"], r"^REQ-\d{4}-\d{5}$")
        request_id = created.data["id"]

        upload = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("id.pdf", b"%PDF-1.4 school-id", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(upload.status_code, status.HTTP_201_CREATED)

        mine = self.client.get("/api/requests/")
        self.assertEqual(mine.data["count"], 1)

        self._token_login("e2e-admin", "AdminPass123")
        assign = self.client.post(
            f"/api/requests/{request_id}/assign/",
            {"staff_id": self.staff.id, "notes": "Window 2"},
            format="json",
        )
        self.assertEqual(assign.status_code, status.HTTP_200_OK)

        self._token_login("window2", "StaffPass123")
        verify = self.client.post(
            f"/api/requests/{request_id}/verify/",
            {"decision": "accept", "notes": "ID is clear"},
            format="json",
        )
        self.assertEqual(verify.data["status"], RequestStatus.FOR_PROCESSING)

        ready = self.client.post(
            f"/api/requests/{request_id}/status/",
            {
                "status": RequestStatus.READY_FOR_RELEASE,
                "notes": "Claim at Window 2, bring valid school ID",
            },
            format="json",
        )
        self.assertEqual(ready.data["status"], RequestStatus.READY_FOR_RELEASE)
        self.assertIn("window 2", ready.data["release_instructions"].lower())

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

        self._token_login("bea", "StrongPass123")
        blocked_upload = self.client.post(
            f"/api/requests/{request_id}/attachments/",
            {
                "requirement": self.requirement.id,
                "file": SimpleUploadedFile("late.pdf", b"%PDF-1.4 late", content_type="application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(blocked_upload.status_code, status.HTTP_400_BAD_REQUEST)

        detail = self.client.get(f"/api/requests/{request_id}/")
        self.assertEqual(detail.data["status"], RequestStatus.RELEASED)
        self.assertIn("released", detail.data["release_instructions"].lower())

        history = self.client.get(f"/api/requests/{request_id}/history/")
        statuses = [row["to_status"] for row in history.data]
        self.assertIn(RequestStatus.SUBMITTED, statuses)
        self.assertIn(RequestStatus.FOR_PROCESSING, statuses)
        self.assertIn(RequestStatus.RELEASED, statuses)
        self.assertTrue(RequestHistory.objects.filter(request_id=request_id, performed_by=self.staff).exists())

        notes = self.client.get("/api/notifications/")
        self.assertGreaterEqual(notes.data["count"], 1)
        first = notes.data["results"][0]
        marked = self.client.post(f"/api/notifications/{first['id']}/read/")
        self.assertEqual(marked.status_code, status.HTTP_200_OK)
        self.assertTrue(marked.data["is_read"])

        self.assertEqual(DocumentRequest.objects.get(pk=request_id).status, RequestStatus.RELEASED)

    def test_staff_reject_notifies_student(self):
        register = self.client.post(
            "/api/auth/register/",
            {
                "username": "rejected-student",
                "password": "StrongPass123",
                "password_confirm": "StrongPass123",
                "first_name": "Rejected",
                "last_name": "Case",
                "student_number": "2026-E2E-02",
                "course": "BSCS",
                "year_level": "2nd_year",
            },
            format="json",
        )
        self.assertEqual(register.status_code, status.HTTP_201_CREATED)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {register.data['token']}")
        created = self.client.post(
            "/api/requests/",
            {
                "document_type": self.document_type.id,
                "copies": 1,
                "purpose": "Employment",
            },
            format="json",
        )
        self._token_login("e2e-admin", "AdminPass123")
        assign = self.client.post(
            f"/api/requests/{created.data['id']}/assign/",
            {"staff_id": self.staff.id, "notes": "Triage"},
            format="json",
        )
        self.assertEqual(assign.status_code, status.HTTP_200_OK)

        self._token_login("window2", "StaffPass123")
        reject = self.client.post(
            f"/api/requests/{created.data['id']}/verify/",
            {"decision": "reject", "notes": "Blurry ID photo"},
            format="json",
        )
        self.assertEqual(reject.data["status"], RequestStatus.REJECTED)
        self.assertEqual(reject.data["rejection_reason"], "Blurry ID photo")

        self._token_login("rejected-student", "StrongPass123")
        detail = self.client.get(f"/api/requests/{created.data['id']}/")
        self.assertEqual(detail.data["status"], RequestStatus.REJECTED)
        notes = self.client.get("/api/notifications/")
        self.assertGreaterEqual(notes.data["count"], 1)

    def test_logout_invalidates_token(self):
        self._token_login("window2", "StaffPass123")
        token = Token.objects.get(user=self.staff)
        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(pk=token.pk).exists())
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_401_UNAUTHORIZED)


class SchemaTests(APITestCase):
    def test_openapi_schema_and_swagger_load(self):
        schema = self.client.get("/api/schema/")
        self.assertEqual(schema.status_code, status.HTTP_200_OK)
        docs = self.client.get("/api/docs/")
        self.assertEqual(docs.status_code, status.HTTP_200_OK)
