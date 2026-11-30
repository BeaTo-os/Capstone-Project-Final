from django.db import models


class DocumentType(models.Model):
    """An academic document students can request, such as a transcript."""

    code = models.SlugField(
        max_length=50,
        unique=True,
        help_text="Short unique code used in the database and API, for example tor.",
    )
    name = models.CharField(max_length=150)
    description = models.TextField()
    guidelines = models.TextField(
        help_text="Instructions shown to students before they submit a request.",
    )
    processing_days = models.PositiveSmallIntegerField(
        default=3,
        help_text="Typical number of working days before the document is ready.",
    )
    fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Leave 0 if the document is free of charge.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive types stay in history but cannot be requested.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class DocumentRequirement(models.Model):
    """A file or instruction that must be completed for one document type."""

    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.CASCADE,
        related_name="requirements",
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    is_mandatory = models.BooleanField(default=True)
    allowed_extensions = models.CharField(
        max_length=100,
        default="pdf,jpg,jpeg,png",
        help_text="Comma-separated extensions without dots, for example pdf,jpg,png.",
    )
    max_file_size_mb = models.PositiveSmallIntegerField(default=5)
    display_order = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["document_type", "display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["document_type", "name"],
                name="unique_requirement_per_document_type",
            ),
        ]

    def __str__(self):
        return f"{self.document_type.name}: {self.name}"

    def extension_list(self):
        return [item.strip().lower() for item in self.allowed_extensions.split(",") if item.strip()]
