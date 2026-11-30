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
from reports.services import get_dashboard_kpis
from reservations.models import Reservation
from web.dashboard_data import (
    annotate_pending_queue,
    build_activity_feed,
    build_category_rows,
    build_status_breakdown,
)
from web.forms import LoginForm, ProfileForm

PENDING_QUEUE_LIMIT = 8
ACTIVE_BORROWINGS_LIMIT = 8
OVERDUE_ALERT_LIMIT = 6
ACTIVITY_LIMIT = 6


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

    # Pending queue: genuinely PENDING records only. Requests whose start time has
    # already passed are flagged for review, never auto-approved/rejected/cancelled.
    pending_queue = annotate_pending_queue(
        res_qs.filter(status=Reservation.Status.PENDING)
        .select_related("borrower", "equipment", "equipment__location")
        .order_by("requested_start")[:PENDING_QUEUE_LIMIT]
    )

    # Open borrowings only: a returned transaction can never appear as active/overdue.
    open_borrowings = brw_qs.filter(
        status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
        actual_return_at__isnull=True,
    )
    active_borrowings = open_borrowings.select_related(
        "borrower", "equipment", "issuing_custodian"
    ).order_by("expected_return_at")[:ACTIVE_BORROWINGS_LIMIT]
    overdue_alerts = (
        open_borrowings.filter(status=BorrowingTransaction.Status.OVERDUE)
        .select_related("borrower", "equipment")
        .order_by("expected_return_at")[:OVERDUE_ALERT_LIMIT]
    )

    recent_activity = build_activity_feed(
        request.user, eq_qs=eq_qs, res_qs=res_qs, brw_qs=brw_qs, limit=ACTIVITY_LIMIT
    )

    status_breakdown = build_status_breakdown(kpis)
    status_chart = {
        "labels": [row["label"] for row in status_breakdown],
        "series": [row["count"] for row in status_breakdown],
        "colors": [row["color"] for row in status_breakdown],
    }

    return render(
        request,
        "dashboard/index.html",
        {
            "kpis": kpis,
            "on_time_borrowings": kpis["active_borrowings"] - kpis["overdue_transactions"],
            "pending_queue": pending_queue,
            "pending_queue_limit": PENDING_QUEUE_LIMIT,
            "active_borrowings": active_borrowings,
            "active_borrowings_limit": ACTIVE_BORROWINGS_LIMIT,
            "overdue_alerts": overdue_alerts,
            "overdue_alert_limit": OVERDUE_ALERT_LIMIT,
            "recent_activity": recent_activity,
            "status_breakdown": status_breakdown,
            "category_summary": build_category_rows(eq_qs),
            "status_chart_json": json.dumps(status_chart),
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
    borrowing_counts = BorrowingTransaction.objects.filter(borrower=request.user).aggregate(
        active=Count("id", filter=Q(status=BorrowingTransaction.Status.ACTIVE)),
        overdue=Count("id", filter=Q(status=BorrowingTransaction.Status.OVERDUE)),
    )
    pending_count = Reservation.objects.filter(
        borrower=request.user, status=Reservation.Status.PENDING
    ).count()
    return render(
        request,
        "dashboard/borrower_portal.html",
        {
            "my_reservations": my_reservations,
            "my_borrowings": my_borrowings,
            "my_notifications": my_notifications,
            "available_equipment": available_equipment,
            "active_count": borrowing_counts["active"],
            "overdue_count": borrowing_counts["overdue"],
            "pending_count": pending_count,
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
