from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from borrowing.models import BorrowingTransaction
from borrowing.services import issue_equipment, process_return, sync_overdue_transactions
from inventory.models import Category, Equipment, Location
from reports.models import SystemSetting
from reports.services import log_audit
from reservations.models import Reservation
from reservations.services import (
    approve_reservation,
    cancel_reservation,
    create_reservation,
    mark_reservation_ready,
    reject_reservation,
)


class Command(BaseCommand):
    help = "Seed realistic university equipment inventory, users, reservations, borrowings, and audit logs."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Skip seeding check only if empty; if existing demo records exist, update/ensure idempotency.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()

        # 1. System Settings
        settings_obj = SystemSetting.get_solo()
        settings_obj.institution_name = "University Central Laboratories & Asset Office"
        settings_obj.default_borrowing_days = 3
        settings_obj.max_reservation_days = 14
        settings_obj.allow_borrower_qr_scan = True
        settings_obj.overdue_reminder_message = (
            "Your borrowed university equipment is overdue. Please return it promptly to the issuing laboratory."
        )
        settings_obj.save()

        # 2. Locations
        locations_spec = [
            ("ECE-101", "Electronics & Instrumentation Lab", "Engineering Hall", "Room 101", Location.LocationType.LABORATORY),
            ("PHY-204", "Optics & Photonics Lab", "Science Complex", "Room 204", Location.LocationType.LABORATORY),
            ("BIO-302", "Microbiology Research Lab", "Life Sciences Building", "Room 302", Location.LocationType.LABORATORY),
            ("AVO-110", "Academic Audio-Visual Office", "Administration Annex", "Room 110", Location.LocationType.OFFICE),
            ("CSE-405", "Robotics & Embedded Systems Lab", "Innovation Center", "Room 405", Location.LocationType.LABORATORY),
        ]
        locations = {}
        for code, name, bldg, room, ltype in locations_spec:
            loc, _ = Location.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "building": bldg,
                    "room_number": room,
                    "location_type": ltype,
                    "description": f"{name} located in {bldg} ({room}).",
                },
            )
            locations[code] = loc

        # 3. Categories
        categories_spec = [
            ("OSC", "Oscilloscopes & Signal Analyzers", "Electronic waveform and signal test equipment."),
            ("MIC", "Microscopes & Optical Instruments", "Compound, stereo, and digital optical inspection units."),
            ("AVR", "Audio-Visual & Projection", "Projectors, DSLR cameras, studio microphones, and tripods."),
            ("ROB", "Robotics & Microcontroller Kits", "Embedded development boards, LiDAR sensors, and robotic arms."),
            ("PWR", "Power Supplies & Multimeters", "Benchtop DC power supplies, precision meters, and thermal cameras."),
        ]
        categories = {}
        for code, name, desc in categories_spec:
            cat, _ = Category.objects.get_or_create(
                code=code,
                defaults={"name": name, "description": desc},
            )
            categories[code] = cat

        # 4. Users (Admin, Custodians, Borrowers)
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "Elena",
                "last_name": "Reyes",
                "email": "admin@university.edu",
                "role": User.Role.ADMINISTRATOR,
                "university_id": "EMP-0001",
                "department": "Property & Asset Management Office",
                "phone_number": "+63-917-100-0001",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("Admin@12345")
            admin_user.save()

        custodian1, c1_new = User.objects.get_or_create(
            username="custodian_eng",
            defaults={
                "first_name": "Marco",
                "last_name": "Santos",
                "email": "marco.santos@university.edu",
                "role": User.Role.CUSTODIAN,
                "university_id": "EMP-1021",
                "department": "College of Engineering",
                "phone_number": "+63-917-200-1021",
            },
        )
        if c1_new:
            custodian1.set_password("Custodian@123")
            custodian1.save()
        custodian1.assigned_locations.set([locations["ECE-101"], locations["CSE-405"], locations["AVO-110"]])

        custodian2, c2_new = User.objects.get_or_create(
            username="custodian_sci",
            defaults={
                "first_name": "Clarissa",
                "last_name": "Mendoza",
                "email": "clarissa.mendoza@university.edu",
                "role": User.Role.CUSTODIAN,
                "university_id": "EMP-1022",
                "department": "College of Science",
                "phone_number": "+63-917-200-1022",
            },
        )
        if c2_new:
            custodian2.set_password("Custodian@123")
            custodian2.save()
        custodian2.assigned_locations.set([locations["PHY-204"], locations["BIO-302"]])

        borrowers_spec = [
            ("borrower1", "Bea", "To-os", "2023-00412", "BS Computer Engineering", "bea.toos@university.edu", "+63-917-300-0412"),
            ("borrower2", "Daniel", "Villanueva", "2023-00877", "BS Electronics Engineering", "daniel.v@university.edu", "+63-917-300-0877"),
            ("borrower3", "Sofia", "Delgado", "2024-00119", "BS Biology", "sofia.delgado@university.edu", "+63-917-300-0119"),
        ]
        borrowers = {}
        for uname, fn, ln, uid, dept, mail, phone in borrowers_spec:
            b, b_new = User.objects.get_or_create(
                username=uname,
                defaults={
                    "first_name": fn,
                    "last_name": ln,
                    "email": mail,
                    "role": User.Role.BORROWER,
                    "university_id": uid,
                    "department": dept,
                    "phone_number": phone,
                },
            )
            if b_new:
                b.set_password("Borrower@123")
                b.save()
            borrowers[uname] = b

        # 5. Equipment Inventory
        equipment_spec = [
            ("EQP-OSC-001", "Tektronix TBS1052C Digital Oscilloscope", "OSC", "ECE-101", custodian1, "Tektronix", "TBS1052C", "SN-TEK-883401", 2, Equipment.Condition.EXCELLENT, Decimal("38500.00"), True),
            ("EQP-OSC-002", "Rigol DS1054Z 4-Channel Oscilloscope", "OSC", "ECE-101", custodian1, "Rigol", "DS1054Z", "SN-RIG-442910", 1, Equipment.Condition.GOOD, Decimal("29000.00"), True),
            ("EQP-PWR-001", "Keysight E36312A Triple Output DC Supply", "PWR", "ECE-101", custodian1, "Keysight", "E36312A", "SN-KEY-190022", 2, Equipment.Condition.EXCELLENT, Decimal("45000.00"), True),
            ("EQP-PWR-002", "FLIR E5-XT Thermal Imaging Camera", "PWR", "ECE-101", custodian1, "FLIR", "E5-XT", "SN-FLR-773120", 1, Equipment.Condition.GOOD, Decimal("62000.00"), True),
            ("EQP-ROB-001", "NVIDIA Jetson Orin Nano Developer Kit", "ROB", "CSE-405", custodian1, "NVIDIA", "Orin Nano 8GB", "SN-NVD-331098", 3, Equipment.Condition.EXCELLENT, Decimal("34000.00"), True),
            ("EQP-ROB-002", "RPLIDAR A2M12 360 Laser Range Scanner", "ROB", "CSE-405", custodian1, "SLAMTEC", "A2M12", "SN-SLM-512004", 2, Equipment.Condition.GOOD, Decimal("18500.00"), True),
            ("EQP-AVR-001", "Epson EB-X51 XGA 3LCD Projector", "AVR", "AVO-110", custodian1, "Epson", "EB-X51", "SN-EPS-661209", 2, Equipment.Condition.GOOD, Decimal("27500.00"), True),
            ("EQP-AVR-002", "Sony Alpha a6400 Mirrorless Camera Kit", "AVR", "AVO-110", custodian1, "Sony", "ILCE-6400L", "SN-SNY-904512", 1, Equipment.Condition.EXCELLENT, Decimal("54000.00"), True),
            ("EQP-MIC-001", "Olympus CX23 Binocular Biological Microscope", "MIC", "BIO-302", custodian2, "Olympus", "CX23", "SN-OLY-209341", 2, Equipment.Condition.EXCELLENT, Decimal("72000.00"), True),
            ("EQP-MIC-002", "Nikon SMZ745T Trinocular Stereo Microscope", "MIC", "PHY-204", custodian2, "Nikon", "SMZ745T", "SN-NIK-550112", 1, Equipment.Condition.UNDER_MAINTENANCE, Decimal("98000.00"), True),
            ("EQP-AVR-003", "Legacy Overhead Transparency Projector", "AVR", "AVO-110", custodian1, "3M", "1700 Series", "SN-3MP-001092", 1, Equipment.Condition.FAIR, Decimal("12000.00"), False),
        ]
        equipment_map = {}
        for acode, name, cat_c, loc_c, cust, brand, model, sn, qty, cond, cost, active in equipment_spec:
            eq, created_eq = Equipment.objects.get_or_create(
                asset_code=acode,
                defaults={
                    "name": name,
                    "category": categories[cat_c],
                    "location": locations[loc_c],
                    "laboratory_or_office": locations[loc_c].name,
                    "brand": brand,
                    "model": model,
                    "serial_number": sn,
                    "description": f"University-owned {brand} {model} assigned to {locations[loc_c].name}.",
                    "total_quantity": qty,
                    "available_quantity": qty if active else 0,
                    "condition": cond,
                    "status": Equipment.Status.AVAILABLE if active else Equipment.Status.INACTIVE,
                    "acquisition_date": (now - timedelta(days=365)).date(),
                    "acquisition_cost": cost,
                    "registered_by": admin_user,
                    "assigned_custodian": cust,
                    "is_active": active,
                    "deactivation_reason": "Retired legacy audio-visual unit." if not active else "",
                },
            )
            if not eq.qr_code_image:
                eq.generate_qr_png(save_model=True)
            if created_eq:
                log_audit(actor=admin_user, action="EQUIPMENT_CREATED", target=eq, remarks="Seeded initial catalog item")
            equipment_map[acode] = eq

        # 6. Seed realistic workflow scenarios only if no reservations exist yet
        if Reservation.objects.count() == 0 and BorrowingTransaction.objects.count() == 0:
            # Scenario A: Completed return (historical transaction)
            res_completed = Reservation.objects.create(
                borrower=borrowers["borrower1"],
                equipment=equipment_map["EQP-AVR-001"],
                quantity=1,
                requested_start=now - timedelta(days=9),
                requested_end=now - timedelta(days=7),
                purpose="Capstone defense rehearsal presentation in Room 305.",
                status=Reservation.Status.APPROVED,
                reviewer=custodian1,
                reviewed_at=now - timedelta(days=10),
                review_remarks="Approved for defense rehearsal.",
            )
            brw_completed = issue_equipment(
                reservation_id=res_completed.id,
                custodian=custodian1,
                issued_at=now - timedelta(days=9),
                expected_return_at=now - timedelta(days=7),
                condition_before_release=Equipment.Condition.GOOD,
                accessories_included="HDMI cable, power cord, remote control, carrying bag",
                release_remarks="Verified lamp hours and accessories.",
            )
            process_return(
                borrowing_id=brw_completed.id,
                custodian=custodian1,
                actual_return_at=now - timedelta(days=7, hours=-2),
                condition_on_return=Equipment.Condition.GOOD,
                damage_reported=False,
                return_remarks="Returned complete with all accessories.",
            )

            # Scenario B: Active borrowing (currently checked out)
            res_active = Reservation.objects.create(
                borrower=borrowers["borrower2"],
                equipment=equipment_map["EQP-OSC-002"],
                quantity=1,
                requested_start=now - timedelta(hours=18),
                requested_end=now + timedelta(days=2),
                purpose="Signal ripple measurement for ECE 412 Power Electronics laboratory.",
                status=Reservation.Status.APPROVED,
                reviewer=custodian1,
                reviewed_at=now - timedelta(days=1),
                review_remarks="Approved for lab experiment.",
            )
            issue_equipment(
                reservation_id=res_active.id,
                custodian=custodian1,
                issued_at=now - timedelta(hours=16),
                expected_return_at=now + timedelta(days=2),
                condition_before_release=Equipment.Condition.GOOD,
                accessories_included="2x 100MHz passive probes, IEC power cord",
                release_remarks="Probes calibrated before release.",
            )

            # Scenario C: Overdue borrowing (past expected_return_at)
            res_overdue = Reservation.objects.create(
                borrower=borrowers["borrower1"],
                equipment=equipment_map["EQP-PWR-002"],
                quantity=1,
                requested_start=now - timedelta(days=5),
                requested_end=now - timedelta(days=2),
                purpose="Thermal inspection of embedded motor driver PCB prototype.",
                status=Reservation.Status.APPROVED,
                reviewer=custodian1,
                reviewed_at=now - timedelta(days=6),
                review_remarks="Handle lens cap carefully.",
            )
            issue_equipment(
                reservation_id=res_overdue.id,
                custodian=custodian1,
                issued_at=now - timedelta(days=5),
                expected_return_at=now - timedelta(days=2),
                condition_before_release=Equipment.Condition.GOOD,
                accessories_included="USB-C cable, hard carrying case, battery pack",
                release_remarks="Battery charged to 100%.",
            )
            sync_overdue_transactions()

            # Scenario D: Approved & Ready for Issuance (for live demo issuance!)
            res_ready = create_reservation(
                borrower=borrowers["borrower3"],
                equipment_id=equipment_map["EQP-MIC-001"].id,
                requested_start=now + timedelta(hours=1),
                requested_end=now + timedelta(days=3),
                purpose="Cellular morphology observation for BIO 310 thesis project.",
                quantity=1,
            )
            approve_reservation(
                reservation_id=res_ready.id,
                reviewer=custodian2,
                remarks="Microscope stage cleaned and ready at Biology Lab counter.",
                mark_ready=True,
            )

            # Scenario E: Pending Reservations (for approval queue!)
            create_reservation(
                borrower=borrowers["borrower1"],
                equipment_id=equipment_map["EQP-ROB-001"].id,
                requested_start=now + timedelta(days=1),
                requested_end=now + timedelta(days=4),
                purpose="Edge computer vision inference testing for Autonomous Rover prototype.",
                quantity=1,
            )
            create_reservation(
                borrower=borrowers["borrower2"],
                equipment_id=equipment_map["EQP-OSC-001"].id,
                requested_start=now + timedelta(days=2),
                requested_end=now + timedelta(days=5),
                purpose="PWM inverter switching transient validation.",
                quantity=1,
            )

            # Scenario F: Rejected and Cancelled examples
            res_rej = create_reservation(
                borrower=borrowers["borrower2"],
                equipment_id=equipment_map["EQP-AVR-002"].id,
                requested_start=now + timedelta(days=7),
                requested_end=now + timedelta(days=10),
                purpose="Off-campus weekend trip.",
                quantity=1,
            )
            reject_reservation(
                reservation_id=res_rej.id,
                reviewer=custodian1,
                remarks="Audio-visual cameras are restricted to approved academic campus activities.",
            )

            res_can = create_reservation(
                borrower=borrowers["borrower3"],
                equipment_id=equipment_map["EQP-PWR-001"].id,
                requested_start=now + timedelta(days=12),
                requested_end=now + timedelta(days=14),
                purpose="Temporary circuit bench test.",
                quantity=1,
            )
            cancel_reservation(
                reservation_id=res_can.id,
                actor=borrowers["borrower3"],
                reason="Lab schedule rescheduled to next month.",
            )

        from inventory.volume_seed import seed_volume_equipment

        seed_volume_equipment(admin=admin_user, target=250, stdout=self.stdout)
        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully into PostgreSQL!"))
        self.stdout.write(
            f"Summary: Users={User.objects.count()}, Categories={Category.objects.count()}, "
            f"Locations={Location.objects.count()}, Equipment={Equipment.objects.count()}, "
            f"Reservations={Reservation.objects.count()}, Borrowings={BorrowingTransaction.objects.count()}"
        )
