from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import Profile


User = get_user_model()


class UserRoleTests(TestCase):
    def test_superuser_is_created_as_administrator(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="AdminPass123",
        )
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertTrue(admin.can_process_requests())
        self.assertTrue(hasattr(admin, "profile"))

    def test_student_profile_requires_student_number(self):
        student = User.objects.create_user(
            username="student2",
            password="TestPass123",
            role=User.Role.STUDENT,
        )
        profile = student.profile
        profile.student_number = ""
        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_new_user_gets_a_profile(self):
        user = User.objects.create_user(username="staff2", password="TestPass123", role=User.Role.STAFF)
        self.assertTrue(Profile.objects.filter(user=user).exists())
