"""Two hundred fifty registrar-style document requests for the Project 5 demo database.

The seven scripted requests (REQ-…-00001 through 00007) stay in place. This module
adds a separate cohort of students and a full mix of open and closed requests.
"""

from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.utils import timezone

from catalog.models import DocumentType
from records.models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    RequestHistory,
    StaffAssignment,
)
from records.workflow import RequestStatus

COHORT_PREFIX = "reg"

FIRST_NAMES = [
    "Adrian", "Aira", "Althea", "Andrei", "Angelo", "Bea", "Bianca", "Brent",
    "Camille", "Carlo", "Catherine", "Celine", "Christian", "Danica", "Darius",
    "Diego", "Dominic", "Elaine", "Emmanuel", "Erica", "Eunice", "Faith", "Felix",
    "Francis", "Gabriel", "Gia", "Grace", "Hannah", "Harold", "Hector", "Ina",
    "Isabel", "Ivy", "Jayson", "Jenny", "Jerome", "John Paul", "Jomar", "Joshua",
    "Katrina", "Kenneth", "Kim", "Kristine", "Lance", "Louise", "Maria", "Mark",
    "Michelle", "Mikaela", "Nathan", "Nicole", "Olive", "Paolo", "Patricia",
    "Patrick", "Queenie", "Rafael", "Renzo", "Rochelle", "Ryan", "Samantha",
    "Shiela", "Theo", "Tristan", "Valerie", "Victor", "Vincent", "Wendy",
    "Xander", "Yna", "Ysabel", "Zion",
]

LAST_NAMES = [
    "Abad", "Aguirre", "Aquino", "Bautista", "Bello", "Bernardo", "Cabrera",
    "Castillo", "Corpuz", "Cruz", "Dela Cruz", "De Leon", "Dizon", "Domingo",
    "Estrada", "Evangelista", "Fernandez", "Ferrer", "Flores", "Francisco",
    "Garcia", "Gomez", "Gonzales", "Gutierrez", "Hernandez", "Herrera", "Ignacio",
    "Ilagan", "Jimenez", "Lim", "Magno", "Mendoza", "Mercado", "Natividad",
    "Navarro", "Ocampo", "Padilla", "Pascual", "Quinto", "Ramos", "Reyes",
    "Rivera", "Salazar", "Santos", "Soriano", "Tan", "Torres", "Uy", "Valdez",
    "Villanueva", "Yap",
]

COURSES = [
    ("BS Information Technology", False),
    ("BS Computer Science", False),
    ("BS Computer Engineering", True),
    ("BS Civil Engineering", True),
    ("BS Electronics Engineering", True),
    ("BS Accountancy", False),
    ("BS Nursing", False),
    ("Bachelor of Secondary Education", False),
    ("BS Hospitality Management", False),
    ("BS Psychology", False),
    ("BS Biology", False),
    ("BS Business Administration", False),
]

ADDRESSES = [
    "Blk 4 Lot 12, Villa San Lorenzo, Brgy. San Isidro, Santa Rosa, Laguna",
    "18 Mabini St., Brgy. Poblacion, Lipa City, Batangas",
    "Unit 702, Cedar Residences, Brgy. Addition Hills, Mandaluyong",
    "55 Katipunan Ave., Brgy. Loyola Heights, Quezon City",
    "Brgy. Talomo, Davao City, near the public market",
    "27 Rizal St., Brgy. San Nicolas, Cebu City",
    "Lot 9, Camella Homes, Brgy. Molino III, Bacoor, Cavite",
    "143 Session Road Ext., Baguio City, Benguet",
    "8 Gomez St., Brgy. San Jose, Iloilo City",
    "Brgy. Carmen, Cagayan de Oro City, Misamis Oriental",
    "22 Burgos St., Brgy. Santo Rosario, Angeles City, Pampanga",
    "Phase 2 Block 7, Brgy. Greater Lagro, Quezon City",
    "91 J.P. Rizal St., Brgy. Poblacion, Biñan, Laguna",
    "3rd Floor, family apartment, Brgy. Guadalupe Nuevo, Makati",
    "Sitio Maligaya, Brgy. San Rafael, Tarlac City",
]

