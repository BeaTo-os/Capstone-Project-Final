"""
Consistent JSON error responses for DRF endpoints.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        exc = DRFValidationError(detail)

    response = exception_handler(exc, context)
    if response is None:
        return response

    payload = {
        "error": True,
        "status_code": response.status_code,
        "message": _extract_message(response.data),
        "details": response.data,
    }
    response.data = payload
    return response


def _extract_message(data) -> str:
    if isinstance(data, dict):
        if "detail" in data:
            return str(data["detail"])
        if "non_field_errors" in data and isinstance(data["non_field_errors"], list) and data["non_field_errors"]:
            return str(data["non_field_errors"][0])
        for key, value in data.items():
            if isinstance(value, list) and value:
                return f"{key}: {value[0]}"
            return f"{key}: {value}"
    if isinstance(data, list) and data:
        return str(data[0])
    return str(data) or "Request failed."
