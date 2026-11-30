from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from catalog.models import DocumentRequirement, DocumentType
from records.models import DocumentRequest, ReleaseRecord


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

    def _assign_to_staff(self):
        self.request_obj.assign_to(staff=self.staff, assigned_by=self.admin, notes="Triage route")

    def test_student_cannot_use_web_office(self):
        response = self.client.post(
            reverse("office:login"),
            {"username": "office-student", "password": "StudentPass123"},
        )
        self.assertEqual(response.status_code, 200)
        dashboard = self.client.get(reverse("office:dashboard"))
        self.assertEqual(dashboard.status_code, 302)

    def test_staff_dashboard_shows_live_counts(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pending Requests")
        self.assertContains(response, self.request_obj.request_number)
        self.assertContains(response, "1")

    def test_staff_can_open_request_detail(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:request-detail", args=[self.request_obj.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Scholarship")

    def test_staff_cannot_see_unassigned_request(self):
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:request-detail", args=[self.request_obj.pk]))
        self.assertEqual(response.status_code, 403)

    def test_document_management_tabs_and_stage_actions(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        page = self.client.get(reverse("office:document-management"), {"stage": "verification"})
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Document Management")
        self.assertContains(page, "For Verification")
        self.assertNotContains(page, ">Assign<")
        self.assertContains(page, "Released Record")
        self.assertContains(
            page,
            f'{reverse("office:request-detail", args=[self.request_obj.pk])}?stage=verification',
        )
        detail = self.client.get(
            reverse("office:request-detail", args=[self.request_obj.pk]),
            {"stage": "verification"},
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.context["active_page"], "document_management")
        self.assertEqual(detail.context["current_stage"], "verification")
        self.assertContains(detail, "Verify and move to processing")
        self.assertContains(detail, "Start verification first before reviewing requirements or updating status.")
        self.assertContains(detail, "Start verification")
        self.assertNotContains(detail, "Mark Ready for Release")
        self.assertNotContains(detail, "Assign processing personnel")
        monitoring = self.client.get(
            reverse("office:request-detail", args=[self.request_obj.pk]),
            {"stage": "all"},
        )
        self.assertContains(monitoring, "Monitoring only")
        self.assertNotContains(monitoring, "Verify and move to processing")
        legacy = self.client.get(reverse("office:verification"))
        self.assertEqual(legacy.status_code, 302)

    def test_admin_triage_assign_before_staff_work(self):
        self.client.login(username="office-admin", password="AdminPass123")
        listing = self.client.get(reverse("office:document-management"), {"stage": "all"})
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(set(listing.context["stages"].keys()), {"all", "triage", "released"})
        self.assertContains(listing, "Assign")
        self.assertContains(listing, "Released Record")
        self.assertNotContains(listing, "Triage / Assign")
        self.assertContains(listing, "Assign")
        self.assertFalse(listing.context["show_search_filters"])
        self.assertFalse(listing.context["show_sort_filter"])
        self.assertNotContains(listing, 'placeholder="Request number"')
        self.assertNotContains(listing, "Student name or number")
        self.assertNotContains(listing, "Newest first")
        self.assertContains(
            listing,
            f'{reverse("office:request-detail", args=[self.request_obj.pk])}?stage=triage',
        )
        triage = self.client.get(reverse("office:document-management"), {"stage": "triage"})
        self.assertEqual(triage.status_code, 200)
        self.assertContains(triage, "Assign")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        assigned = self.client.post(
            url,
            {"action": "assign", "staff": self.staff.pk, "notes": "Route to clerk", "stage": "triage"},
        )
        self.assertEqual(assigned.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.assigned_to_id, self.staff.id)

    def test_admin_can_monitor_but_cannot_verify_process_or_release(self):
        self._assign_to_staff()
        self.client.login(username="office-admin", password="AdminPass123")
        # Staff-only stages fall back to All Requests for admin tabs.
        listing = self.client.get(reverse("office:document-management"), {"stage": "verification"})
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.context["current_stage"], "all")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        detail = self.client.get(url, {"stage": "all"})
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Monitoring only")
        self.assertContains(detail, self.request_obj.request_number)
        self.assertNotContains(detail, "Verify and move to processing")
        blocked = self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "verification"})
        self.assertEqual(blocked.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "submitted")

    def test_admin_can_create_document_type(self):
        self.client.login(username="office-admin", password="AdminPass123")
        response = self.client.post(
            reverse("office:document-type-create"),
            {
                "code": "tor",
                "name": "Transcript of Records",
                "description": "Official transcript",
                "guidelines": "Clearance required",
                "is_active": True,
            },
        )
        self.assertEqual(response.status_code, 302)
        created = DocumentType.objects.get(code="tor")
        add = self.client.post(
            reverse("office:requirement-add", args=[created.pk]),
            {
                "name": "Clearance form",
                "description": "Upload signed clearance",
                "is_mandatory": "on",
            },
        )
        self.assertEqual(add.status_code, 302)
        self.assertTrue(created.requirements.filter(name="Clearance form", is_mandatory=True).exists())

    def test_staff_cannot_create_document_type(self):
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:document-type-create"))
        self.assertEqual(response.status_code, 403)

    def test_staff_can_verify_process_and_release_from_office(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        blocked = self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "all"})
        self.assertEqual(blocked.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "submitted")

        skipped = self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "verification"})
        self.assertEqual(skipped.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "submitted")

        started = self.client.post(url, {"action": "start_verification", "stage": "verification"})
        self.assertEqual(started.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "under_verification")

        accept = self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "verification"})
        self.assertEqual(accept.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "for_processing")

        ready = self.client.post(url, {"action": "mark_ready", "notes": "Printed", "stage": "processing"})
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
                "stage": "ready",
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

    def test_admin_can_create_and_edit_student(self):
        self.client.login(username="office-admin", password="AdminPass123")
        create = self.client.post(
            reverse("office:student-create"),
            {
                "username": "newstudent",
                "first_name": "Nina",
                "middle_name": "Cruz",
                "last_name": "Reyes",
                "email": "nina@example.com",
                "password": "StudentPass123",
                "course": "BSIT",
                "year_level": "1st_year",
                "is_active": "on",
            },
        )
        self.assertEqual(create.status_code, 302)
        student = User.objects.get(username="newstudent")
        self.assertEqual(student.role, User.Role.STUDENT)
        self.assertTrue(student.profile.student_number)
        self.assertEqual(student.profile.middle_name, "Cruz")
        self.assertTrue(student.is_active)

        listing = self.client.get(reverse("office:students"), {"q": "Nina", "course": "BSIT"})
        self.assertContains(listing, "Nina")
        self.assertContains(listing, "Deactivate")
        self.assertContains(listing, "data-view-open")
        self.assertContains(listing, "data-swal-confirm=\"Deactivate\"")
        self.assertNotContains(listing, "Student no.")

        update = self.client.post(
            reverse("office:student-edit", args=[student.pk]),
            {
                "username": "newstudent",
                "first_name": "Nina",
                "middle_name": "Cruz",
                "last_name": "Reyes",
                "email": "nina.updated@example.com",
                "course": "BSCS",
                "year_level": "2nd_year",
                "is_active": "on",
            },
        )
        self.assertEqual(update.status_code, 302)
        student.refresh_from_db()
        self.assertEqual(student.email, "nina.updated@example.com")
        self.assertEqual(student.profile.course, "BSCS")

        deactivate = self.client.post(reverse("office:student-status", args=[student.pk]))
        self.assertEqual(deactivate.status_code, 302)
        student.refresh_from_db()
        self.assertFalse(student.is_active)
        self.assertTrue(User.objects.filter(pk=student.pk).exists())

    def test_staff_cannot_manage_staff_accounts(self):
        self.client.login(username="office-staff", password="StaffPass123")
        self.assertEqual(self.client.get(reverse("office:staff")).status_code, 403)
        self.assertEqual(self.client.get(reverse("office:staff-create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("office:document-types")).status_code, 403)
        self.assertEqual(self.client.get(reverse("office:requirements")).status_code, 403)
        self.assertEqual(self.client.get(reverse("office:student-create")).status_code, 403)
        students = self.client.get(reverse("office:students"))
        self.assertEqual(students.status_code, 200)
        self.assertNotContains(students, "Add Student")
        self.assertContains(students, "View")
        self.assertNotContains(students, ">Edit<")

    def test_admin_can_update_and_deactivate_staff(self):
        self.client.login(username="office-admin", password="AdminPass123")
        update = self.client.post(
            reverse("office:staff-edit", args=[self.staff.pk]),
            {
                "username": "office-staff",
                "first_name": "Office",
                "last_name": "Clerk",
                "email": "clerk@example.com",
                "employee_id": "EMP-OFFICE",
                "role": User.Role.STAFF,
                "is_active": "on",
            },
        )
        self.assertEqual(update.status_code, 302)
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.last_name, "Clerk")
        listing = self.client.get(reverse("office:staff"), {"role": "staff"})
        self.assertContains(listing, "Clerk")
        deactivate = self.client.post(reverse("office:staff-status", args=[self.staff.pk]))
        self.assertEqual(deactivate.status_code, 302)
        self.staff.refresh_from_db()
        self.assertFalse(self.staff.is_active)

    def test_administrator_account_cannot_be_deactivated(self):
        self.client.login(username="office-admin", password="AdminPass123")
        detail = self.client.get(reverse("office:staff-detail", args=[self.admin.pk]))
        self.assertRedirects(detail, reverse("office:staff"))
        listing = self.client.get(reverse("office:staff"), {"role": "admin"})
        self.assertContains(listing, "Administrator")
        self.assertContains(listing, "data-view-open")
        self.assertNotContains(listing, ">Deactivate<")
        blocked = self.client.post(reverse("office:staff-status", args=[self.admin.pk]))
        self.assertEqual(blocked.status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        listing = self.client.get(reverse("office:staff"), {"role": "admin"})
        self.assertNotContains(listing, f'action="{reverse("office:staff-status", args=[self.admin.pk])}"')

    def test_admin_can_delete_document_types(self):
        self.client.login(username="office-admin", password="AdminPass123")
        listing = self.client.get(reverse("office:document-types"))
        self.assertContains(listing, "Certificate of Enrollment")
        self.assertContains(listing, "Delete")
        self.assertNotContains(listing, ">Archive<")
        self.assertNotContains(listing, "Search types or requirements")
        # Has linked requests → deactivate instead of hard-delete.
        deleted = self.client.post(reverse("office:document-type-delete", args=[self.document_type.pk]))
        self.assertEqual(deleted.status_code, 302)
        self.document_type.refresh_from_db()
        self.assertFalse(self.document_type.is_active)

    def test_admin_catalog_requirement_modals_and_legacy_urls_redirect(self):
        self.client.login(username="office-admin", password="AdminPass123")
        listing = self.client.get(reverse("office:document-types"))
        self.assertContains(listing, "Document Catalog")
        self.assertNotContains(listing, ">Requirements</span>")

        add = self.client.post(
            reverse("office:requirement-add", args=[self.document_type.pk]),
            {
                "name": "School ID",
                "description": "Front of ID",
                "is_mandatory": "on",
            },
        )
        self.assertEqual(add.status_code, 302)
        requirement = DocumentRequirement.objects.get(name="School ID", document_type=self.document_type)

        detail = self.client.get(reverse("office:document-type-detail", args=[self.document_type.pk]))
        self.assertRedirects(detail, reverse("office:document-types"))
        catalog = self.client.get(reverse("office:document-types"))
        self.assertContains(catalog, "School ID")
        self.assertContains(catalog, "data-view-open")
        self.assertContains(catalog, "data-swal-confirm=\"Delete\"")

        edit_page = self.client.get(reverse("office:document-type-edit", args=[self.document_type.pk]))
        self.assertContains(edit_page, "data-req-open-edit")
        self.assertContains(edit_page, "Add requirement")

        update = self.client.post(
            reverse("office:requirement-edit", args=[requirement.pk]),
            {
                "name": "Valid school ID",
                "description": "Clear front photo",
                "is_mandatory": "on",
            },
        )
        self.assertEqual(update.status_code, 302)
        requirement.refresh_from_db()
        self.assertEqual(requirement.name, "Valid school ID")

        listing = self.client.get(reverse("office:document-types"))
        self.assertContains(listing, "Valid school ID (Required)")

        legacy_list = self.client.get(reverse("office:requirements"))
        self.assertEqual(legacy_list.status_code, 302)
        self.assertEqual(legacy_list.url, reverse("office:document-types"))

        legacy_detail = self.client.get(reverse("office:requirement-detail", args=[requirement.pk]))
        self.assertEqual(legacy_detail.status_code, 302)
        self.assertEqual(
            legacy_detail.url,
            reverse("office:document-type-detail", args=[self.document_type.pk]),
        )

        delete = self.client.post(reverse("office:requirement-delete", args=[requirement.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(DocumentRequirement.objects.filter(pk=requirement.pk).exists())

    def test_request_filters_and_no_request_delete(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        listing = self.client.get(
            reverse("office:document-management"),
            {
                "stage": "all",
                "q": self.request_obj.request_number,
                "document_type": self.document_type.pk,
                "student": "office-student",
                "status": "submitted",
            },
        )
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, self.request_obj.request_number)
        self.assertContains(listing, "View")
        self.assertNotContains(listing, ">Delete<")

    def test_verification_requires_complete_mandatory_items(self):
        self._assign_to_staff()
        requirement = DocumentRequirement.objects.create(
            document_type=self.document_type,
            name="Valid ID",
            description="ID photo",
            is_mandatory=True,
        )
        self.client.login(username="office-staff", password="StaffPass123")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        blocked = self.client.post(url, {"action": "accept", "notes": "Looks fine", "stage": "verification"})
        self.assertEqual(blocked.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "submitted")
        started = self.client.post(url, {"action": "start_verification", "stage": "verification"})
        self.assertEqual(started.status_code, 302)
        still_blocked = self.client.post(url, {"action": "accept", "notes": "Looks fine", "stage": "verification"})
        self.assertEqual(still_blocked.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "under_verification")
        self.client.post(
            url,
            {
                "action": "check_requirement",
                "requirement_id": requirement.pk,
                "is_complete": "1",
                "remarks": "ID is readable",
                "stage": "verification",
            },
        )
        accepted = self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "verification"})
        self.assertEqual(accepted.status_code, 302)
        self.request_obj.refresh_from_db()
        self.assertEqual(self.request_obj.status, "for_processing")

    def test_release_records_cannot_be_deleted(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        url = reverse("office:request-detail", args=[self.request_obj.pk])
        self.client.post(url, {"action": "start_verification", "stage": "verification"})
        self.client.post(url, {"action": "accept", "notes": "Complete", "stage": "verification"})
        self.client.post(url, {"action": "mark_ready", "notes": "Printed", "stage": "processing"})
        self.client.post(
            url,
            {
                "action": "release",
                "recipient_name": "Office Student",
                "delivery_method": "campus_pickup",
                "notes": "Claimed",
                "stage": "ready",
            },
        )
        release = ReleaseRecord.objects.get(request=self.request_obj)
        listing = self.client.get(reverse("office:releases"), {"q": self.request_obj.request_number})
        self.assertContains(listing, "Office Student")
        detail = self.client.get(reverse("office:release-detail", args=[release.pk]))
        self.assertContains(detail, "cannot be deleted")
        with self.assertRaises(PermissionDenied):
            release.delete()
        self.assertTrue(ReleaseRecord.objects.filter(pk=release.pk).exists())

    def test_dashboard_counts_use_database_records(self):
        self._assign_to_staff()
        self.client.login(username="office-staff", password="StaffPass123")
        response = self.client.get(reverse("office:dashboard"))
        self.assertContains(response, "Total Document Requests")
        self.assertContains(response, "Released This Month")
        self.assertContains(response, "For Processing")
        self.assertContains(response, self.request_obj.request_number)
        self.assertContains(response, "Recent Activities")

    def test_sidebar_links_releases_and_reports_and_assign_excludes_admin(self):
        self._assign_to_staff()
        self.client.login(username="office-admin", password="AdminPass123")
        dashboard = self.client.get(reverse("office:dashboard"))
        self.assertNotContains(dashboard, reverse("office:releases"))
        self.assertNotContains(dashboard, "Release Records")
        self.assertContains(dashboard, reverse("office:reports"))
        detail = self.client.get(reverse("office:request-detail", args=[self.request_obj.pk]), {"stage": "triage"})
        assign_choices = list(detail.context["assign_form"].fields["staff"].queryset)
        self.assertIn(self.staff, assign_choices)
        self.assertNotIn(self.admin, assign_choices)
