from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import DocumentType


User = get_user_model()


class AuthAPITests(APITestCase):
    def test_student_can_register_and_login(self):
        payload = {
            "username": "juan",
            "password": "StrongPass123",
            "password_confirm": "StrongPass123",
            "email": "juan@example.com",
            "first_name": "Juan",
            "last_name": "Dela Cruz",
            "student_number": "2026-1001",
            "course": "BSIT",
            "year_level": "1st_year",
            "contact_number": "09171234567",
        }
        register = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(register.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", register.data)
        self.assertEqual(register.data["user"]["role"], "student")

        login = self.client.post(
            "/api/auth/login/",
            {"username": "juan", "password": "StrongPass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {login.data['token']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["profile"]["student_number"], "2026-1001")

    def test_login_rejects_bad_password(self):
        User.objects.create_user(username="ana", password="StrongPass123", role=User.Role.STUDENT)
        response = self.client.post(
            "/api/auth/login/",
            {"username": "ana", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_student_cannot_list_staff_directory(self):
        student = User.objects.create_user(username="student3", password="StrongPass123", role=User.Role.STUDENT)
        self.client.force_authenticate(user=student)
        response = self.client.get("/api/staff/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_student_number_is_rejected(self):
        payload = {
            "username": "first",
            "password": "StrongPass123",
            "password_confirm": "StrongPass123",
            "first_name": "First",
            "last_name": "Student",
            "student_number": "2026-DUP",
            "course": "BSIT",
            "year_level": "1st_year",
        }
        first = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        payload["username"] = "second"
        second = self.client.post("/api/auth/register/", payload, format="json")
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)


class CatalogAPITests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="catalog-student", password="StrongPass123", role=User.Role.STUDENT)
        self.admin = User.objects.create_user(username="catalog-admin", password="StrongPass123", role=User.Role.ADMIN)
        DocumentType.objects.create(
            code="coe",
            name="Certificate of Enrollment",
            description="Proof of enrollment.",
            guidelines="Upload a school ID.",
            is_active=True,
        )
        DocumentType.objects.create(
            code="hidden",
            name="Inactive Type",
            description="Should be hidden from students.",
            guidelines="n/a",
            is_active=False,
        )

    def test_student_sees_only_active_document_types(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.get("/api/document-types/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [item["name"] for item in response.data["results"]]
        self.assertIn("Certificate of Enrollment", names)
        self.assertNotIn("Inactive Type", names)

    def test_student_cannot_create_document_type(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            "/api/document-types/",
            {
                "code": "new",
                "name": "New Doc",
                "description": "x",
                "guidelines": "y",
                "processing_days": 2,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
