from records.workflow import RequestStatus

from .models import Notification


STATUS_MESSAGES = {
    RequestStatus.UNDER_VERIFICATION: "Your request is now under verification.",
    RequestStatus.FOR_PROCESSING: "Your request was accepted and is now being processed.",
    RequestStatus.READY_FOR_RELEASE: (
        "Your document is ready for release. Please follow the release instructions "
        "shown in the request details."
    ),
    RequestStatus.RELEASED: "Your document has been released.",
    RequestStatus.REJECTED: "Your request was rejected. Open the request to read the reason.",
}


def notify(*, user, title: str, message: str, request=None) -> Notification:
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        request=request,
    )


def notify_status_change(document_request, *, old_status: str) -> Notification:
    status = document_request.status
    message = STATUS_MESSAGES.get(
        status,
        f"Request {document_request.request_number} is now {RequestStatus.LABELS.get(status, status)}.",
    )
    title = RequestStatus.LABELS.get(status, "Request update")
    return notify(
        user=document_request.student,
        title=title,
        message=f"{document_request.request_number}: {message}",
        request=document_request,
    )
