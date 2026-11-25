from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.db import close_old_connections
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from config.test_utils import TempMediaMixin, create_test_fixtures
from inventory.models import Equipment
from reservations.models import Reservation
from reservations.services import check_equipment_availability, create_reservation


class ReservationConflictAndWorkflowTests(TempMediaMixin, APITestCase):
    def setUp(self):
        self.fx = create_test_fixtures()
        self.base_start = timezone.now() + timedelta(days=2)
        self.base_end = self.base_start + timedelta(hours=6)

    def test_date_validation_and_inactive_equipment_blocked(self):
        self.client.force_authenticate(user=self.fx["borrower1"])
        # End before start
        bad_dates = self.client.post(
            "/api/reservations/",
            {
                "equipment": self.fx["eq1"].id,
                "requested_start": self.base_end.isoformat(),
                "requested_end": self.base_start.isoformat(),
                "purpose": "Invalid window",
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(bad_dates.status_code, status.HTTP_400_BAD_REQUEST)

        # Inactive equipment
        self.fx["eq1"].is_active = False
        self.fx["eq1"].save()
        inact_resp = self.client.post(
            "/api/reservations/",
            {
                "equipment": self.fx["eq1"].id,
                "requested_start": self.base_start.isoformat(),
                "requested_end": self.base_end.isoformat(),
                "purpose": "Inactive item",
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(inact_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_double_booking_all_overlap_scenarios(self):
        # Create baseline reservation [base_start, base_end] on 1-unit equipment eq1
        create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq1"].id,
            requested_start=self.base_start,
            requested_end=self.base_end,
            purpose="Primary booking",
        )
        self.client.force_authenticate(user=self.fx["borrower2"])

        overlap_cases = [
            # Identical window
            (self.base_start, self.base_end),
            # Partial left overlap
            (self.base_start - timedelta(hours=2), self.base_start + timedelta(hours=2)),
            # Partial right overlap
            (self.base_end - timedelta(hours=2), self.base_end + timedelta(hours=2)),
            # Contained inside existing
            (self.base_start + timedelta(hours=1), self.base_end - timedelta(hours=1)),
            # Enclosing existing
            (self.base_start - timedelta(hours=1), self.base_end + timedelta(hours=1)),
        ]
        for s, e in overlap_cases:
            resp = self.client.post(
                "/api/reservations/",
                {
                    "equipment": self.fx["eq1"].id,
                    "requested_start": s.isoformat(),
                    "requested_end": e.isoformat(),
                    "purpose": "Overlapping test",
                    "quantity": 1,
                },
                format="json",
            )
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Adjacent non-overlapping booking MUST succeed
        adj = self.client.post(
            "/api/reservations/",
            {
                "equipment": self.fx["eq1"].id,
                "requested_start": self.base_end.isoformat(),
                "requested_end": (self.base_end + timedelta(hours=4)).isoformat(),
                "purpose": "Adjacent slot",
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(adj.status_code, status.HTTP_201_CREATED)

    def test_multi_unit_capacity_check(self):
        # eq2 has 3 units
        create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq2"].id,
            requested_start=self.base_start,
            requested_end=self.base_end,
            purpose="Uses 2 units",
            quantity=2,
        )
        avail_1 = check_equipment_availability(
            equipment=self.fx["eq2"],
            requested_start=self.base_start,
            requested_end=self.base_end,
            quantity=1,
        )
        self.assertTrue(avail_1["available"])
        self.assertEqual(avail_1["available_units"], 1)

        avail_2 = check_equipment_availability(
            equipment=self.fx["eq2"],
            requested_start=self.base_start,
            requested_end=self.base_end,
            quantity=2,
        )
        self.assertFalse(avail_2["available"])

    def test_approval_rejection_self_approval_and_invalid_transitions(self):
        res = create_reservation(
            borrower=self.fx["borrower1"],
            equipment_id=self.fx["eq1"].id,
            requested_start=self.base_start,
            requested_end=self.base_end,
            purpose="Oscilloscope test",
        )

        # Borrower cannot approve own or others' reservations
        self.client.force_authenticate(user=self.fx["borrower1"])
        self.assertEqual(
            self.client.post(f"/api/reservations/{res.id}/approve/", {}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Borrower2 cannot view or cancel Borrower1's reservation
        self.client.force_authenticate(user=self.fx["borrower2"])
        self.assertEqual(
            self.client.get(f"/api/reservations/{res.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Custodian2 (wrong location) cannot approve eq1
        self.client.force_authenticate(user=self.fx["custodian2"])
        self.assertEqual(
            self.client.post(f"/api/reservations/{res.id}/approve/", {}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Rejection requires remarks
        self.client.force_authenticate(user=self.fx["custodian1"])
        rej_no_reason = self.client.post(
            f"/api/reservations/{res.id}/reject/",
            {"remarks": ""},
            format="json",
        )
        self.assertEqual(rej_no_reason.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid approval
        appr = self.client.post(
            f"/api/reservations/{res.id}/approve/",
            {"remarks": "Approved for lab bench 2"},
            format="json",
        )
        self.assertEqual(appr.status_code, status.HTTP_200_OK)
        self.assertEqual(appr.data["status"], Reservation.Status.APPROVED)

        # Duplicate approval fails
        dup = self.client.post(
            f"/api/reservations/{res.id}/approve/",
            {"remarks": "Again"},
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Rejecting already approved reservation fails
        rej_after_appr = self.client.post(
            f"/api/reservations/{res.id}/reject/",
            {"remarks": "Too late"},
            format="json",
        )
        self.assertEqual(rej_after_appr.status_code, status.HTTP_400_BAD_REQUEST)


class ConcurrentReservationTests(TempMediaMixin, TransactionTestCase):
    def setUp(self):
        self.fx = create_test_fixtures()

    def test_concurrent_reservations_prevent_double_booking(self):
        start = timezone.now() + timedelta(days=3)
        end = start + timedelta(hours=5)

        def attempt_book(user):
            close_old_connections()
            try:
                res = create_reservation(
                    borrower=user,
                    equipment_id=self.fx["eq1"].id,
                    requested_start=start,
                    requested_end=end,
                    purpose="Concurrent thread booking",
                    quantity=1,
                )
                return ("ok", res.id)
            except Exception as exc:
                return ("err", str(exc))
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt_book, [self.fx["borrower1"], self.fx["borrower2"]]))

        successes = [r for r in results if r[0] == "ok"]
        failures = [r for r in results if r[0] == "err"]
        self.assertEqual(len(successes), 1)
        self.assertEqual(len(failures), 1)
