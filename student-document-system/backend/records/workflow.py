"""
Allowed status changes for a document request.

The capstone brief requires this path:

    Submitted -> Under Verification -> For Processing -> Ready for Release -> Released

A request may also be Rejected from verification or processing.
Every other jump is blocked so the audit history stays honest.
"""

from django.core.exceptions import ValidationError


class RequestStatus:
    SUBMITTED = "submitted"
    UNDER_VERIFICATION = "under_verification"
    FOR_PROCESSING = "for_processing"
    READY_FOR_RELEASE = "ready_for_release"
    RELEASED = "released"
    REJECTED = "rejected"

    CHOICES = [
        (SUBMITTED, "Submitted"),
        (UNDER_VERIFICATION, "Under Verification"),
        (FOR_PROCESSING, "For Processing"),
        (READY_FOR_RELEASE, "Ready for Release"),
        (RELEASED, "Released"),
        (REJECTED, "Rejected"),
    ]

    LABELS = dict(CHOICES)


ALLOWED_TRANSITIONS = {
    RequestStatus.SUBMITTED: {
        RequestStatus.UNDER_VERIFICATION,
        RequestStatus.REJECTED,
    },
    RequestStatus.UNDER_VERIFICATION: {
        RequestStatus.FOR_PROCESSING,
        RequestStatus.SUBMITTED,  # return to student for corrections / re-upload
        RequestStatus.REJECTED,
    },
    RequestStatus.FOR_PROCESSING: {
        RequestStatus.READY_FOR_RELEASE,
        RequestStatus.REJECTED,
    },
    RequestStatus.READY_FOR_RELEASE: {
        RequestStatus.RELEASED,
    },
    RequestStatus.RELEASED: set(),
    RequestStatus.REJECTED: set(),
}

# Statuses where a student may still upload supporting files.
UPLOAD_ALLOWED_STATUSES = {
    RequestStatus.SUBMITTED,
    RequestStatus.UNDER_VERIFICATION,
}

CLOSED_STATUSES = {
    RequestStatus.RELEASED,
    RequestStatus.REJECTED,
}


class InvalidTransition(ValidationError):
    pass


def validate_transition(current_status: str, new_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        current_label = RequestStatus.LABELS.get(current_status, current_status)
        new_label = RequestStatus.LABELS.get(new_status, new_status)
        raise InvalidTransition(
            f"Cannot change status from {current_label} to {new_label}."
        )