PURPOSES = {
    "coe": [
        "CHED Tertiary Education Subsidy enrollment certification for {term}",
        "Proof of enrollment for a local government scholarship in {city}",
        "Bank account opening that requires a current certificate of enrollment",
        "On-the-job training endorsement for {course}",
        "Dormitory contract renewal requiring proof of enrollment for {term}",
        "PhilHealth dependent update using the current enrollment certificate",
        "Internship requirement of the partner company for {term}",
    ],
    "cog": [
        "Dean's List evaluation for {term}",
        "DOST scholarship grade submission for {term}",
        "Shifting application from {course} to another program",
        "Honor society application for the college student council",
        "Prerequisite check before enrolling in the practicum course",
        "Grade certification requested by the college scholarship committee",
        "Transfer credential evaluation for a state university application",
    ],
    "tor": [
        "Licensure examination application ({board})",
        "Employment requirement for a government plantilla position",
        "Graduate school admission at a Metro Manila university",
        "Evaluation of transfer credits for {course}",
        "Board of Nursing application documents for a {year} graduate",
        "Company background check for a first job after graduation",
        "Personal copy for migration document compilation",
        "Professional Regulation Commission authentication request",
    ],
}

BOARDS = [
    "Civil Engineering", "Nursing", "Accountancy", "Psychology",
    "Secondary Education", "Electronics Engineering",
]
TERMS = ["1st Semester AY 2026-2027", "2nd Semester AY 2025-2026", "Midyear 2026"]
CITIES = ["Quezon City", "Manila", "Santa Rosa", "Cebu City", "Davao City", "Baguio City"]

CORRECTION_NOTES = [
    "The school ID photo is cropped and the student number is unreadable. Please upload a clear full-frame copy.",
    "The clearance form has no library sign-off. Please upload the completed clearance.",
    "The uploaded file is a screenshot of a chat image. Please upload the original PDF or a flat photo of the ID.",
    "The name on the ID does not match the spelling on the student record. Please upload a corrected copy.",
]

REJECTION_NOTES = [
    "Certificate of Enrollment is issued only to students who are officially enrolled this term.",
    "The clearance still shows an unpaid library accountability. Please settle it and file a new request.",
    "The authorization letter is unsigned, so the office cannot release another person's academic record.",
    "The attached ID has expired and cannot be used to verify the requester.",
    "The request was filed under a student number that does not match the registrar's ledger.",
]

EXTRA_STAFF = [
    ("records_clerk3", "Paolo", "Ramos", "EMP-2026-003", "09171234003"),
    ("records_clerk4", "Andrea", "Flores", "EMP-2026-004", "09171234004"),
]

# Released, ready, processing, verification, unassigned, returned, rejected.
BUCKETS = (
    ["released"] * 110
    + ["ready"] * 35
    + ["processing"] * 30
    + ["verification"] * 25
    + ["submitted"] * 20
    + ["correction"] * 15
    + ["rejected"] * 15
)


def _cohort_request_count() -> int:
    return DocumentRequest.objects.filter(student__username__startswith=COHORT_PREFIX).count()


