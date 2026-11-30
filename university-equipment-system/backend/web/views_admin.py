import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework.authtoken.models import Token

from accounts.models import User
from borrowing.models import BorrowingTransaction
from inventory.models import Category, Equipment, Location
from notifications.models import Notification
from notifications.services import mark_all_notifications_read, mark_notification_read
from reports.models import AuditLog, SystemSetting
from reports.services import build_reports_payload, export_queryset_to_csv, log_audit
from reservations.models import Reservation
from web.decorators import administrator_required, staff_operator_required
from web.forms import SystemSettingForm, UserManageForm


@staff_operator_required
def borrowers_list_view(request):
    qs = User.objects.filter(role=User.Role.BORROWER).annotate(
        reservation_count=Count("reservations", distinct=True),
        active_borrowing_count=Count(
            "borrowing_transactions",
            filter=Q(
                borrowing_transactions__status__in=[
                    BorrowingTransaction.Status.ACTIVE,
                    BorrowingTransaction.Status.OVERDUE,
                ]
            ),
            distinct=True,
        ),
    )
    q = (request.GET.get("q") or "").strip()
    active_val = request.GET.get("active") or "all"
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(university_id__icontains=q)
            | Q(department__icontains=q)
        )
    if active_val == "active":
        qs = qs.filter(is_active=True)
    elif active_val == "inactive":
        qs = qs.filter(is_active=False)

    paginator = Paginator(qs.order_by("last_name", "first_name", "username"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "users/borrowers_list.html",
        {"page_obj": page_obj, "filters": {"q": q, "active": active_val}},
    )


@administrator_required
def custodians_list_view(request):
    qs = User.objects.filter(
        role__in=[User.Role.CUSTODIAN, User.Role.ADMINISTRATOR]
    ).prefetch_related("assigned_locations")
    q = (request.GET.get("q") or "").strip()
    role_val = request.GET.get("role") or ""
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
            | Q(university_id__icontains=q)
            | Q(department__icontains=q)
        )
    if role_val:
        qs = qs.filter(role=role_val)

    paginator = Paginator(qs.order_by("role", "last_name", "username"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "users/custodians_list.html",
        {"page_obj": page_obj, "filters": {"q": q, "role": role_val}},
    )


@administrator_required
def user_create_view(request):
    fixed_role = request.GET.get("role") or User.Role.BORROWER
    form = UserManageForm(request.POST or None, is_create=True, fixed_role=fixed_role)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        log_audit(
            actor=request.user,
            action="USER_CREATED",
            target=user,
            new_value={"username": user.username, "role": user.role},
        )
        messages.success(request, f"Account '{user.display_name}' ({user.get_role_display()}) created.")
        if user.role == User.Role.BORROWER:
            return redirect("web:borrowers_list")
        return redirect("web:custodians_list")
    return render(
        request,
        "users/user_form.html",
        {"form": form, "is_create": True, "fixed_role": fixed_role},
    )


@administrator_required
def user_edit_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    prev = {"role": target_user.role, "is_active": target_user.is_active}
    form = UserManageForm(request.POST or None, instance=target_user, is_create=False)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        if not updated.is_active:
            Token.objects.filter(user=updated).delete()
        log_audit(
            actor=request.user,
            action="USER_UPDATED",
            target=updated,
            previous_value=prev,
            new_value={"role": updated.role, "is_active": updated.is_active},
        )
        messages.success(request, f"Updated account '{updated.display_name}'.")
        if updated.role == User.Role.BORROWER:
            return redirect("web:borrowers_list")
        return redirect("web:custodians_list")
    return render(
        request,
        "users/user_form.html",
        {"form": form, "target_user": target_user, "is_create": False},
    )


@administrator_required
def user_toggle_active_view(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        if target_user.id == request.user.id:
            messages.error(request, "You cannot deactivate your own active administrator account.")
        else:
            prev_active = target_user.is_active
            target_user.is_active = not target_user.is_active
            target_user.save(update_fields=["is_active"])
            if not target_user.is_active:
                Token.objects.filter(user=target_user).delete()
            log_audit(
                actor=request.user,
                action="USER_STATUS_TOGGLED",
                target=target_user,
                previous_value={"is_active": prev_active},
                new_value={"is_active": target_user.is_active},
            )
            messages.success(
                request,
                f"Account '{target_user.display_name}' {'activated' if target_user.is_active else 'deactivated'}.",
            )
    if target_user.role == User.Role.BORROWER:
        return redirect("web:borrowers_list")
    return redirect("web:custodians_list")


@staff_operator_required
def user_detail_view(request, pk):
    target_user = get_object_or_404(User.objects.prefetch_related("assigned_locations"), pk=pk)
    if request.user.is_custodian_role and target_user.role != User.Role.BORROWER and target_user.id != request.user.id:
        raise PermissionDenied("Custodians may only view borrower profiles.")
    reservations = Reservation.objects.filter(borrower=target_user).select_related("equipment").order_by("-submitted_at")[:15]
    borrowings = BorrowingTransaction.objects.filter(borrower=target_user).select_related("equipment").order_by("-issued_at")[:15]
    return render(
        request,
        "users/user_detail.html",
        {"target_user": target_user, "reservations": reservations, "borrowings": borrowings},
    )


@login_required
def notifications_list_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "mark_all_read":
            count = mark_all_notifications_read(request.user)
            messages.success(request, f"Marked {count} notification(s) as read.")
            return redirect("web:notifications_list")
        notif_id = request.POST.get("notification_id")
        if action == "mark_read" and notif_id:
            notif = get_object_or_404(Notification, pk=notif_id, recipient=request.user)
            mark_notification_read(notif)
            return redirect("web:notifications_list")

    qs = Notification.objects.filter(recipient=request.user).select_related(
        "related_reservation", "related_borrowing", "related_equipment"
    )
    if request.GET.get("unread") == "1":
        qs = qs.filter(is_read=False)

    paginator = Paginator(qs.order_by("-created_at"), 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "notifications/list.html",
        {"page_obj": page_obj, "unread_only": request.GET.get("unread") == "1"},
    )


@staff_operator_required
def reports_view(request):
    filters = {
        "date_from": request.GET.get("date_from") or "",
        "date_to": request.GET.get("date_to") or "",
        "category": request.GET.get("category") or "",
        "location": request.GET.get("location") or "",
        "equipment": request.GET.get("equipment") or "",
        "borrower": request.GET.get("borrower") or "",
        "custodian": request.GET.get("custodian") or "",
        "status": request.GET.get("status") or "",
    }
    payload = build_reports_payload(
        user=request.user,
        date_from=filters["date_from"] or None,
        date_to=filters["date_to"] or None,
        category_id=filters["category"] or None,
        location_id=filters["location"] or None,
        equipment_id=filters["equipment"] or None,
        borrower_id=filters["borrower"] or None,
        custodian_id=filters["custodian"] or None,
        status_filter=filters["status"] or None,
    )

    export_type = request.GET.get("export")
    if export_type == "inventory":
        rows = [
            [
                e.asset_code,
                e.name,
                e.category.name,
                e.location.full_label,
                e.brand,
                e.model,
                e.serial_number or "",
                e.total_quantity,
                e.available_quantity,
                e.get_condition_display(),
                e.get_status_display(),
            ]
            for e in payload["equipment_queryset"]
        ]
        return export_queryset_to_csv(
            "inventory_report.csv",
            [
                "Asset Code",
                "Name",
                "Category",
                "Location",
                "Brand",
                "Model",
                "Serial Number",
                "Total Qty",
                "Available Qty",
                "Condition",
                "Status",
            ],
            rows,
        )
    if export_type == "reservations":
        rows = [
            [
                r.reference_number,
                r.borrower.display_name,
                r.equipment.asset_code,
                r.equipment.name,
                r.quantity,
                r.requested_start.isoformat(),
                r.requested_end.isoformat(),
                r.get_status_display(),
                r.reviewer.display_name if r.reviewer else "",
            ]
            for r in payload["reservations_queryset"]
        ]
        return export_queryset_to_csv(
            "reservation_history.csv",
            ["Reference", "Borrower", "Asset Code", "Equipment", "Qty", "Start", "End", "Status", "Reviewer"],
            rows,
        )
    if export_type == "borrowings":
        rows = [
            [
                b.transaction_reference,
                b.borrower.display_name,
                b.equipment.asset_code,
                b.equipment.name,
                b.quantity,
                b.issued_at.isoformat(),
                b.expected_return_at.isoformat(),
                b.actual_return_at.isoformat() if b.actual_return_at else "",
                b.get_status_display(),
                b.get_condition_before_release_display(),
                b.get_condition_on_return_display() if b.condition_on_return else "",
                "Yes" if b.damage_reported else "No",
            ]
            for b in payload["borrowings_queryset"]
        ]
        return export_queryset_to_csv(
            "borrowing_and_return_report.csv",
            [
                "Reference",
                "Borrower",
                "Asset Code",
                "Equipment",
                "Qty",
                "Issued At",
                "Expected Return",
                "Actual Return",
                "Status",
                "Release Condition",
                "Return Condition",
                "Damage Reported",
            ],
            rows,
        )
    if export_type == "overdue":
        rows = [
            [
                b.transaction_reference,
                b.borrower.display_name,
                b.borrower.email,
                b.equipment.asset_code,
                b.equipment.name,
                b.expected_return_at.isoformat(),
                b.overdue_days,
                b.issuing_custodian.display_name,
            ]
            for b in payload["overdue_queryset"]
        ]
        return export_queryset_to_csv(
            "overdue_report.csv",
            ["Reference", "Borrower", "Email", "Asset Code", "Equipment", "Due At", "Overdue Days", "Custodian"],
            rows,
        )

    cat_chart = {
        "labels": [c["category__name"] for c in payload["inventory_summary"]["by_category"]],
        "series": [c["item_count"] for c in payload["inventory_summary"]["by_category"]],
    }
    cond_chart = {
        "labels": [c["condition"].replace("_", " ").title() for c in payload["inventory_summary"]["by_condition"]],
        "series": [c["count"] for c in payload["inventory_summary"]["by_condition"]],
    }

    return render(
        request,
        "reports/index.html",
        {
            "payload": payload,
            "filters": filters,
            "categories": Category.objects.all(),
            "locations": Location.objects.all(),
            "equipment_list": Equipment.objects.all().order_by("asset_code"),
            "borrowers": User.objects.filter(role=User.Role.BORROWER).order_by("last_name", "username"),
            "custodians": User.objects.filter(role__in=[User.Role.CUSTODIAN, User.Role.ADMINISTRATOR]).order_by("last_name"),
            "cat_chart_json": json.dumps(cat_chart),
            "cond_chart_json": json.dumps(cond_chart),
        },
    )


@staff_operator_required
def audit_logs_view(request):
    qs = AuditLog.objects.select_related("actor").all()
    if request.user.is_custodian_role:
        qs = qs.filter(
            Q(actor=request.user)
            | Q(target_model__in=["Equipment", "Reservation", "BorrowingTransaction"])
        )

    q = (request.GET.get("q") or "").strip()
    action_val = request.GET.get("action") or ""
    model_val = request.GET.get("model") or ""
    if q:
        qs = qs.filter(
            Q(action__icontains=q)
            | Q(target_label__icontains=q)
            | Q(remarks__icontains=q)
            | Q(actor__username__icontains=q)
        )
    if action_val:
        qs = qs.filter(action=action_val)
    if model_val:
        qs = qs.filter(target_model=model_val)

    if request.GET.get("export") == "csv":
        rows = [
            [
                a.created_at.isoformat(),
                a.actor.display_name if a.actor else "System",
                a.action,
                a.target_model,
                a.target_label,
                a.remarks,
            ]
            for a in qs[:500]
        ]
        return export_queryset_to_csv(
            "audit_logs.csv",
            ["Timestamp", "User", "Action", "Model", "Target", "Remarks"],
            rows,
        )

    paginator = Paginator(qs.order_by("-created_at"), 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    distinct_actions = AuditLog.objects.values_list("action", flat=True).distinct().order_by("action")
    distinct_models = AuditLog.objects.values_list("target_model", flat=True).distinct().order_by("target_model")

    return render(
        request,
        "audit/logs.html",
        {
            "page_obj": page_obj,
            "distinct_actions": distinct_actions,
            "distinct_models": distinct_models,
            "filters": {"q": q, "action": action_val, "model": model_val},
        },
    )


@administrator_required
def settings_view(request):
    setting_obj = SystemSetting.get_solo()
    form = SystemSettingForm(request.POST or None, instance=setting_obj)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.updated_by = request.user
        updated.save()
        log_audit(actor=request.user, action="SYSTEM_SETTINGS_UPDATED", target=updated)
        messages.success(request, "System settings updated.")
        return redirect("web:settings")
    return render(request, "users/settings.html", {"form": form, "setting_obj": setting_obj})
