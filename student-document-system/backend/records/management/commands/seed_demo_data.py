import io
import shutil
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone
from PIL import Image, ImageDraw
from rest_framework.authtoken.models import Token

from catalog.models import DocumentType
from notifications.models import Notification
from records.models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    RequestHistory,
    RequestRequirementCheck,
    StaffAssignment,
)
from records.workflow import RequestStatus

User = get_user_model()


def _make_sample_pdf(title: str, subtitle: str) -> bytes:
    """Create a valid, readable 1-page PDF document for demo attachments."""
    safe_title = title.replace("(", "[").replace(")", "]")
    safe_sub = subtitle.replace("(", "[").replace(")", "]")
    stream = (
        f"BT /F1 16 Tf 50 740 Td ({safe_title}) Tj "
        f"0 -28 Td /F1 11 Tf ({safe_sub}) Tj "
        f"0 -22 Td (Project 5 Demo Attachment - Fictional Sample Record Only) Tj ET"
    ).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream endobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def _make_sample_id_png(holder_name: str, id_number: str, note: str, *, blurry: bool = False) -> bytes:
    """Create a synthetic student/applicant ID card PNG for demo attachments."""
    bg = (244, 240, 232) if not blurry else (225, 220, 212)
    img = Image.new("RGB", (640, 380), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (640, 74)], fill=(16, 51, 36))
    draw.rectangle([(18, 18), (622, 362)], outline=(197, 164, 103), width=3)
    draw.text((34, 26), "DEMO UNIVERSITY - SAMPLE STUDENT ID CARD", fill=(255, 255, 255))
    draw.rectangle([(36, 100), (176, 250)], fill=(228, 235, 221), outline=(16, 51, 36), width=2)
    draw.text((66, 165), "PHOTO", fill=(16, 51, 36))
    draw.text((200, 110), f"Name: {holder_name}", fill=(20, 34, 27))
    draw.text((200, 145), f"ID Number: {id_number}", fill=(20, 34, 27))
    draw.text((200, 180), f"Note: {note}", fill=(95, 88, 74))
    draw.text((36, 295), "FICTIONAL SAMPLE ATTACHMENT FOR SYSTEM DEMONSTRATION ONLY", fill=(122, 84, 16))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class Command(BaseCommand):
    help = "Populate safe, consistent demo accounts, sample document requests, and sample attachments."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Remove existing requests, non-demo accounts, and sample attachments before seeding.",
        )
        parser.add_argument(
            "--append-volume",
            action="store_true",
            help="Keep current records and add the 250-request registrar cohort if it is not there yet.",
        )
        parser.add_argument(
            "--volume",
            type=int,
            default=250,
            help="How many cohort document requests to add (default 250).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["append_volume"]:
            self._append_volume(options["volume"])
            return

        reset = options["reset"]
        if not reset and DocumentRequest.objects.exists():
            raise CommandError(
                "Document requests already exist. Pass --reset to replace current data with clean demo records."
            )

        call_command("seed_catalog", stdout=self.stdout)

        if reset:
            attachments_dir = Path(settings.MEDIA_ROOT) / "attachments"
            if attachments_dir.exists():
                for child in sorted(attachments_dir.rglob("*"), reverse=True):
                    try:
                        if child.is_file() or child.is_symlink():
                            child.unlink(missing_ok=True)
                        elif child.is_dir():
                            child.rmdir()
                    except OSError:
                        pass
                shutil.rmtree(attachments_dir, ignore_errors=True)
            attachments_dir.mkdir(parents=True, exist_ok=True)

            # Reset PostgreSQL tables and sequences in one statement so no deferred FK triggers collide.
            with connection.cursor() as cursor:
                cursor.execute(
                    "TRUNCATE TABLE "
                    "notifications_notification, "
                    "records_releaserecord, "
                    "records_requestrequirementcheck, "
                    "records_staffassignment, "
                    "records_requesthistory, "
                    "records_requestattachment, "
                    "records_documentrequest, "
                    "authtoken_token, "
                    "accounts_profile, "
                    "accounts_user "
                    "RESTART IDENTITY CASCADE;"
                )

        admin = User.objects.create_superuser(
            username="admin",
            email="admin@records.demo.local",
            password="AdminPass123",
            first_name="Elena",
            last_name="Navarro",
        )
        admin.profile.employee_id = "ADM-2026-001"
        admin.profile.contact_number = "09170000001"
        admin.profile.save()

        staff1 = User.objects.create_user(
            username="records_clerk1",
            email="marco.santos@records.demo.local",
            password="StaffPass123",
            first_name="Marco",
            last_name="Santos",
            role=User.Role.STAFF,
        )
        staff1.profile.employee_id = "EMP-2026-001"
        staff1.profile.contact_number = "09170000101"
        staff1.profile.save()

        staff2 = User.objects.create_user(
            username="records_clerk2",
            email="clarisse.mendoza@records.demo.local",
            password="StaffPass123",
            first_name="Clarisse",
            last_name="Mendoza",
            role=User.Role.STAFF,
        )
        staff2.profile.employee_id = "EMP-2026-002"
        staff2.profile.contact_number = "09170000102"
        staff2.profile.save()

        student1 = User.objects.create_user(
            username="student_demo1",
            email="liam.villanueva@student.demo.local",
            password="StudentPass123",
            first_name="Liam",
            last_name="Villanueva",
            role=User.Role.STUDENT,
        )
        student1.profile.middle_name = "Gabriel"
        student1.profile.student_number = "2026-00101"
        student1.profile.course = "BS Information Technology"
        student1.profile.year_level = "3rd_year"
        student1.profile.contact_number = "09170000201"
        student1.profile.address = "120 Sampaguita St., Demo City"
        student1.profile.save()

        student2 = User.objects.create_user(
            username="student_demo2",
            email="camille.bautista@student.demo.local",
            password="StudentPass123",
            first_name="Camille",
            last_name="Bautista",
            role=User.Role.STUDENT,
        )
        student2.profile.middle_name = "Joy"
        student2.profile.student_number = "2026-00102"
        student2.profile.course = "BS Computer Science"
        student2.profile.year_level = "4th_year"
        student2.profile.contact_number = "09170000202"
        student2.profile.address = "45 Narra Ave., Demo City"
        student2.profile.save()

        student3 = User.objects.create_user(
            username="student_demo3",
            email="rafael.soriano@student.demo.local",
            password="StudentPass123",
            first_name="Rafael",
            last_name="Soriano",
            role=User.Role.STUDENT,
        )
        student3.profile.middle_name = "Miguel"
        student3.profile.student_number = "2022-00418"
        student3.profile.course = "BS Accountancy"
        student3.profile.year_level = "graduate"
        student3.profile.contact_number = "09170000203"
        student3.profile.address = "88 Acacia Rd., Demo City"
        student3.profile.save()

        coe = DocumentType.objects.get(code="coe")
        cog = DocumentType.objects.get(code="cog")
        tor = DocumentType.objects.get(code="tor")

        coe_req_id = coe.requirements.get(display_order=1)
        cog_req_id = cog.requirements.get(display_order=1)
        tor_req_id = tor.requirements.get(display_order=1)
        tor_req_clr = tor.requirements.get(display_order=2)

        now = timezone.now()

        def attach_png(req_obj, requirement, filename, holder, id_no, note, *, blurry=False):
            raw = _make_sample_id_png(holder, id_no, note, blurry=blurry)
            return RequestAttachment.objects.create(
                request=req_obj,
                requirement=requirement,
                file=ContentFile(raw, name=filename),
                original_name=filename,
                file_size=len(raw),
            )

        def attach_pdf(req_obj, requirement, filename, title, subtitle):
            raw = _make_sample_pdf(title, subtitle)
            return RequestAttachment.objects.create(
                request=req_obj,
                requirement=requirement,
                file=ContentFile(raw, name=filename),
                original_name=filename,
                file_size=len(raw),
            )

        # 1. REQ-2026-00001 — COE Released (completed end-to-end)
        r1 = DocumentRequest.create_for_student(
            student=student1,
            document_type=coe,
            copies=2,
            purpose="Scholarship renewal for AY 2026-2027",
        )
        attach_png(
            r1,
            coe_req_id,
            "sample_school_id_villanueva.png",
            "Liam Gabriel Villanueva",
            "2026-00101",
            "BSIT 3rd Year",
        )
        r1.assign_to(staff=staff1, assigned_by=admin, notes="Assigned to Window 2 clerk.")
        r1.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff1, notes="Verification started.")
        r1.set_requirement_check(requirement=coe_req_id, is_complete=True, user=staff1)
        r1.transition(new_status=RequestStatus.FOR_PROCESSING, user=staff1, notes="Requirements verified.")
        r1.transition(
            new_status=RequestStatus.READY_FOR_RELEASE,
            user=staff1,
            notes="Window 2 · Bring valid school ID",
        )
        r1.record_release(
            staff=staff1,
            recipient_name="Liam Gabriel Villanueva",
            delivery_method=ReleaseRecord.DeliveryMethod.CAMPUS_PICKUP,
            notes="Claimed in person with school ID presented.",
        )
        DocumentRequest.objects.filter(pk=r1.pk).update(
            submitted_at=now - timedelta(hours=32),
            verified_at=now - timedelta(hours=28),
            processed_at=now - timedelta(hours=24),
            ready_at=now - timedelta(hours=8),
            released_at=now - timedelta(hours=4),
        )

        # 2. REQ-2026-00002 — COG Ready for Release (for live release demo)
        r2 = DocumentRequest.create_for_student(
            student=student2,
            document_type=cog,
            copies=1,
            purpose="Dean's List evaluation for 1st Semester 2025-2026",
        )
        attach_pdf(
            r2,
            cog_req_id,
            "sample_school_id_bautista.pdf",
            "Sample School ID - Camille Joy Bautista",
            "Student No: 2026-00102 | Program: BS Computer Science",
        )
        r2.assign_to(staff=staff1, assigned_by=admin, notes="Route to Window 2.")
        r2.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff1, notes="Verification started.")
        r2.set_requirement_check(requirement=cog_req_id, is_complete=True, user=staff1)
        r2.transition(new_status=RequestStatus.FOR_PROCESSING, user=staff1, notes="Grades request approved.")
        r2.transition(
            new_status=RequestStatus.READY_FOR_RELEASE,
            user=staff1,
            notes="Records Office Window 2 · Bring valid school ID",
        )
        DocumentRequest.objects.filter(pk=r2.pk).update(
            submitted_at=now - timedelta(hours=20),
            verified_at=now - timedelta(hours=16),
            processed_at=now - timedelta(hours=12),
            ready_at=now - timedelta(hours=2),
        )

        # 3. REQ-2026-00003 — TOR For Processing (for live Mark Ready demo)
        r3 = DocumentRequest.create_for_student(
            student=student3,
            document_type=tor,
            copies=2,
            purpose="Board examination and employment application",
        )
        attach_pdf(
            r3,
            tor_req_id,
            "sample_gov_id_soriano.pdf",
            "Sample Government ID - Rafael Miguel Soriano",
            "Student No: 2022-00418 | Graduate - BS Accountancy",
        )
        attach_pdf(
            r3,
            tor_req_clr,
            "sample_clearance_soriano.pdf",
            "Sample Academic Clearance - Rafael Miguel Soriano",
            "Cleared by Library, Accounting, and Registrar Office",
        )
        r3.assign_to(staff=staff2, assigned_by=admin, notes="TOR processing clerk.")
        r3.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff2, notes="Verification started.")
        r3.set_requirement_check(requirement=tor_req_id, is_complete=True, user=staff2)
        r3.set_requirement_check(requirement=tor_req_clr, is_complete=True, user=staff2)
        r3.transition(
            new_status=RequestStatus.FOR_PROCESSING,
            user=staff2,
            notes="Requirements verified. Endorsed to Registrar for official printing.",
        )

        # 4. REQ-2026-00004 — COG Returned for Student Corrections (for live re-upload + resubmit demo)
        r4 = DocumentRequest.create_for_student(
            student=student1,
            document_type=cog,
            copies=1,
            purpose="Internship prerequisite grade verification",
        )
        attach_png(
            r4,
            cog_req_id,
            "sample_cropped_id_villanueva.png",
            "Liam G. Villanueva (Cropped Sample)",
            "2026-00101",
            "Needs clearer full-frame upload",
            blurry=True,
        )
        r4.assign_to(staff=staff1, assigned_by=admin, notes="Verify COG requirements.")
        r4.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff1, notes="Verification started.")
        r4.set_requirement_check(
            requirement=cog_req_id,
            is_complete=False,
            user=staff1,
            remarks="Uploaded ID image is cropped. Please upload a clear full-frame photo or PDF.",
        )
        r4.return_for_correction(
            user=staff1,
            notes="Uploaded ID image is cropped. Please upload a clear full-frame photo or PDF.",
        )

        # 5. REQ-2026-00005 — TOR Under Verification (for live requirement check + accept demo)
        r5 = DocumentRequest.create_for_student(
            student=student2,
            document_type=tor,
            copies=1,
            purpose="Graduate school admission requirement",
        )
        attach_png(
            r5,
            tor_req_id,
            "sample_school_id_bautista.png",
            "Camille Joy Bautista",
            "2026-00102",
            "BSCS 4th Year",
        )
        attach_pdf(
            r5,
            tor_req_clr,
            "sample_clearance_bautista.pdf",
            "Sample Clearance Form - Camille Joy Bautista",
            "Student No: 2026-00102 | Department Endorsement Included",
        )
        r5.assign_to(staff=staff2, assigned_by=admin, notes="Verify TOR attachments.")
        r5.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff2, notes="Verification started.")

        # 6. REQ-2026-00006 — TOR Submitted (unassigned, for live Admin triage/assign demo)
        r6 = DocumentRequest.create_for_student(
            student=student1,
            document_type=tor,
            copies=1,
            purpose="Local scholarship evaluation",
        )
        attach_png(
            r6,
            tor_req_id,
            "sample_id_villanueva_tor.png",
            "Liam Gabriel Villanueva",
            "2026-00101",
            "BSIT 3rd Year",
        )
        attach_pdf(
            r6,
            tor_req_clr,
            "sample_clearance_villanueva.pdf",
            "Sample Clearance - Liam Gabriel Villanueva",
            "Student No: 2026-00101 | Clearance Verified",
        )

        # 7. REQ-2026-00007 — COE Rejected (demonstrates closed rejected request)
        r7 = DocumentRequest.create_for_student(
            student=student3,
            document_type=coe,
            copies=1,
            purpose="Bank account proof of current enrollment",
        )
        attach_pdf(
            r7,
            coe_req_id,
            "sample_alumni_id_soriano.pdf",
            "Sample Alumni ID - Rafael Miguel Soriano",
            "Student No: 2022-00418 | Status: Graduate",
        )
        r7.assign_to(staff=staff1, assigned_by=admin, notes="Check enrollment eligibility.")
        r7.transition(new_status=RequestStatus.UNDER_VERIFICATION, user=staff1, notes="Verification started.")
        r7.set_requirement_check(
            requirement=coe_req_id,
            is_complete=False,
            user=staff1,
            remarks="Applicant is a graduate and no longer currently enrolled.",
        )
        r7.transition(
            new_status=RequestStatus.REJECTED,
            user=staff1,
            notes=(
                "COE is only issued to currently enrolled students. "
                "Please request a Transcript of Records instead."
            ),
        )

        from records.volume_seed import seed_volume_requests

        added = seed_volume_requests(
            admin=admin,
            staff_members=[staff1, staff2],
            target=options["volume"],
            stdout=self.stdout,
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Seeded 6 demo users (1 admin, 2 staff, 3 students), "
                "7 representative document requests (COE, COG, TOR), "
                f"plus {added} cohort requests, "
                "attachments, checks, history, release records, and notifications."
            )
        )

    def _append_volume(self, target):
        from records.volume_seed import seed_volume_requests

        call_command("seed_catalog", stdout=self.stdout)
        try:
            admin = User.objects.get(username="admin")
            staff1 = User.objects.get(username="records_clerk1")
            staff2 = User.objects.get(username="records_clerk2")
        except User.DoesNotExist as exc:
            raise CommandError(
                "Demo office accounts are missing. Run seed_demo_data --reset before adding the cohort."
            ) from exc
        added = seed_volume_requests(
            admin=admin,
            staff_members=[staff1, staff2],
            target=target,
            stdout=self.stdout,
        )
        self.stdout.write(self.style.SUCCESS(f"Cohort load finished. New requests: {added}."))
