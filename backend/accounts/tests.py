from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from config.test_utils import TempMediaMixin, create_test_fixtures


class AccountsAuthAndPermissionsTests(TempMediaMixin, APITestCase):
    def setUp(self):
        self.fx = create_test_fixtures()

    def test_token_login_profile_and_logout(self):
        resp = self.client.post(
            "/api/auth/login/",
            {"username": "test_bor1", "password": "Password@123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        token = resp.data["token"]
        self.assertEqual(resp.data["user"]["role"], User.Role.BORROWER)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        prof = self.client.get("/api/auth/profile/")
        self.assertEqual(prof.status_code, status.HTTP_200_OK)
        self.assertEqual(prof.data["username"], "test_bor1")

        out = self.client.post("/api/auth/logout/")
        self.assertEqual(out.status_code, status.HTTP_200_OK)

        # Token must no longer authenticate after logout
        prof_after = self.client.get("/api/auth/profile/")
        self.assertEqual(prof_after.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_cannot_login(self):
        self.fx["borrower1"].is_active = False
        self.fx["borrower1"].save(update_fields=["is_active"])
        resp = self.client.post(
            "/api/auth/login/",
            {"username": "test_bor1", "password": "Password@123"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_borrower_cannot_manage_users_or_categories(self):
        self.client.force_authenticate(user=self.fx["borrower1"])
        self.assertEqual(self.client.get("/api/users/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.post("/api/categories/", {"code": "NEW", "name": "New"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_custodian_sees_only_borrowers_and_cannot_create_users(self):
        self.client.force_authenticate(user=self.fx["custodian1"])
        resp = self.client.get("/api/users/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        roles = {u["role"] for u in resp.data["results"]}
        self.assertEqual(roles, {User.Role.BORROWER})

        create_resp = self.client.post(
            "/api/users/",
            {"username": "unauth_new", "password": "Password@123", "role": User.Role.BORROWER},
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_and_toggle_user_active(self):
        self.client.force_authenticate(user=self.fx["admin"])
        resp = self.client.post(
            "/api/users/",
            {
                "username": "new_bor",
                "password": "Password@123",
                "first_name": "New",
                "last_name": "Student",
                "email": "new@test.edu",
                "role": User.Role.BORROWER,
                "university_id": "2026-999",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        new_id = resp.data["id"]

        toggle = self.client.post(f"/api/users/{new_id}/toggle-active/")
        self.assertEqual(toggle.status_code, status.HTTP_200_OK)
        self.assertFalse(toggle.data["is_active"])
