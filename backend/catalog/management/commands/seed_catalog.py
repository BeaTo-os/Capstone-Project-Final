from django.core.management.base import BaseCommand

from catalog.models import DocumentRequirement, DocumentType


CATALOG = [
    {
        "code": "coe",
        "name": "Certificate of Enrollment",
        "description": "Official certificate confirming the student is currently enrolled.",
        "guidelines": (
            "Request this if a school, employer, or agency needs proof of enrollment. "
            "Upload a readable copy of your valid school ID. Allow several working days "
            "for verification and release."
        ),
        "processing_days": 3,
        "requirements": [
            {
                "name": "Valid school ID",
                "description": "Front of your current school ID.",
                "display_order": 1,
            },
        ],
    },
    {
        "code": "cog",
        "name": "Certificate of Grades",
        "description": "Official summary of grades for a requested term or academic year.",
        "guidelines": (
            "State the term or school year in the purpose field. Upload your school ID. "
            "This request is for processing and release only; it does not change grades."
        ),
        "processing_days": 5,
        "requirements": [
            {
                "name": "Valid school ID",
                "description": "Front of your current school ID.",
                "display_order": 1,
            },
        ],
    },
    {
        "code": "tor",
        "name": "Transcript of Records",
        "description": "Official transcript of academic records.",
        "guidelines": (
            "A transcript usually takes longer to process. Upload a valid ID and any "
            "clearance required by the records office. The system tracks the request; "
            "it does not generate or edit the official transcript."
        ),
        "processing_days": 7,
        "requirements": [
            {
                "name": "Valid government or school ID",
                "description": "Readable photo or PDF of a valid ID.",
                "display_order": 1,
            },
            {
                "name": "Clearance or authorization",
                "description": "Upload clearance, authorization letter, or other required proof.",
                "display_order": 2,
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Create the starting academic document catalog if it does not already exist."

    def handle(self, *args, **options):
        created_types = 0
        for item in CATALOG:
            document_type, was_created = DocumentType.objects.get_or_create(
                code=item["code"],
                defaults={
                    "name": item["name"],
                    "description": item["description"],
                    "guidelines": item["guidelines"],
                    "processing_days": item["processing_days"],
                    "is_active": True,
                },
            )
            if was_created:
                created_types += 1
            for requirement in item["requirements"]:
                DocumentRequirement.objects.get_or_create(
                    document_type=document_type,
                    name=requirement["name"],
                    defaults={
                        "description": requirement["description"],
                        "is_mandatory": True,
                        "allowed_extensions": "pdf,jpg,jpeg,png",
                        "max_file_size_mb": 5,
                        "display_order": requirement["display_order"],
                    },
                )
        self.stdout.write(self.style.SUCCESS(f"Catalog ready. New document types: {created_types}."))