def seed_volume_requests(*, admin, staff_members, target=250, stdout=None) -> int:
    """Create ``target`` document requests for the registrar cohort. Returns how many were added."""
    from records.management.commands.seed_demo_data import _make_sample_pdf

    already = _cohort_request_count()
    if already >= target:
        if stdout:
            stdout.write(f"Registrar cohort already has {already} requests. Nothing added.")
        return 0

    password_hash = make_password("StudentPass123")
    staff_password = make_password("StaffPass123")
    rng_seed = 20261130
    import random

    rng = random.Random(rng_seed)
    students = _ensure_students(rng, password_hash, count=80)
    staff = list(staff_members) + _ensure_extra_staff(staff_password)
    types = {
        "coe": DocumentType.objects.get(code="coe"),
        "cog": DocumentType.objects.get(code="cog"),
        "tor": DocumentType.objects.get(code="tor"),
    }
    requirements = {code: list(doc.requirements.order_by("display_order")) for code, doc in types.items()}

    need = target - already
    buckets = BUCKETS[:need]
    rng.shuffle(buckets)
    added = 0
    for index, bucket in enumerate(buckets):
        student = students[(already + index) % len(students)]
        code = _pick_document(rng, student)
        doc = types[code]
        copies = 1 if rng.random() < 0.74 else 2 if rng.random() < 0.85 else 3
        purpose = _purpose(rng, code, student)
        request = DocumentRequest.create_for_student(
            student=student,
            document_type=doc,
            copies=copies,
            purpose=purpose,
        )
        for requirement in requirements[code]:
            title = f"{requirement.name} - {student.get_full_name()}"
            subtitle = f"Student No. {student.profile.student_number} | {student.profile.course}"
            raw = _make_sample_pdf(title, subtitle)
            filename = f"{requirement.name.lower().replace(' ', '_')}_{student.profile.student_number}.pdf"
            RequestAttachment.objects.create(
                request=request,
                requirement=requirement,
                file=ContentFile(raw, name=filename),
                original_name=filename,
                file_size=len(raw),
            )

        if bucket != "submitted":
            clerk = staff[(already + index) % len(staff)]
            window = ["Window 1", "Window 2", "Window 3", "Window 4"][staff.index(clerk)]
            request.assign_to(
                staff=clerk,
                assigned_by=admin,
                notes=f"Routed to {window} for {doc.name}.",
            )
            request.transition(
                new_status=RequestStatus.UNDER_VERIFICATION,
                user=clerk,
                notes="Verification started. Attachments opened against the student ledger.",
            )
            if bucket == "correction":
                note = CORRECTION_NOTES[index % len(CORRECTION_NOTES)]
                request.set_requirement_check(
                    requirement=requirements[code][0],
                    is_complete=False,
                    user=clerk,
                    remarks=note,
                )
                request.return_for_correction(user=clerk, notes=note)
            elif bucket == "rejected":
                reason = REJECTION_NOTES[(index % (len(REJECTION_NOTES) - 1)) + 1]
                if code == "coe":
                    reason = REJECTION_NOTES[0]
                request.set_requirement_check(
                    requirement=requirements[code][0],
                    is_complete=False,
                    user=clerk,
                    remarks=reason,
                )
                request.transition(new_status=RequestStatus.REJECTED, user=clerk, notes=reason)
            else:
                for requirement in requirements[code]:
                    request.set_requirement_check(
                        requirement=requirement,
                        is_complete=True,
                        user=clerk,
                    )
                if bucket != "verification":
                    request.transition(
                        new_status=RequestStatus.FOR_PROCESSING,
                        user=clerk,
                        notes="Requirements complete. Endorsed for printing.",
                    )
                    if bucket != "processing":
                        request.transition(
                            new_status=RequestStatus.READY_FOR_RELEASE,
                            user=clerk,
                            notes=f"Records Office {window}. Bring a valid school or government ID.",
                        )
                        if bucket == "released":
                            _release(rng, request, clerk, student)

        _backdate(rng, request, bucket)
        added += 1
        if stdout and added % 50 == 0:
            stdout.write(f"  created {added} of {need} registrar requests...")

    if stdout:
        stdout.write(f"Added {added} document requests for {len(students)} cohort students.")
    return added


def _ensure_students(rng, password_hash, count):
    from accounts.models import User

    existing = list(
        User.objects.filter(username__startswith=COHORT_PREFIX, role=User.Role.STUDENT).order_by("username")
    )
    if len(existing) >= count:
        return existing[:count]

    used_names = {(user.first_name, user.last_name) for user in existing}
    created = []
    guard = 0
    while len(existing) + len(created) < count and guard < 5000:
        guard += 1
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        if (first, last) in used_names:
            continue
        used_names.add((first, last))
        middle = rng.choice(LAST_NAMES)
        if middle == last:
            middle = "Santos"
        course, is_engineering = rng.choice(COURSES)
        year = rng.choice(
            ["1st_year", "2nd_year", "3rd_year", "4th_year", "4th_year", "graduate", "graduate"]
        )
        if year == "5th_year" or (year == "4th_year" and is_engineering and rng.random() < 0.25):
            year = "5th_year" if is_engineering else "4th_year"
        if not is_engineering and year == "5th_year":
            year = "4th_year"
        cohort_year = {
            "1st_year": 2026,
            "2nd_year": 2025,
            "3rd_year": 2024,
            "4th_year": 2023,
            "5th_year": 2022,
            "graduate": rng.choice([2019, 2020, 2021, 2022]),
        }[year]
        sequence = 11001 + len(existing) + len(created)
        student_number = f"{cohort_year}-{sequence:05d}"
        username = f"{COHORT_PREFIX}{cohort_year}{sequence}"
        user = User(
            username=username,
            email=f"{username}@student.demo.local",
            first_name=first,
            last_name=last,
            role=User.Role.STUDENT,
            password=password_hash,
        )
        user.save()
        profile = user.profile
        profile.middle_name = middle
        profile.student_number = student_number
        profile.course = course
        profile.year_level = year
        profile.contact_number = f"09{rng.randint(17, 99)}{rng.randint(1000000, 9999999)}"
        profile.address = rng.choice(ADDRESSES)
        profile.save()
        created.append(user)
    return existing + created


