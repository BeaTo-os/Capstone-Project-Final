import shutil
import tempfile

from django.test import override_settings

from accounts.models import User
from inventory.models import Category, Equipment, Location


class TempMediaMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._temp_media_dir = tempfile.mkdtemp(prefix="uems_test_media_")
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media_dir)
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._temp_media_dir, ignore_errors=True)
        super().tearDownClass()


def create_test_fixtures():
    loc1 = Location.objects.create(
        code="ECE-T1",
        name="Electronics Test Lab",
        building="Engineering",
        room_number="101",
    )
    loc2 = Location.objects.create(
        code="BIO-T2",
        name="Biology Test Lab",
        building="Science",
        room_number="202",
    )
    cat1 = Category.objects.create(code="TEST-OSC", name="Test Instruments")

    admin = User.objects.create_user(
        username="test_admin",
        password="Password@123",
        email="admin@test.edu",
        role=User.Role.ADMINISTRATOR,
        first_name="Admin",
        last_name="User",
        university_id="EMP-900",
        is_staff=True,
    )
    custodian1 = User.objects.create_user(
        username="test_cust1",
        password="Password@123",
        email="cust1@test.edu",
        role=User.Role.CUSTODIAN,
        first_name="Custodian",
        last_name="One",
        university_id="EMP-901",
    )
    custodian1.assigned_locations.add(loc1)

    custodian2 = User.objects.create_user(
        username="test_cust2",
        password="Password@123",
        email="cust2@test.edu",
        role=User.Role.CUSTODIAN,
        first_name="Custodian",
        last_name="Two",
        university_id="EMP-902",
    )
    custodian2.assigned_locations.add(loc2)

    borrower1 = User.objects.create_user(
        username="test_bor1",
        password="Password@123",
        email="bor1@test.edu",
        role=User.Role.BORROWER,
        first_name="Borrower",
        last_name="One",
        university_id="2025-001",
        department="BS CpE",
    )
    borrower2 = User.objects.create_user(
        username="test_bor2",
        password="Password@123",
        email="bor2@test.edu",
        role=User.Role.BORROWER,
        first_name="Borrower",
        last_name="Two",
        university_id="2025-002",
        department="BS ECE",
    )

    eq1 = Equipment.objects.create(
        name="Test Oscilloscope",
        asset_code="TST-OSC-001",
        serial_number="SN-TST-001",
        category=cat1,
        location=loc1,
        brand="Tektronix",
        model="TBS1052C",
        total_quantity=1,
        available_quantity=1,
        condition=Equipment.Condition.EXCELLENT,
        status=Equipment.Status.AVAILABLE,
        registered_by=admin,
        assigned_custodian=custodian1,
    )
    eq2 = Equipment.objects.create(
        name="Test Multi-Unit Kit",
        asset_code="TST-KIT-002",
        serial_number="SN-TST-002",
        category=cat1,
        location=loc2,
        brand="Arduino",
        model="Mega Kit",
        total_quantity=3,
        available_quantity=3,
        condition=Equipment.Condition.GOOD,
        status=Equipment.Status.AVAILABLE,
        registered_by=admin,
        assigned_custodian=custodian2,
    )
    return {
        "loc1": loc1,
        "loc2": loc2,
        "cat1": cat1,
        "admin": admin,
        "custodian1": custodian1,
        "custodian2": custodian2,
        "borrower1": borrower1,
        "borrower2": borrower2,
        "eq1": eq1,
        "eq2": eq2,
    }
