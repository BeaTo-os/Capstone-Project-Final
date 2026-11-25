from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from borrowing.models import BorrowingTransaction
from config.test_utils import TempMediaMixin, create_test_fixtures
from inventory.models import Equipment
from reports.models import AuditLog
from reservations.models import Reservation


class WebUIAndEndToEndWorkflowTests(TempMediaMixin, TestCase):
    def setUp(self):
        self.fx = create_test_fixtures()
        self.api = APIClient()

    def test_role_based_web_pages_render_with_real_data(self):
        # Borrower logs into web -> redirected to borrower portal, denied admin dashboard reports
        self.client.force_login(self.fx["borrower1"])
        dash_redirect = self.client.get(reverse("web:dashboard"))
        self.assertEqual(dash_redirect.status_code, 302)
        portal = self.client.get(reverse("web:borrower_portal"))
        self.assertEqual(portal.status_code, 200)
        self.assertContains(portal, "Test Oscilloscope")
        self.assertEqual(self.client.get(reverse("web:reports")).status_code, 403)
        self.assertEqual(self.client.get(reverse("web:settings")).status_code, 403)

        # Custodian can access operator dashboard, approval queue, equipment, reports, but NOT settings
        self.client.force_login(self.fx["custodian1"])
        for url_name in [
            "web:dashboard",
            "web:equipment_list",
            "web:reservations_list",
            "web:approval_queue",
            "web:issuance_queue",
            "web:active_borrowings",
            "web:overdue_list",
            "web:return_history",
            "web:borrowers_list",
            "web:reports",
            "web:audit_logs",
            "web:notifications_list",
            "web:equipment_qr_lookup",
            "web:profile",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url_name}")
        self.assertEqual(self.client.get(reverse("web:settings")).status_code, 403)

        # Administrator can access everything including categories, locations, custodians, settings & CSV
        self.client.force_login(self.fx["admin"])
        for url_name in ["web:categories", "web:locations", "web:custodians_list", "web:settings"]:
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

        csv_resp = self.client.get(reverse("web:reports") + "?export=inventory")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("TST-OSC-001", csv_resp.content.decode("utf-8"))

    def test_full_end_to_end_mobile_api_to_web_to_postgres_flow(self):
        now = timezone.now()

        # 1. Borrower signs in via DRF Token API (simulating Flutter app)
        login_resp = self.api.post(
            "/api/auth/login/",
            {"username": "test_bor1", "password": "Password@123"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        bor_token = login_resp.data["token"]
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {bor_token}")

        # 2. Borrower browses & checks availability
        eq_id = self.fx["eq1"].id
        start_iso = (now + timedelta(hours=2)).isoformat()
        end_iso = (now + timedelta(days=1)).isoformat()
        avail = self.api.get(
            f"/api/equipment/{eq_id}/availability/",
            {"start": start_iso, "end": end_iso, "quantity": 1},
        )
        self.assertEqual(avail.status_code, status.HTTP_200_OK)
        self.assertTrue(avail.data["available"])

        # 3. Borrower submits reservation via API
        res_resp = self.api.post(
            "/api/reservations/",
            {
                "equipment": eq_id,
                "requested_start": start_iso,
                "requested_end": end_iso,
                "purpose": "E2E Oscilloscope lab measurement",
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(res_resp.status_code, status.HTTP_201_CREATED)
        res_id = res_resp.data["id"]
        ref_num = res_resp.data["reference_number"]

        # 4. Django Web UI immediately displays the persisted PostgreSQL reservation
        self.client.force_login(self.fx["custodian1"])
        queue_page = self.client.get(reverse("web:approval_queue"))
        self.assertContains(queue_page, ref_num)

        # 5. Custodian approves via Web UI
        appr_post = self.client.post(
            reverse("web:reservation_detail", args=[res_id]),
            {"action": "approve_ready", "remarks": "Ready at counter"},
        )
        self.assertEqual(appr_post.status_code, 302)

        # 6. Flutter API reflects READY_FOR_ISSUANCE status
        bor_res = self.api.get(f"/api/reservations/{res_id}/")
        self.assertEqual(bor_res.data["status"], Reservation.Status.READY_FOR_ISSUANCE)

        # 7. Custodian processes issuance via Web UI
        expected_ret_str = (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        issue_post = self.client.post(
            reverse("web:issuance_process", args=[res_id]),
            {
                "expected_return_at": expected_ret_str,
                "condition_before_release": Equipment.Condition.EXCELLENT,
                "accessories_included": "Probes + Power Cable",
                "release_remarks": "Issued at E2E bench",
            },
        )
        self.assertEqual(issue_post.status_code, 302)

        # 8. Flutter API reflects active borrowing transaction
        brw_list = self.api.get("/api/borrowings/")
        self.assertEqual(brw_list.data["count"], 1)
        brw_id = brw_list.data["results"][0]["id"]
        self.assertEqual(brw_list.data["results"][0]["status"], BorrowingTransaction.Status.ACTIVE)

        # 9. Custodian processes return via Web UI
        ret_post = self.client.post(
            reverse("web:return_process", args=[brw_id]),
            {
                "condition_on_return": Equipment.Condition.GOOD,
                "missing_accessories": "",
                "damage_notes": "",
                "return_remarks": "Returned intact",
            },
        )
        self.assertEqual(ret_post.status_code, 302)

        # 10. Equipment availability, history, reports, and audit logs reflect completed flow
        self.fx["eq1"].refresh_from_db()
        self.assertEqual(self.fx["eq1"].status, Equipment.Status.AVAILABLE)
        self.assertEqual(self.fx["eq1"].condition, Equipment.Condition.GOOD)
        self.assertTrue(AuditLog.objects.filter(action="EQUIPMENT_RETURNED").exists())

        rep_page = self.client.get(reverse("web:reports"))
        self.assertContains(rep_page, "Test Oscilloscope")
