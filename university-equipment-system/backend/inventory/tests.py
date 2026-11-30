from datetime import timedelta

from django.db import IntegrityError
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from config.test_utils import TempMediaMixin, create_test_fixtures
from inventory.models import Equipment
from reservations.services import create_reservation


class InventoryAndQRTests(TempMediaMixin, APITestCase):
    def setUp(self):
        self.fx = create_test_fixtures()

    def test_unique_asset_code_and_qr_auto_generated(self):
        eq = self.fx["eq1"]
        self.assertTrue(eq.qr_identifier.startswith("UEMS-EQP-"))
        self.assertTrue(bool(eq.qr_code_image.name))

        with self.assertRaises(IntegrityError):
            Equipment.objects.create(
                name="Duplicate Code",
                asset_code="TST-OSC-001",
                category=self.fx["cat1"],
                location=self.fx["loc1"],
                registered_by=self.fx["admin"],
            )

    def test_search_filter_and_qr_lookup(self):
        self.client.force_authenticate(user=self.fx["borrower1"])
        res_search = self.client.get("/api/equipment/?search=Oscilloscope")
        self.assertEqual(res_search.status_code, status.HTTP_200_OK)
        self.assertEqual(res_search.data["count"], 1)

        qr_code = self.fx["eq1"].qr_identifier
        qr_resp = self.client.get(f"/api/equipment/qr-lookup/?code={qr_code}")
        self.assertEqual(qr_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(qr_resp.data["asset_code"], "TST-OSC-001")

    def test_custodian_cannot_manage_unauthorized_location(self):
        self.client.force_authenticate(user=self.fx["custodian1"])
        # eq2 is in loc2, assigned to custodian2
        resp = self.client.patch(
            f"/api/equipment/{self.fx['eq2'].id}/",
            {"brand": "UnauthorizedEdit"},
            format="json",
        )
        self.assertIn(resp.status_code, {status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND})

        create_unauth = self.client.post(
            "/api/equipment/",
            {
                "name": "Out of Scope",
                "asset_code": "OOS-001",
                "category": self.fx["cat1"].id,
                "location": self.fx["loc2"].id,
                "total_quantity": 1,
            },
            format="json",
        )
        self.assertEqual(create_unauth.status_code, status.HTTP_403_FORBIDDEN)

    def test_deactivate_equipment_with_history_and_block_delete(self):
        now = timezone.now()
        create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq1"].id,
            requested_start=now + timedelta(days=1),
            requested_end=now + timedelta(days=2),
            purpose="Testing preservation",
        )
        self.client.force_authenticate(user=self.fx["admin"])
        # DELETE method is disabled on API
        del_resp = self.client.delete(f"/api/equipment/{self.fx['eq1'].id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # Pending reservation alone allows deactivation (only active borrowings or approved/ready block)
        deact = self.client.post(
            f"/api/equipment/{self.fx['eq1'].id}/deactivate/",
            {"reason": "Scheduled calibration"},
            format="json",
        )
        self.assertEqual(deact.status_code, status.HTTP_200_OK)
        self.assertFalse(deact.data["is_active"])
        self.assertEqual(deact.data["status"], Equipment.Status.INACTIVE)
