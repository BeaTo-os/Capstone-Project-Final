from rest_framework import status
from rest_framework.test import APITestCase

from config.test_utils import TempMediaMixin, create_test_fixtures
from notifications.models import Notification
from notifications.services import create_notification


class NotificationAndReportTests(TempMediaMixin, APITestCase):
    def setUp(self):
        self.fx = create_test_fixtures()
        self.n1 = create_notification(
            recipient=self.fx["borrower1"],
            notification_type=Notification.NotificationType.RESERVATION_SUBMITTED,
            title="Test 1",
            message="Msg 1",
        )
        self.n2 = create_notification(
            recipient=self.fx["borrower2"],
            notification_type=Notification.NotificationType.RESERVATION_APPROVED,
            title="Other User Notif",
            message="Msg 2",
        )

    def test_notifications_are_isolated_and_markable(self):
        self.client.force_authenticate(user=self.fx["borrower1"])
        lst = self.client.get("/api/notifications/")
        self.assertEqual(lst.status_code, status.HTTP_200_OK)
        self.assertEqual(lst.data["count"], 1)
        self.assertEqual(lst.data["unread_count"], 1)

        # Cannot access another borrower's notification
        self.assertEqual(
            self.client.get(f"/api/notifications/{self.n2.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        mk = self.client.post(f"/api/notifications/{self.n1.id}/mark-read/")
        self.assertEqual(mk.status_code, status.HTTP_200_OK)
        self.assertTrue(mk.data["is_read"])

        mk_all = self.client.post("/api/notifications/mark-all-read/")
        self.assertEqual(mk_all.status_code, status.HTTP_200_OK)

    def test_dashboard_kpis_reports_and_audit_immutability(self):
        self.client.force_authenticate(user=self.fx["borrower1"])
        self.assertEqual(self.client.get("/api/reports/dashboard/").status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.fx["admin"])
        kpi_resp = self.client.get("/api/reports/dashboard/")
        self.assertEqual(kpi_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(kpi_resp.data["total_equipment"], 2)
        self.assertEqual(kpi_resp.data["available_equipment"], 2)

        rep_resp = self.client.get("/api/reports/summary/")
        self.assertEqual(rep_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(rep_resp.data["inventory_summary"]["total_items"], 2)

        # Audit logs cannot be modified or created over API
        audit_post = self.client.post("/api/audit-logs/", {"action": "FAKE"}, format="json")
        self.assertEqual(audit_post.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