def _ensure_extra_staff(password_hash):
    from accounts.models import User

    staff = []
    for username, first, last, employee_id, phone in EXTRA_STAFF:
        user = User.objects.filter(username=username).first()
        if user is None:
            user = User(
                username=username,
                email=f"{username}@records.demo.local",
                first_name=first,
                last_name=last,
                role=User.Role.STAFF,
                password=password_hash,
            )
            user.save()
            user.profile.employee_id = employee_id
            user.profile.contact_number = phone
            user.profile.save()
        staff.append(user)
    return staff


def _pick_document(rng, student) -> str:
    if student.profile.year_level == "graduate":
        return "tor" if rng.random() < 0.72 else "cog"
    roll = rng.random()
    if roll < 0.40:
        return "coe"
    if roll < 0.72:
        return "cog"
    return "tor"


def _purpose(rng, code, student) -> str:
    template = rng.choice(PURPOSES[code])
    return template.format(
        term=rng.choice(TERMS),
        city=rng.choice(CITIES),
        course=student.profile.course,
        board=rng.choice(BOARDS),
        year=student.profile.student_number.split("-", 1)[0],
    )


def _release(rng, request, clerk, student):
    roll = rng.random()
    if roll < 0.72:
        method = ReleaseRecord.DeliveryMethod.CAMPUS_PICKUP
        recipient = student.get_full_name()
        notes = "Claimed at the records window. School ID matched the request."
    elif roll < 0.90:
        method = ReleaseRecord.DeliveryMethod.AUTHORIZED_REPRESENTATIVE
        recipient = f"{rng.choice(FIRST_NAMES)} {student.last_name}"
        notes = "Released to an authorized representative with a signed letter and a valid ID."
    else:
        method = ReleaseRecord.DeliveryMethod.COURIER
        recipient = student.get_full_name()
        notes = "Packed for LBC campus dispatch. Air waybill filed with the release log."
    request.record_release(
        staff=clerk,
        recipient_name=recipient,
        delivery_method=method,
        notes=notes,
    )


def _backdate(rng, request, bucket):
    now = timezone.now()
    if bucket == "released":
        start = now - timedelta(days=rng.randint(12, 210), hours=rng.randint(0, 8))
    elif bucket == "rejected":
        start = now - timedelta(days=rng.randint(4, 120), hours=rng.randint(0, 6))
    elif bucket == "ready":
        start = now - timedelta(days=rng.randint(4, 14), hours=rng.randint(1, 6))
    elif bucket == "processing":
        start = now - timedelta(days=rng.randint(2, 9), hours=rng.randint(1, 5))
    elif bucket == "verification":
        start = now - timedelta(days=rng.randint(1, 4), hours=rng.randint(1, 8))
    elif bucket == "correction":
        start = now - timedelta(days=rng.randint(2, 11), hours=rng.randint(1, 5))
    else:
        start = now - timedelta(hours=rng.randint(3, 70))

    # Keep submissions on a weekday office hour in local time.
    start = timezone.localtime(start)
    while start.weekday() >= 5:
        start -= timedelta(days=1)
    start = start.replace(hour=rng.randint(8, 16), minute=rng.choice([0, 10, 15, 30, 40, 45]), second=0, microsecond=0)
    if start >= now:
        start = now - timedelta(hours=6)

    rows = list(RequestHistory.objects.filter(request=request).order_by("id"))
    if not rows:
        return
    step_hours = max(4, min(36, int((now - start).total_seconds() // 3600 // max(len(rows), 1))))
    cursor = start
    for row in rows:
        RequestHistory.objects.filter(pk=row.pk).update(created_at=cursor)
        cursor = cursor + timedelta(hours=step_hours)
        if cursor >= now - timedelta(minutes=20):
            cursor = now - timedelta(minutes=30)

    stamped = list(RequestHistory.objects.filter(request=request).order_by("created_at", "id"))
    times = {}
    for row in stamped:
        times.setdefault(row.to_status, row.created_at)
    last = stamped[-1].created_at
    DocumentRequest.objects.filter(pk=request.pk).update(
        submitted_at=times.get(RequestStatus.SUBMITTED, start),
        verified_at=times.get(RequestStatus.UNDER_VERIFICATION),
        processed_at=times.get(RequestStatus.FOR_PROCESSING),
        ready_at=times.get(RequestStatus.READY_FOR_RELEASE),
        released_at=times.get(RequestStatus.RELEASED),
        rejected_at=times.get(RequestStatus.REJECTED),
        updated_at=last,
    )
    StaffAssignment.objects.filter(request=request).update(assigned_at=start + timedelta(hours=2))
    if RequestStatus.RELEASED in times:
        ReleaseRecord.objects.filter(request=request).update(released_at=times[RequestStatus.RELEASED])
