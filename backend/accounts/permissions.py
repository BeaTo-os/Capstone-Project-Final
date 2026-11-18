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
    Records personnel and administrators may access any request.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.can_process_requests():
            return True
        student = getattr(obj, "student", None)
        if student is None and hasattr(obj, "request"):
            student = getattr(obj.request, "student", None)
        return student == user


class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
