from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """
    Convert Django model errors into JSON API errors.

    Without this, a ValidationError from a model method would become a 500.
    """
    if isinstance(exc, DjangoPermissionDenied):
        exc = PermissionDenied(detail=str(exc) or "You do not have permission to do this.")
    elif isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            exc = ValidationError(detail=exc.message_dict)
        else:
            messages = getattr(exc, "messages", None) or [str(exc)]
            exc = ValidationError(detail=list(messages))
    return exception_handler(exc, context)
