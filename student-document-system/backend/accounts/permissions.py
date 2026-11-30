from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_student())


class IsRecordsStaff(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_records_staff())


class IsAdministrator(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_administrator())


class IsRecordsStaffOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.can_process_requests())


class IsStudentOrStaff(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_student() or user.can_process_requests()))


class IsRequestOwnerOrStaff(BasePermission):
    """
    Students may only see their own requests and attachments.
    Administrators may view any request (assign/monitor only).
    Records personnel may access only requests assigned to them.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        document_request = obj if hasattr(obj, "assigned_to_id") else getattr(obj, "request", None)
        if user.is_administrator():
            return True
        if document_request is not None and hasattr(document_request, "staff_can_handle"):
            if user.is_records_staff():
                return document_request.staff_can_handle(user)
        student = getattr(obj, "student", None)
        if student is None and document_request is not None:
            student = getattr(document_request, "student", None)
        return student == user


class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
