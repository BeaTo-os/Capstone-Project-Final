from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from borrowing.models import BorrowingTransaction
from borrowing.services import issue_equipment, sync_overdue_transactions
from config.test_utils import TempMediaMixin, create_test_fixtures
from inventory.models import Equipment
from notifications.models import Notification
from reservations.models import Reservation
from reservations.services import approve_reservation, create_reservation, reject_reservation


class BorrowingReturnAndOverdueTests(TempMediaMixin, APITestCase):
    def setUp(self):
        self.fx = create_test_fixtures()
        self.now = timezone.now()

    def test_cannot_issue_pending_or_rejected_reservation(self):
        res_pending = create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq1"].id,
            requested_start=self.now + timedelta(days=1),
            requested_end=self.now + timedelta(days=2),
            purpose="Pending test",
        )
        self.client.force_authenticate(user=self.fx["custodian1"])
        resp_pending = self.client.post(
            "/api/borrowings/issue/",
            {
                "reservation_id": res_pending.id,
                "expected_return_at": (self.now + timedelta(days=2)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(resp_pending.status_code, status.HTTP_400_BAD_REQUEST)

        reject_reservation(reservation_id=res_pending.id, reviewer=self.fx["custodian1"], remarks="No")
        resp_rejected = self.client.post(
            "/api/borrowings/issue/",
            {
                "reservation_id": res_pending.id,
                "expected_return_at": (self.now + timedelta(days=2)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(resp_rejected.status_code, status.HTTP_400_BAD_REQUEST)

    def test_issue_and_return_with_damage_marks_under_maintenance(self):
        res = create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq1"].id,
            requested_start=self.now + timedelta(hours=1),
            requested_end=self.now + timedelta(days=1),
            purpose="Waveform bench lab",
        )
        approve_reservation(reservation_id=res.id, reviewer=self.fx["custodian1"], mark_ready=True)

        self.client.force_authenticate(user=self.fx["custodian1"])
        issue_resp = self.client.post(
            "/api/borrowings/issue/",
            {
                "reservation_id": res.id,
                "expected_return_at": (self.now + timedelta(days=1)).isoformat(),
                "condition_before_release": Equipment.Condition.EXCELLENT,
                "accessories_included": "2x passive probes",
                "release_remarks": "Checked probes",
            },
            format="json",
        )
        self.assertEqual(issue_resp.status_code, status.HTTP_201_CREATED)
        brw_id = issue_resp.data["id"]

        self.fx["eq1"].refresh_from_db()
        self.assertEqual(self.fx["eq1"].status, Equipment.Status.BORROWED)

        # Return with damage reported -> equipment moves to UNDER_MAINTENANCE & DAMAGED
        ret_resp = self.client.post(
            f"/api/borrowings/{brw_id}/return/",
            {
                "condition_on_return": Equipment.Condition.DAMAGED,
                "missing_accessories": "Probe tip cap",
                "damage_reported": True,
                "damage_notes": "Ch1 BNC connector bent",
                "return_remarks": "Sent to repair bench",
            },
            format="json",
        )
        self.assertEqual(ret_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ret_resp.data["status"], BorrowingTransaction.Status.RETURNED)
        # Issuance snapshot preserved
        self.assertEqual(ret_resp.data["condition_before_release"], Equipment.Condition.EXCELLENT)

        self.fx["eq1"].refresh_from_db()
        res.refresh_from_db()
        self.assertEqual(self.fx["eq1"].condition, Equipment.Condition.DAMAGED)
        self.assertEqual(self.fx["eq1"].status, Equipment.Status.UNDER_MAINTENANCE)
        self.assertEqual(res.status, Reservation.Status.COMPLETED)

    def test_overdue_detection_and_reminder_notification(self):
        res = Reservation.objects.create(
            borrower=self.fx["borrower1"],
            equipment=self.fx["eq1"],
            quantity=1,
            requested_start=self.now - timedelta(days=3),
            requested_end=self.now - timedelta(days=1),
            purpose="Overdue test",
            status=Reservation.Status.APPROVED,
            reviewer=self.fx["custodian1"],
        )
        brw = issue_equipment(
            reservation_id=res.id,
            custodian=self.fx["custodian1"],
            issued_at=self.now - timedelta(days=3),
            expected_return_at=self.now - timedelta(days=1),
        )
        updated = sync_overdue_transactions()
        self.assertEqual(updated, 1)

        brw.refresh_from_db()
        self.assertEqual(brw.status, BorrowingTransaction.Status.OVERDUE)
        self.assertTrue(brw.is_overdue)
        self.assertGreaterEqual(brw.overdue_days, 1)

        # Overdue borrowing blocks new overlapping reservation
        self.client.force_authenticate(user=self.fx["borrower2"])
        blocked = self.client.post(
            "/api/reservations/",
            {
                "equipment": self.fx["eq1"].id,
                "requested_start": (self.now + timedelta(hours=2)).isoformat(),
                "requested_end": (self.now + timedelta(days=1)).isoformat(),
                "purpose": "Should fail while overdue",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)

        # Send manual reminder
        self.client.force_authenticate(user=self.fx["custodian1"])
        rem = self.client.post(f"/api/borrowings/{brw.id}/remind/")
        self.assertEqual(rem.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.fx["borrower1"],
                notification_type=Notification.NotificationType.RETURN_REMINDER,
            ).exists()
        )
