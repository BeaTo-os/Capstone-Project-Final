from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def staff_operator_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff_operator:
            raise PermissionDenied("Custodian or Administrator access is required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def administrator_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_admin_role:
            raise PermissionDenied("Administrator access is required.")
        return view_func(request, *args, **kwargs)

    return _wrapped
