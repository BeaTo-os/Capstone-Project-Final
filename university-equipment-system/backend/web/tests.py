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


class DashboardAccuracyTests(TempMediaMixin, TestCase):
    """The dashboard must reflect real records and never mutate or invent them."""

    def setUp(self):
        self.fx = create_test_fixtures()
        self.admin = self.fx["admin"]
        self.client.force_login(self.admin)
        self.now = timezone.now()

    def _pending_reservation(self, *, start, end, status=Reservation.Status.PENDING):
        return Reservation.objects.create(
            borrower=self.fx["borrower1"],
            equipment=self.fx["eq1"],
            quantity=1,
            requested_start=start,
            requested_end=end,
            purpose="Dashboard test",
            status=status,
        )

    def _borrowing(self, *, issued_ago, due_in, equipment=None):
        return BorrowingTransaction.objects.create(
            borrower=self.fx["borrower1"],
            equipment=equipment or self.fx["eq2"],
            quantity=1,
            issued_at=self.now - issued_ago,
            expected_return_at=self.now + due_in,
            issuing_custodian=self.fx["custodian2"],
            condition_before_release=Equipment.Condition.GOOD,
        )

    def test_status_counts_always_add_up_to_total_equipment(self):
        from inventory.services import deactivate_equipment
        from reports.services import get_dashboard_kpis

        maintenance = Equipment.objects.create(
            name="Broken Meter",
            asset_code="TST-MNT-003",
            category=self.fx["cat1"],
            location=self.fx["loc1"],
            condition=Equipment.Condition.UNDER_MAINTENANCE,
            registered_by=self.admin,
        )
        deactivate_equipment(equipment=self.fx["eq1"], actor=self.admin, reason="Retired")
        kpis = get_dashboard_kpis(self.admin)

        self.assertEqual(maintenance.pk is not None and kpis["under_maintenance"], 1)
        self.assertEqual(kpis["inactive_equipment"], 1)
        self.assertEqual(
            kpis["available_equipment"]
            + kpis["reserved_equipment"]
            + kpis["borrowed_equipment"]
            + kpis["under_maintenance"]
            + kpis["inactive_equipment"],
            kpis["total_equipment"],
        )
        self.assertEqual(kpis["total_equipment"], Equipment.objects.count())

        page = self.client.get(reverse("web:dashboard"))
        rows = {row["label"]: row for row in page.context["status_breakdown"]}
        self.assertEqual(set(rows), {"Available", "Reserved", "Borrowed", "Under Maintenance", "Inactive"})
        self.assertEqual(rows["Reserved"]["count"], 0)  # zero-value statuses are still listed
        self.assertAlmostEqual(sum(r["percent"] for r in rows.values()), 100, delta=0.2)
        # Overdue and maintenance are separate KPI cards.
        self.assertContains(page, "Overdue Items")
        self.assertContains(page, "Under Maintenance")

    def test_pending_with_passed_start_is_flagged_but_never_changed(self):
        stale = self._pending_reservation(
            start=self.now - timedelta(hours=3), end=self.now + timedelta(days=1)
        )
        upcoming = self._pending_reservation(
            start=self.now + timedelta(days=2), end=self.now + timedelta(days=3)
        )
        approved = self._pending_reservation(
            start=self.now - timedelta(hours=5),
            end=self.now + timedelta(days=1),
            status=Reservation.Status.APPROVED,
        )

        page = self.client.get(reverse("web:dashboard"))
        queue = {r.pk: r for r in page.context["pending_queue"]}
        self.assertEqual(set(queue), {stale.pk, upcoming.pk})  # only genuinely PENDING records
        self.assertTrue(queue[stale.pk].start_passed)
        self.assertFalse(queue[upcoming.pk].start_passed)
        self.assertEqual(page.context["kpis"]["pending_start_passed"], 1)
        self.assertContains(page, "Start date passed")

        for res in (stale, upcoming, approved):
            before = res.status
            res.refresh_from_db()
            self.assertEqual(res.status, before)  # flagged for review, never auto-changed

        queue_page = self.client.get(reverse("web:approval_queue"))
        self.assertContains(queue_page, "Start date passed")

    def test_overdue_alert_return_flow_removes_it_from_active_overdue(self):
        from borrowing.services import process_return

        brw = self._borrowing(issued_ago=timedelta(days=4), due_in=-timedelta(days=1, hours=5))

        page = self.client.get(reverse("web:dashboard"))
        brw.refresh_from_db()
        self.assertEqual(brw.status, BorrowingTransaction.Status.OVERDUE)
        self.assertEqual([b.pk for b in page.context["overdue_alerts"]], [brw.pk])
        self.assertEqual(page.context["kpis"]["overdue_transactions"], 1)
        self.assertContains(page, reverse("web:return_process", args=[brw.pk]))
        self.assertContains(page, "1d 5h overdue")

        # The Return link goes through the existing return-processing workflow.
        self.assertEqual(self.client.get(reverse("web:return_process", args=[brw.pk])).status_code, 200)
        process_return(
            borrowing_id=brw.pk,
            custodian=self.fx["custodian2"],
            condition_on_return=Equipment.Condition.GOOD,
        )

        page = self.client.get(reverse("web:dashboard"))
        self.assertEqual(list(page.context["overdue_alerts"]), [])
        self.assertEqual(list(page.context["active_borrowings"]), [])
        self.assertEqual(page.context["kpis"]["overdue_transactions"], 0)
        self.assertEqual(page.context["kpis"]["active_borrowings"], 0)

    def test_recent_activity_is_newest_first_deduplicated_and_not_misleading(self):
        from reports.services import log_audit

        brw = self._borrowing(issued_ago=timedelta(hours=3), due_in=timedelta(days=2))
        older = log_audit(actor=self.fx["custodian2"], action="EQUIPMENT_ISSUED", target=brw)
        newer = log_audit(actor=self.fx["custodian2"], action="EQUIPMENT_RETURNED", target=brw)
        dup = log_audit(actor=self.fx["custodian2"], action="EQUIPMENT_RETURNED", target=brw)
        AuditLog.objects.filter(pk=older.pk).update(created_at=self.now - timedelta(days=2))
        AuditLog.objects.filter(pk=newer.pk).update(created_at=self.now - timedelta(hours=1))
        AuditLog.objects.filter(pk=dup.pk).update(created_at=self.now - timedelta(hours=1))

        page = self.client.get(reverse("web:dashboard"))
        feed = page.context["recent_activity"]
        self.assertEqual([e["title"] for e in feed], ["Returned", "Issued"])  # duplicate collapsed
        self.assertGreater(feed[0]["created_at"], feed[1]["created_at"])
        self.assertEqual(feed[0]["reference"], brw.transaction_reference)
        self.assertEqual(feed[0]["url"], reverse("web:borrowing_detail", args=[brw.pk]))
        self.assertContains(page, reverse("web:audit_logs"))
        # The status snapshot baked into the audit label (e.g. "(Active)") is not shown.
        self.assertNotIn("(Active)", page.content.decode())

    def test_custodian_dashboard_only_includes_their_scope(self):
        from reports.services import log_audit

        other_scope = self._borrowing(
            issued_ago=timedelta(hours=2), due_in=timedelta(days=1), equipment=self.fx["eq1"]
        )
        other_scope.issuing_custodian = self.fx["custodian1"]
        other_scope.save(update_fields=["issuing_custodian"])
        log_audit(actor=self.admin, action="EQUIPMENT_ISSUED", target=other_scope)

        self.client.force_login(self.fx["custodian2"])  # manages loc2 / eq2 only
        page = self.client.get(reverse("web:dashboard"))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["kpis"]["total_equipment"], 1)
        self.assertEqual(page.context["recent_activity"], [])
