from django.db.models import Q
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdministrator(BasePermission):
    message = "Administrator privileges are required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin_role)


class IsCustodianOrAdmin(BasePermission):
    message = "Custodian or Administrator privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and request.user.is_staff_operator
        )


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_admin_role


def can_custodian_manage_equipment(user, equipment) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_admin_role:
        return True
    if not user.is_custodian_role:
        return False
    if equipment.assigned_custodian_id == user.id or equipment.registered_by_id == user.id:
        return True
    return user.assigned_locations.filter(pk=equipment.location_id).exists()


def get_authorized_equipment_queryset(user, queryset=None):
    from inventory.models import Equipment

    qs = queryset if queryset is not None else Equipment.objects.all()
    if not user or not user.is_authenticated:
        return qs.none()
    if user.is_admin_role:
        return qs
    if user.is_custodian_role:
        location_ids = list(user.assigned_locations.values_list("id", flat=True))
        return qs.filter(
            Q(assigned_custodian=user)
            | Q(registered_by=user)
            | Q(location_id__in=location_ids)
        ).distinct()
    # Borrowers browse active equipment across laboratories/offices
    return qs.filter(is_active=True)


def get_authorized_reservations_queryset(user, queryset=None):
    from reservations.models import Reservation

    qs = queryset if queryset is not None else Reservation.objects.all()
    if not user or not user.is_authenticated:
        return qs.none()
    if user.is_admin_role:
        return qs
    if user.is_custodian_role:
        location_ids = list(user.assigned_locations.values_list("id", flat=True))
        return qs.filter(
            Q(equipment__assigned_custodian=user)
            | Q(equipment__registered_by=user)
            | Q(equipment__location_id__in=location_ids)
        ).distinct()
    return qs.filter(borrower=user)


def get_authorized_borrowings_queryset(user, queryset=None):
    from borrowing.models import BorrowingTransaction

    qs = queryset if queryset is not None else BorrowingTransaction.objects.all()
    if not user or not user.is_authenticated:
        return qs.none()
    if user.is_admin_role:
        return qs
    if user.is_custodian_role:
        location_ids = list(user.assigned_locations.values_list("id", flat=True))
        return qs.filter(
            Q(equipment__assigned_custodian=user)
            | Q(equipment__registered_by=user)
            | Q(equipment__location_id__in=location_ids)
            | Q(issuing_custodian=user)
        ).distinct()
    return qs.filter(borrower=user)
