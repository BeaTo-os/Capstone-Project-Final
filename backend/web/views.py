import json

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Count, Q
from django.shortcuts import redirect, render

from accounts.permissions import (
    get_authorized_borrowings_queryset,
    get_authorized_equipment_queryset,
    get_authorized_reservations_queryset,
)
from borrowing.models import BorrowingTransaction
from borrowing.services import sync_overdue_transactions
from inventory.models import Equipment
from notifications.models import Notification
from reports.models import AuditLog
from reports.services import get_dashboard_kpis
from reservations.models import Reservation
from web.forms import LoginForm, ProfileForm


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff_operator:
            return redirect("web:dashboard")
        return redirect("web:borrower_portal")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"].strip(),
            password=form.cleaned_data["password"],
        )
        if user is None:
            messages.error(request, "Invalid username or password.")
        elif not user.is_active:
            messages.error(request, "This account has been deactivated. Contact an administrator.")
        else:
            login(request, user)
            messages.success(request, f"Welcome back, {user.display_name}!")
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url:
                return redirect(next_url)
            if user.is_staff_operator:
                return redirect("web:dashboard")
            return redirect("web:borrower_portal")

    return render(request, "auth/login.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "You have been signed out.")
        return redirect("web:login")
    return redirect("web:dashboard")


@login_required
def dashboard_view(request):
    if request.user.is_borrower_role:
        return redirect("web:borrower_portal")

    sync_overdue_transactions()
    kpis = get_dashboard_kpis(request.user)
    eq_qs = get_authorized_equipment_queryset(request.user)
    res_qs = get_authorized_reservations_queryset(request.user)
    brw_qs = get_authorized_borrowings_queryset(request.user)

    pending_queue = (
        res_qs.filter(status=Reservation.Status.PENDING)
        .select_related("borrower", "equipment", "equipment__location")
        .order_by("requested_start")[:8]
    )
    active_borrowings = (
        brw_qs.filter(status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE])
        .select_related("borrower", "equipment", "issuing_custodian")
        .order_by("expected_return_at")[:8]
    )
    overdue_alerts = (
        brw_qs.filter(status=BorrowingTransaction.Status.OVERDUE)
        .select_related("borrower", "equipment")
        .order_by("expected_return_at")[:6]
    )
    recent_transactions = (
        AuditLog.objects.select_related("actor")
        .order_by("-created_at")[:10]
    )

    category_stats = list(
        eq_qs.values("category__name")
        .annotate(count=Count("id"))
        .order_by("-count", "category__name")[:8]
    )
    status_chart = {
        "labels": ["Available", "Reserved", "Borrowed", "Under Maintenance", "Inactive"],
        "series": [
            kpis["available_equipment"],
            kpis["reserved_equipment"],
            kpis["borrowed_equipment"],
            kpis["under_maintenance"],
            kpis["inactive_equipment"],
        ],
    }
    category_chart = {
        "labels": [c["category__name"] for c in category_stats],
        "series": [c["count"] for c in category_stats],
    }

    return render(
        request,
        "dashboard/index.html",
        {
            "kpis": kpis,
            "pending_queue": pending_queue,
            "active_borrowings": active_borrowings,
            "overdue_alerts": overdue_alerts,
            "recent_transactions": recent_transactions,
            "status_chart_json": json.dumps(status_chart),
            "category_chart_json": json.dumps(category_chart),
        },
    )


@login_required
def borrower_portal_view(request):
    sync_overdue_transactions()
    my_reservations = (
        Reservation.objects.filter(borrower=request.user)
        .select_related("equipment", "equipment__location", "reviewer")
        .order_by("-submitted_at")[:20]
    )
    my_borrowings = (
        BorrowingTransaction.objects.filter(borrower=request.user)
        .select_related("equipment", "issuing_custodian")
        .order_by("-issued_at")[:20]
    )
    my_notifications = Notification.objects.filter(recipient=request.user).order_by("-created_at")[:15]
    available_equipment = Equipment.objects.filter(
        is_active=True, status=Equipment.Status.AVAILABLE
    ).select_related("category", "location")[:12]
    return render(
        request,
        "dashboard/borrower_portal.html",
        {
            "my_reservations": my_reservations,
            "my_borrowings": my_borrowings,
            "my_notifications": my_notifications,
            "available_equipment": available_equipment,
        },
    )


@login_required
def profile_view(request):
    profile_form = ProfileForm(instance=request.user)
    pw_form = PasswordChangeForm(request.user)
    for f in pw_form.fields.values():
        f.widget.attrs["class"] = "form-control"

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            profile_form = ProfileForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Your profile information has been updated.")
                return redirect("web:profile")
        elif action == "change_password":
            pw_form = PasswordChangeForm(request.user, request.POST)
            for f in pw_form.fields.values():
                f.widget.attrs["class"] = "form-control"
            if pw_form.is_valid():
                user = pw_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Your password has been updated.")
                return redirect("web:profile")

    return render(
        request,
        "users/profile.html",
        {
            "profile_form": profile_form,
            "pw_form": pw_form,
        },
    )
