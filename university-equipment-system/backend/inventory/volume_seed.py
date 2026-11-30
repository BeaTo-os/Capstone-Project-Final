"""Two hundred fifty property-tagged equipment records for the Project 2 demo database.

Each row is one university asset (or a counted classroom kit) with a real brand,
serial, laboratory, and acquisition cost. A smaller set of reservations and
borrowings is attached so the custody workflow is not an empty shelf.
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.utils import timezone

from borrowing.services import issue_equipment, process_return, sync_overdue_transactions
from inventory.models import Category, Equipment, Location
from inventory.services import sync_equipment_availability_status
from reservations.models import Reservation
from reservations.services import approve_reservation, cancel_reservation, create_reservation, reject_reservation

VOLUME_PREFIX = "lab.user."

LOCATIONS = [
    ("COE-201", "Computer Engineering Workstation Lab", "Engineering Hall", "Room 201", Location.LocationType.LABORATORY),
    ("CVE-115", "Materials Testing Laboratory", "Engineering Hall", "Room 115", Location.LocationType.LABORATORY),
    ("MEC-018", "Machine Shop", "Engineering Hall", "Shop 018", Location.LocationType.LABORATORY),
    ("ARC-012", "Surveying Equipment Room", "Engineering Hall", "Room 012", Location.LocationType.STORAGE),
    ("CHM-210", "Analytical Chemistry Laboratory", "Science Complex", "Room 210", Location.LocationType.LABORATORY),
    ("NUR-108", "Clinical Skills Laboratory", "Health Sciences Building", "Room 108", Location.LocationType.LABORATORY),
    ("ITC-301", "Network Operations Laboratory", "Innovation Center", "Room 301", Location.LocationType.LABORATORY),
    ("LIB-AV2", "Multimedia Resource Center", "University Library", "2nd Floor", Location.LocationType.OFFICE),
]

CATEGORIES = [
    ("CMP", "Computers & Mobile Workstations", "Loaner laptops, desktops, and tablets carried on the property ledger."),
    ("NET", "Network & Cable Test Equipment", "Switches, wireless access points, and cable certifiers."),
    ("CHM", "Chemistry & Analytical Instruments", "Balances, meters, centrifuges, and spectrophotometers."),
    ("MEC", "Mechanical & Workshop Tools", "Measuring tools and bench equipment assigned to the machine shop."),
    ("SRV", "Surveying & Field Instruments", "Total stations, levels, and distance meters for field courses."),
    ("MED", "Clinical Skills Equipment", "Training manikins and diagnostic tools for the nursing laboratory."),
]

# category, name, brand, model, unit cost, quantity, accessories
TEMPLATES = [
    ("OSC", "Tektronix TBS1102C Digital Oscilloscope", "Tektronix", "TBS1102C", "42800.00", 1, "Two TPP0100 voltage probes, IEC power cord"),
    ("OSC", "Keysight DSOX1202G Oscilloscope", "Keysight", "DSOX1202G", "51200.00", 1, "N2843A probes, power cord, calibration certificate"),
    ("OSC", "GW Instek GDS-1102B Oscilloscope", "GW Instek", "GDS-1102B", "24600.00", 1, "Two GTP-100B-4 probes, power cord"),
    ("PWR", "Fluke 87V Industrial Multimeter", "Fluke", "87V", "21400.00", 1, "TL75 test leads, AC175 alligator clips, holster"),
    ("PWR", "UNI-T UTP3315TFL DC Power Supply", "UNI-T", "UTP3315TFL", "9800.00", 1, "IEC power cord, output leads"),
    ("PWR", "FLIR E6-XT Thermal Camera", "FLIR", "E6-XT", "68500.00", 1, "USB cable, hard case, spare battery"),
    ("PWR", "Kyoritsu 3005A Insulation Tester", "Kyoritsu", "3005A", "16300.00", 1, "Test leads, carrying case"),
    ("MIC", "Nikon Eclipse E100 Microscope", "Nikon", "E100", "64000.00", 1, "4x/10x/40x/100x objectives, dust cover"),
    ("MIC", "AmScope T720 Trinocular Microscope", "AmScope", "T720", "45500.00", 1, "C-mount camera adapter, slides box"),
    ("MIC", "Leica EZ4 Stereo Microscope", "Leica", "EZ4", "87000.00", 1, "Eyecups, dust cover, stage plate"),
    ("AVR", "BenQ MW560 Classroom Projector", "BenQ", "MW560", "28900.00", 1, "HDMI cable, power cord, remote, carrying bag"),
    ("AVR", "Sony ZV-E10 Content Camera", "Sony", "ZV-E10", "49800.00", 1, "16-50mm kit lens, NP-FW50 battery, USB-C cable"),
    ("AVR", "Shure SM58 Vocal Microphone", "Shure", "SM58", "7200.00", 1, "Microphone clip, zipper pouch"),
    ("AVR", "Manfrotto Befree Aluminum Tripod", "Manfrotto", "MKBFRTA4", "8900.00", 1, "Ball head, padded bag"),
    ("ROB", "Arduino Mega 2560 Classroom Kit", "Arduino", "A000067", "6500.00", 5, "Mega board, jumper wires, breadboard, USB cable"),
    ("ROB", "Raspberry Pi 5 Lab Kit", "Raspberry Pi", "Pi 5 8GB", "9800.00", 1, "Official 27W supply, microSD, HDMI cable"),
    ("ROB", "Dobot Magician Lite Training Arm", "Dobot", "Magician Lite", "42000.00", 1, "Suction cup, gripper, power adapter"),
    ("CMP", "Dell Latitude 5440 Loaner Laptop", "Dell", "Latitude 5440", "62000.00", 1, "65W charger, sleeve"),
    ("CMP", "Lenovo ThinkPad E14 Loaner Laptop", "Lenovo", "ThinkPad E14 G6", "54500.00", 1, "65W charger, sleeve"),
    ("CMP", "HP ProBook 450 Loaner Laptop", "HP", "ProBook 450 G10", "49800.00", 1, "45W charger"),
    ("CMP", "Apple iPad 10th Generation Loaner", "Apple", "iPad 10", "32000.00", 1, "USB-C charge cable, protective case"),
    ("NET", "Cisco Catalyst 1000 24-Port Switch", "Cisco", "C1000-24T-4G-L", "38500.00", 1, "Power cord, rack ears, console cable"),
    ("NET", "Ubiquiti UniFi U6+ Access Point", "Ubiquiti", "U6+", "8900.00", 1, "PoE injector, mounting kit"),
    ("NET", "Fluke Networks LinkIQ Cable Tester", "Fluke Networks", "LinkIQ", "96000.00", 1, "Remote ID, RJ45 patch cord, case"),
    ("CHM", "Ohaus Pioneer PX Analytical Balance", "Ohaus", "PX224", "74000.00", 1, "Draft shield, calibration mass, power adapter"),
    ("CHM", "Hanna HI98107 pH Meter", "Hanna", "HI98107", "4200.00", 1, "Calibration sachets, storage cap"),
    ("CHM", "mySPIN 6 Mini Centrifuge", "Thermo Scientific", "mySPIN 6", "18500.00", 1, "1.5 mL rotor, tube adapters"),
    ("CHM", "Spectronic 200 Spectrophotometer", "Thermo Scientific", "Spectronic 200", "125000.00", 1, "Cuvette holder, power cord, dust cover"),
    ("MEC", "Mitutoyo 500-196-30 Digital Caliper", "Mitutoyo", "500-196-30", "6800.00", 1, "SR44 battery, plastic case"),
    ("MEC", "Weller WE1010 Soldering Station", "Weller", "WE1010", "9200.00", 1, "WEP70 iron, stand, sponge"),
    ("MEC", "Starrett 196 Dial Indicator", "Starrett", "196B", "5400.00", 1, "Lug back, protective case"),
    ("SRV", "Topcon GM-50 Total Station", "Topcon", "GM-50", "285000.00", 1, "Tripod, prism, battery, charger, rain cover"),
    ("SRV", "Leica DISTO D2 Laser Distance Meter", "Leica", "DISTO D2", "14500.00", 1, "Pouch, hand strap"),
    ("SRV", "Nikon AC-2S Automatic Level", "Nikon", "AC-2S", "22000.00", 1, "Aluminum tripod, leveling staff"),
    ("MED", "Laerdal Little Anne QCPR Manikin", "Laerdal", "Little Anne QCPR", "38000.00", 1, "Training mat, 6 face skins, clothing"),
    ("MED", "Omron HEM-7156 Blood Pressure Monitor", "Omron", "HEM-7156", "3200.00", 1, "Cuff, storage bag"),
    ("MED", "3M Littmann Classic III Stethoscope", "3M Littmann", "Classic III", "7800.00", 1, "Spare ear tips, name tag"),
    ("MED", "Welch Allyn Diagnostic Otoscope", "Welch Allyn", "25020", "11200.00", 1, "Specula set, handle, charger"),
]

CUSTODIANS = [
    ("custodian_coe", "Paolo", "Ramos", "EMP-2101", "College of Engineering", "+63-917-210-2101", ["COE-201", "CVE-115", "MEC-018", "ARC-012"]),
    ("custodian_chem", "Andrea", "Flores", "EMP-2102", "College of Science", "+63-917-210-2102", ["CHM-210"]),
    ("custodian_health", "Jonah", "Cruz", "EMP-2103", "College of Nursing", "+63-917-210-2103", ["NUR-108"]),
    ("custodian_it", "Miguel", "Tan", "EMP-2104", "College of Computing Studies", "+63-917-210-2104", ["ITC-301", "LIB-AV2"]),
]

LOCATION_CUSTODIAN = {
    "COE-201": "custodian_coe",
    "CVE-115": "custodian_coe",
    "MEC-018": "custodian_coe",
    "ARC-012": "custodian_coe",
    "CHM-210": "custodian_chem",
    "NUR-108": "custodian_health",
    "ITC-301": "custodian_it",
    "LIB-AV2": "custodian_it",
    "ECE-101": "custodian_eng",
    "CSE-405": "custodian_eng",
    "AVO-110": "custodian_eng",
    "PHY-204": "custodian_sci",
    "BIO-302": "custodian_sci",
}

CATEGORY_LOCATION = {
    "OSC": ["ECE-101", "COE-201"],
    "PWR": ["ECE-101", "CVE-115"],
    "MIC": ["BIO-302", "PHY-204", "CHM-210"],
    "AVR": ["AVO-110", "LIB-AV2"],
    "ROB": ["CSE-405", "COE-201"],
    "CMP": ["COE-201", "ITC-301", "LIB-AV2"],
    "NET": ["ITC-301"],
    "CHM": ["CHM-210"],
    "MEC": ["MEC-018", "CVE-115"],
    "SRV": ["ARC-012"],
    "MED": ["NUR-108"],
}

BORROWERS = [
    ("Bea", "To-os", "BS Computer Engineering"),
    ("Daniel", "Villanueva", "BS Electronics Engineering"),
    ("Sofia", "Delgado", "BS Biology"),
    ("Marco", "Reyes", "BS Civil Engineering"),
    ("Angela", "Santos", "BS Nursing"),
    ("Christian", "Garcia", "BS Information Technology"),
    ("Patricia", "Mendoza", "BS Accountancy"),
    ("Joshua", "Cruz", "BS Computer Engineering"),
    ("Mikaela", "Flores", "BS Psychology"),
    ("Nathan", "Ramos", "BS Electronics Engineering"),
    ("Isabelle", "Navarro", "BS Biology"),
    ("Paolo", "Domingo", "BS Hospitality Management"),
    ("Celine", "Bautista", "BS Nursing"),
    ("Harold", "Lim", "BS Computer Science"),
    ("Yna", "Castillo", "Bachelor of Secondary Education"),
    ("Jerome", "Aquino", "BS Civil Engineering"),
    ("Faith", "Gonzales", "BS Chemistry"),
    ("Lance", "Torres", "BS Information Technology"),
    ("Rochelle", "Fernandez", "BS Nursing"),
    ("Andrei", "Dizon", "BS Computer Engineering"),
    ("Hannah", "Pascual", "BS Biology"),
    ("Vincent", "Ocampo", "BS Electronics Engineering"),
    ("Katrina", "Magno", "BS Accountancy"),
    ("Diego", "Salazar", "BS Civil Engineering"),
    ("Elaine", "Gutierrez", "BS Psychology"),
    ("Renzo", "Padilla", "BS Information Technology"),
    ("Shiela", "Abad", "BS Nursing"),
    ("Gabriel", "Corpuz", "BS Computer Science"),
    ("Olive", "Herrera", "BS Biology"),
    ("Tristan", "Ilagan", "BS Electronics Engineering"),
    ("Valerie", "Quinto", "Bachelor of Secondary Education"),
    ("Jomar", "Evangelista", "BS Civil Engineering"),
    ("Aira", "Natividad", "BS Nursing"),
    ("Felix", "Mercado", "BS Computer Engineering"),
    ("Grace", "Rivera", "BS Hospitality Management"),
    ("Hector", "Soriano", "BS Chemistry"),
]

PURPOSES = {
    "OSC": "Waveform measurement for the power electronics laboratory class.",
    "PWR": "Bench supply and meter checkout for the circuits practicum.",
    "MIC": "Specimen observation for the general biology laboratory.",
    "AVR": "Classroom presentation for a college research colloquium.",
    "ROB": "Prototype build for the embedded systems design course.",
    "CMP": "Loaner laptop for an on-campus programming examination.",
    "NET": "Cabling exercise in the network operations laboratory.",
    "CHM": "Sample preparation for the quantitative chemistry experiment.",
    "MEC": "Dimensional inspection of a machine shop plate.",
    "SRV": "Field traverse exercise at the engineering quadrangle.",
    "MED": "Return demonstration for the fundamentals of nursing skills class.",
}

RETIRE_REASONS = [
    "Failed annual calibration and recommended for disposal by the property committee.",
    "Beyond economic repair after a power-surge incident. Replacement unit is already on the ledger.",
    "Written off during the 2025 physical inventory. Custodian report is on file.",
]


def seed_volume_equipment(*, admin, target=250, stdout=None) -> dict:
    rng = random.Random(20261130)
    locations = _ensure_locations()
    categories = _ensure_categories()
    custodians = _ensure_custodians(locations)
    created_assets = _ensure_assets(
        rng, admin, locations, categories, custodians, target=target, stdout=stdout
    )
    borrowers = _ensure_borrowers(rng)
    transactions = _ensure_transactions(rng, borrowers, custodians, stdout=stdout)
    summary = {
        "assets_created": created_assets,
        "assets_total": Equipment.objects.filter(asset_code__regex=r"^EQP-[A-Z]+-1[0-9]{2}$").count(),
        "transactions": transactions,
    }
    if stdout:
        stdout.write(
            "Volume inventory: "
            f"{summary['assets_total']} tagged assets in the 1xx series "
            f"({created_assets} new), {transactions} new custody records."
        )
    return summary


def _ensure_locations():
    locations = {}
    for code, name, building, room, kind in LOCATIONS:
        loc, _ = Location.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "building": building,
                "room_number": room,
                "location_type": kind,
                "description": f"{name}, {building}, {room}. Used for issued laboratory and office property.",
            },
        )
        locations[code] = loc
    for code in ["ECE-101", "PHY-204", "BIO-302", "AVO-110", "CSE-405"]:
        locations[code] = Location.objects.get(code=code)
    return locations


def _ensure_categories():
    categories = {cat.code: cat for cat in Category.objects.all()}
    for code, name, description in CATEGORIES:
        cat, _ = Category.objects.get_or_create(
            code=code,
            defaults={"name": name, "description": description},
        )
        categories[code] = cat
    return categories


def _ensure_custodians(locations):
    from accounts.models import User

    password_hash = make_password("Custodian@123")
    custodians = {
        user.username: user
        for user in User.objects.filter(username__in=["custodian_eng", "custodian_sci"])
    }
    for username, first, last, uid, department, phone, codes in CUSTODIANS:
        user = User.objects.filter(username=username).first()
        if user is None:
            user = User(
                username=username,
                first_name=first,
                last_name=last,
                email=f"{username}@university.edu",
                role=User.Role.CUSTODIAN,
                university_id=uid,
                department=department,
                phone_number=phone,
                password=password_hash,
            )
            user.save()
        user.assigned_locations.add(*[locations[code] for code in codes])
        custodians[username] = user
    return custodians


def _ensure_borrowers(rng):
    from accounts.models import User

    password_hash = make_password("Borrower@123")
    people = []
    for index, (first, last, department) in enumerate(BORROWERS, start=1):
        username = f"{VOLUME_PREFIX}{index:02d}"
        user = User.objects.filter(username=username).first()
        if user is None:
            year = rng.choice([2022, 2023, 2024, 2025])
            user = User(
                username=username,
                first_name=first,
                last_name=last,
                email=f"{first}.{last}".lower().replace(" ", "") + f"{index}@university.edu",
                role=User.Role.BORROWER,
                university_id=f"{year}-{14000 + index:05d}",
                department=department,
                phone_number=f"+63-917-4{index:02d}-{rng.randint(1000, 9999)}",
                password=password_hash,
            )
            user.save()
        people.append(user)
    return people


def _ensure_assets(rng, admin, locations, categories, custodians, target, stdout):
    existing_codes = set(
        Equipment.objects.filter(asset_code__startswith="EQP-").values_list("asset_code", flat=True)
    )
    counters = {}
    created = 0
    specs = []
    while len(specs) < target:
        template = TEMPLATES[len(specs) % len(TEMPLATES)]
        specs.append(template)

    for offset, (cat, name, brand, model, cost, qty, accessories) in enumerate(specs, start=1):
        counters[cat] = counters.get(cat, 100) + 1
        asset_code = f"EQP-{cat}-{counters[cat]:03d}"
        if asset_code in existing_codes:
            continue
        loc_code = CATEGORY_LOCATION[cat][(offset // len(TEMPLATES)) % len(CATEGORY_LOCATION[cat])]
        # Spread identical models across the category's rooms instead of stacking unit 1..n in one room.
        loc_code = CATEGORY_LOCATION[cat][offset % len(CATEGORY_LOCATION[cat])]
        location = locations[loc_code]
        custodian = custodians[LOCATION_CUSTODIAN[loc_code]]
        serial = f"SN-{cat}-{2020 + (offset % 7)}-{80000 + offset:05d}"
        unit_no = ((offset - 1) // len(TEMPLATES)) + 1
        condition, active, reason = _condition_for(offset, target)
        acquired = timezone.localdate() - timedelta(days=180 + offset * 4)
        unit_cost = (Decimal(cost) * Decimal(rng.choice(["0.96", "1.00", "1.04", "1.08"]))).quantize(Decimal("0.01"))
        description = (
            f"Property of the university. {brand} {model}, unit {unit_no}, "
            f"accountable to {location.name}. Issued with: {accessories}."
        )
        equipment = Equipment(
            name=f"{name} (Unit {unit_no:02d})",
            asset_code=asset_code,
            serial_number=serial,
            category=categories[cat],
            brand=brand,
            model=model,
            description=description,
            location=location,
            laboratory_or_office=location.name,
            total_quantity=qty,
            available_quantity=qty if active else 0,
            condition=condition,
            status=Equipment.Status.AVAILABLE if active else Equipment.Status.INACTIVE,
            acquisition_date=acquired,
            acquisition_cost=unit_cost,
            registered_by=admin,
            assigned_custodian=custodian,
            is_active=active,
            deactivation_reason=reason,
        )
        if not active:
            equipment.deactivated_by = admin
            equipment.deactivated_at = timezone.now() - timedelta(days=30 + offset)
        equipment.save()
        created += 1
        if stdout and created % 50 == 0:
            stdout.write(f"  tagged {created} equipment records...")
    return created


def _condition_for(offset, target):
    # Last slices are the units a custodian would actually pull from service.
    if offset > target - 8:
        return Equipment.Condition.FAIR, False, RETIRE_REASONS[offset % len(RETIRE_REASONS)]
    if offset > target - 16:
        return Equipment.Condition.DAMAGED, True, ""
    if offset > target - 36:
        return Equipment.Condition.UNDER_MAINTENANCE, True, ""
    if offset > target - 70:
        return Equipment.Condition.FAIR, True, ""
    if offset % 3 == 0:
        return Equipment.Condition.EXCELLENT, True, ""
    return Equipment.Condition.GOOD, True, ""


def _reservable():
    return list(
        Equipment.objects.filter(
            is_active=True,
            asset_code__regex=r"^EQP-[A-Z]+-1[0-9]{2}$",
            condition__in=[Equipment.Condition.EXCELLENT, Equipment.Condition.GOOD, Equipment.Condition.FAIR],
        ).order_by("asset_code")
    )


def _ensure_transactions(rng, borrowers, custodians, stdout):
    if Reservation.objects.filter(borrower__username__startswith=VOLUME_PREFIX).exists():
        if stdout:
            stdout.write("Volume reservations already exist. Custody records left unchanged.")
        return 0

    pool = _reservable()
    if len(pool) < 90:
        if stdout:
            stdout.write("Not enough reservable volume assets yet, so custody records were skipped.")
        return 0

    now = timezone.now()
    made = 0
    # Returned history, then open checkouts, then items still on the shelf with a request.
    returned = pool[0:35]
    active = pool[35:47]
    overdue = pool[47:53]
    pending = pool[53:71]
    ready = pool[71:79]
    rejected = pool[79:85]
    cancelled = pool[85:90]

    for index, equipment in enumerate(returned):
        borrower = borrowers[index % len(borrowers)]
        issued = now - timedelta(days=rng.randint(20, 160))
        expected = issued + timedelta(days=rng.randint(1, 4))
        borrowing = _issue_past(equipment, borrower, custodians, issued, expected, _purpose(equipment))
        damaged = index % 17 == 0
        process_return(
            borrowing_id=borrowing.id,
            custodian=custodians[LOCATION_CUSTODIAN[equipment.location.code]],
            actual_return_at=expected - timedelta(hours=rng.choice([1, 3, 5])),
            condition_on_return=Equipment.Condition.DAMAGED if damaged else equipment.condition,
            damage_reported=damaged,
            damage_notes="Hairline crack on the housing noted at the return counter." if damaged else "",
            return_remarks="Accessories counted against the release checklist." if not damaged else "Set aside for repair.",
        )
        made += 1

    for index, equipment in enumerate(active):
        borrower = borrowers[(index + 3) % len(borrowers)]
        issued = now - timedelta(days=rng.randint(1, 2), hours=rng.randint(1, 6))
        _issue_past(
            equipment,
            borrower,
            custodians,
            issued,
            now + timedelta(days=rng.randint(1, 3)),
            _purpose(equipment),
        )
        made += 1

    for index, equipment in enumerate(overdue):
        borrower = borrowers[(index + 8) % len(borrowers)]
        issued = now - timedelta(days=6)
        _issue_past(
            equipment,
            borrower,
            custodians,
            issued,
            now - timedelta(days=rng.randint(1, 3)),
            _purpose(equipment),
        )
        made += 1

    sync_overdue_transactions()

    for index, equipment in enumerate(pending):
        borrower = borrowers[(index + 1) % len(borrowers)]
        start = now + timedelta(days=rng.randint(1, 4), hours=2)
        create_reservation(
            borrower=borrower,
            equipment_id=equipment.id,
            requested_start=start,
            requested_end=start + timedelta(days=rng.randint(1, 3)),
            purpose=_purpose(equipment),
            quantity=1,
        )
        made += 1

    for index, equipment in enumerate(ready):
        borrower = borrowers[(index + 5) % len(borrowers)]
        start = now + timedelta(hours=rng.randint(3, 20))
        reservation = create_reservation(
            borrower=borrower,
            equipment_id=equipment.id,
            requested_start=start,
            requested_end=start + timedelta(days=2),
            purpose=_purpose(equipment),
            quantity=1,
        )
        approve_reservation(
            reservation_id=reservation.id,
            reviewer=custodians[LOCATION_CUSTODIAN[equipment.location.code]],
            remarks="Checked out on the laboratory counter and tagged ready for pickup.",
            mark_ready=True,
        )
        made += 1

    for index, equipment in enumerate(rejected):
        borrower = borrowers[(index + 11) % len(borrowers)]
        start = now + timedelta(days=6)
        reservation = create_reservation(
            borrower=borrower,
            equipment_id=equipment.id,
            requested_start=start,
            requested_end=start + timedelta(days=4),
            purpose="Personal weekend use outside the campus.",
            quantity=1,
        )
        reject_reservation(
            reservation_id=reservation.id,
            reviewer=custodians[LOCATION_CUSTODIAN[equipment.location.code]],
            remarks="University property may only be released for an approved class, research, or official activity.",
        )
        made += 1

    for index, equipment in enumerate(cancelled):
        borrower = borrowers[(index + 4) % len(borrowers)]
        start = now + timedelta(days=8)
        reservation = create_reservation(
            borrower=borrower,
            equipment_id=equipment.id,
            requested_start=start,
            requested_end=start + timedelta(days=2),
            purpose=_purpose(equipment),
            quantity=1,
        )
        cancel_reservation(
            reservation_id=reservation.id,
            actor=borrower,
            reason="Laboratory schedule was moved, so the reservation is no longer needed.",
        )
        made += 1

    for equipment in pool[:90]:
        sync_equipment_availability_status(equipment)
    return made


def _purpose(equipment) -> str:
    return PURPOSES.get(equipment.category.code, "Academic laboratory use inside the campus.")


def _issue_past(equipment, borrower, custodians, issued, expected, purpose):
    custodian = custodians[LOCATION_CUSTODIAN[equipment.location.code]]
    reservation = Reservation.objects.create(
        borrower=borrower,
        equipment=equipment,
        quantity=1,
        requested_start=issued,
        requested_end=expected,
        purpose=purpose,
        status=Reservation.Status.APPROVED,
        reviewer=custodian,
        reviewed_at=issued - timedelta(hours=4),
        review_remarks="Approved for the stated class or research activity.",
    )
    Reservation.objects.filter(pk=reservation.pk).update(submitted_at=issued - timedelta(hours=6))
    return issue_equipment(
        reservation_id=reservation.id,
        custodian=custodian,
        issued_at=issued,
        expected_return_at=expected,
        condition_before_release=equipment.condition,
        accessories_included=equipment.description.split("Issued with: ", 1)[-1],
        release_remarks="Property sticker and serial number checked before release.",
    )
