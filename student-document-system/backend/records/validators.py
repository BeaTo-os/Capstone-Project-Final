from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_uploaded_file(uploaded_file, allowed_extensions=None, max_size_mb=None):
    """
    Reject files that are the wrong type or too large.

    This runs on the server, even if the mobile app already checked the file.
    """
    allowed_extensions = [
        ext.lower().lstrip(".")
        for ext in (allowed_extensions or settings.ALLOWED_ATTACHMENT_EXTENSIONS)
    ]
    max_size_mb = max_size_mb or settings.MAX_ATTACHMENT_SIZE_MB
    suffix = Path(uploaded_file.name).suffix.lower().lstrip(".")
    if suffix not in allowed_extensions:
        pretty = ", ".join(allowed_extensions)
        raise ValidationError(f"This file type is not allowed. Use: {pretty}.")

    max_bytes = max_size_mb * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"This file is too large. Maximum size is {max_size_mb} MB.")
