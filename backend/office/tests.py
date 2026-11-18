from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import DocumentType
from records.models import DocumentRequest


User = get_user_model()


class OfficeAccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="office-admin",
            password="AdminPass123",
            role=User.Role.ADMIN,
        )
        self.staff = User.objects.create_user(
            username="office-staff",
            password="StaffPass123",
            role=User.Role.STAFF,
        )
        self.staff.profile.employee_id = "EMP-OFFICE"
        self.staff.profile.save()
        self.student = User.objects.create_user(
            username="office-student",
            password="StudentPass123",
            role=User.Role.STUDENT,
        )
        self.document_type = DocumentType.objects.create(
            code="coe",
            name="Certificate of Enrollment",
            description="Proof of enrollment",
            guidelines="Bring ID",
        )
        self.request_obj = DocumentRequest.create_for_student(
            student=self.student,
            document_type=self.document_type,
            copies=1,
            purpose="Scholarship",
        )

    def test_student_cannot_use_web_office(self):
        response = self.client.post(
            reverse("office:login"),
            {"username": "office-student", "password": "StudentPass123"},
        )
        self.assertEqual(response.status_code, 200)
        dashboard = self.client.get(reverse("office:dashboard"))
        self.assertEqual(dashboard.status_code, 302)

    def test_staff_dashboard_shows_live_counts(self):
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PENDING QUEUE")
        self.assertContains(response, self.request_obj.request_number)
        self.assertContains(response, "1")

    def test_staff_can_open_request_detail(self):
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:request-detail", args=[self.request_obj.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Scholarship")

    def test_admin_can_create_document_type(self):
        self.client.login(username="office-admin", password="AdminPass123")
        response = self.client.post(
            reverse("office:document-type-create"),
            {
                "code": "tor",
                "name": "Transcript of Records",
                "description": "Official transcript",
                "guidelines": "Clearance required",
                "processing_days": 7,
                "is_active": True,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(DocumentType.objects.filter(code="tor").exists())

    def test_staff_cannot_create_document_type(self):
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:document-type-create"))
        self.assertEqual(response.status_code, 403)

    def test_staff_can_verify_process_and_release_from_office(self):
        self.client.login(username="office-staff", password="StaffPass123")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        accept = self.client.post(url, {"action": "accept", "notes": "Complete"})
        self.assertEqual(accept.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "for_processing")

        ready = self.client.post(url, {"action": "mark_ready", "notes": "Printed"})
        self.assertEqual(ready.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "ready_for_release")

        release = self.client.post(
            url,
            {
                "action": "release",
                "recipient_name": "Office Student",
                "delivery_method": "campus_pickup",
                "notes": "Claimed",
            },
        )
        self.assertEqual(release.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "released")
        self.assertTrue(hasattr(self.request_obj, "release_record"))

        reports = self.client.get(reverse("office:reports"))
        self.assertEqual(reports.status_code, 200)
        self.assertContains(reports, "Certificate of Enrollment")

    def test_admin_can_create_staff_account(self):
        self.client.login(username="office-admin", password="AdminPass123")
        response = self.client.post(
            reverse("office:staff-create"),
            {
                "username": "newstaff",
                "first_name": "New",
                "last_name": "Staff",
                "email": "newstaff@example.com",
                "password": "StaffPass123",
                "employee_id": "EMP-NEW",
            },
        )
        self.assertEqual(response.status_code, 302)
        created = User.objects.get(username="newstaff")
        self.assertEqual(created.role, User.Role.STAFF)
        self.assertEqual(created.profile.employee_id, "EMP-NEW")
