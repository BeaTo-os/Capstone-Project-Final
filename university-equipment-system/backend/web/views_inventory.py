from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import can_custodian_manage_equipment, get_authorized_equipment_queryset
from borrowing.models import BorrowingTransaction
from inventory.models import Category, Equipment, Location
from inventory.services import (
    activate_equipment,
    deactivate_equipment,
    sync_equipment_availability_status,
)
from reports.models import AuditLog
from reports.services import log_audit
from reservations.models import Reservation
from web.decorators import administrator_required, staff_operator_required
from web.forms import CategoryForm, EquipmentForm, LocationForm


@staff_operator_required
def equipment_list_view(request):
    qs = get_authorized_equipment_queryset(
        request.user,
        Equipment.objects.select_related("category", "location", "assigned_custodian"),
    )

    q = (request.GET.get("q") or "").strip()
    category_id = request.GET.get("category") or ""
    location_id = request.GET.get("location") or ""
    condition = request.GET.get("condition") or ""
    status_val = request.GET.get("status") or ""
    active_filter = request.GET.get("active") or "all"
    sort_by = request.GET.get("sort") or "-created_at"

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(asset_code__icontains=q)
            | Q(serial_number__icontains=q)
            | Q(brand__icontains=q)
            | Q(model__icontains=q)
            | Q(qr_identifier__icontains=q)
        )
    if category_id:
        qs = qs.filter(category_id=category_id)
    if location_id:
        qs = qs.filter(location_id=location_id)
    if condition:
        qs = qs.filter(condition=condition)
    if status_val:
        qs = qs.filter(status=status_val)
    if active_filter == "active":
        qs = qs.filter(is_active=True)
    elif active_filter == "inactive":
        qs = qs.filter(is_active=False)

    allowed_sorts = {"name", "-name", "asset_code", "-asset_code", "status", "condition", "-created_at", "created_at"}
    if sort_by not in allowed_sorts:
        sort_by = "-created_at"
    qs = qs.order_by(sort_by)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "inventory/equipment_list.html",
        {
            "page_obj": page_obj,
            "categories": Category.objects.filter(is_active=True),
            "locations": Location.objects.filter(is_active=True),
            "condition_choices": Equipment.Condition.choices,
            "status_choices": Equipment.Status.choices,
            "filters": {
                "q": q,
                "category": category_id,
                "location": location_id,
                "condition": condition,
                "status": status_val,
                "active": active_filter,
                "sort": sort_by,
            },
        },
    )


@staff_operator_required
def equipment_detail_view(request, pk):
    equipment = get_object_or_404(
        Equipment.objects.select_related(
            "category", "location", "registered_by", "assigned_custodian", "deactivated_by"
        ),
        pk=pk,
    )
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to manage this equipment.")

    if not equipment.qr_code_image:
        equipment.generate_qr_png(save_model=True)

    reservations = (
        Reservation.objects.filter(equipment=equipment)
        .select_related("borrower", "reviewer")
        .order_by("-submitted_at")[:15]
    )
    borrowings = (
        BorrowingTransaction.objects.filter(equipment=equipment)
        .select_related("borrower", "issuing_custodian", "return_processor")
        .order_by("-issued_at")[:15]
    )
    audits = (
        AuditLog.objects.filter(target_model="Equipment", target_id=str(equipment.pk))
        .select_related("actor")
        .order_by("-created_at")[:20]
    )

    return render(
        request,
        "inventory/equipment_detail.html",
        {
            "equipment": equipment,
            "reservations": reservations,
            "borrowings": borrowings,
            "audits": audits,
        },
    )


@staff_operator_required
def equipment_create_view(request):
    form = EquipmentForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        equipment = form.save(commit=False)
        equipment.registered_by = request.user
        if equipment.assigned_custodian is None and request.user.is_custodian_role:
            equipment.assigned_custodian = request.user
        equipment.available_quantity = equipment.total_quantity
        equipment.save()
        sync_equipment_availability_status(equipment)
        log_audit(
            actor=request.user,
            action="EQUIPMENT_CREATED",
            target=equipment,
            new_value={"asset_code": equipment.asset_code, "name": equipment.name},
        )
        messages.success(request, f"Equipment '{equipment.name}' ({equipment.asset_code}) registered with QR code.")
        return redirect("web:equipment_detail", pk=equipment.pk)

    return render(
        request,
        "inventory/equipment_form.html",
        {"form": form, "is_create": True},
    )


@staff_operator_required
def equipment_edit_view(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to edit this equipment.")

    prev_condition = equipment.condition
    prev_status = equipment.status
    form = EquipmentForm(request.POST or None, request.FILES or None, instance=equipment, user=request.user)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        sync_equipment_availability_status(updated)
        log_audit(
            actor=request.user,
            action="EQUIPMENT_UPDATED",
            target=updated,
            previous_value={"condition": prev_condition, "status": prev_status},
            new_value={"condition": updated.condition, "status": updated.status},
        )
        if prev_condition != updated.condition:
            log_audit(
                actor=request.user,
                action="CONDITION_CHANGED",
                target=updated,
                previous_value={"condition": prev_condition},
                new_value={"condition": updated.condition},
            )
        messages.success(request, f"Updated equipment '{updated.name}'.")
        return redirect("web:equipment_detail", pk=updated.pk)

    return render(
        request,
        "inventory/equipment_form.html",
        {"form": form, "equipment": equipment, "is_create": False},
    )


@staff_operator_required
def equipment_toggle_active_view(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to modify this equipment.")
    if request.method == "POST":
        reason = request.POST.get("reason", "")
        try:
            if equipment.is_active:
                deactivate_equipment(equipment=equipment, actor=request.user, reason=reason)
                messages.warning(request, f"Equipment {equipment.asset_code} deactivated.")
            else:
                activate_equipment(equipment=equipment, actor=request.user)
                messages.success(request, f"Equipment {equipment.asset_code} reactivated.")
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
    return redirect("web:equipment_detail", pk=pk)


@staff_operator_required
def equipment_regenerate_qr_view(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to regenerate QR for this equipment.")
    if request.method == "POST":
        equipment.generate_qr_png(save_model=True)
        log_audit(actor=request.user, action="QR_REGENERATED", target=equipment)
        messages.success(request, "Equipment QR code image regenerated.")
    return redirect("web:equipment_detail", pk=pk)


@staff_operator_required
def equipment_qr_download_view(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk)
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to download this QR label.")
    if not equipment.qr_code_image:
        equipment.generate_qr_png(save_model=True)
    if not equipment.qr_code_image:
        raise Http404("QR code not available.")
    return FileResponse(
        equipment.qr_code_image.open("rb"),
        as_attachment=True,
        filename=f"{equipment.asset_code}_qr.png",
    )


@staff_operator_required
def equipment_qr_label_view(request, pk):
    equipment = get_object_or_404(Equipment.objects.select_related("category", "location"), pk=pk)
    if not can_custodian_manage_equipment(request.user, equipment):
        raise PermissionDenied("You are not authorized to view this QR label.")
    if not equipment.qr_code_image:
        equipment.generate_qr_png(save_model=True)
    return render(request, "inventory/qr_label.html", {"equipment": equipment})


@staff_operator_required
def equipment_qr_lookup_view(request):
    code = (request.GET.get("code") or "").strip()
    equipment = None
    active_borrowing = None
    ready_reservation = None
    if code:
        equipment = (
            Equipment.objects.select_related("category", "location", "assigned_custodian")
            .filter(Q(qr_identifier__iexact=code) | Q(asset_code__iexact=code))
            .first()
        )
        if equipment and not can_custodian_manage_equipment(request.user, equipment):
            messages.warning(request, "Equipment found, but it is outside your authorized locations.")
        elif equipment:
            active_borrowing = BorrowingTransaction.objects.filter(
                equipment=equipment,
                status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
            ).first()
            ready_reservation = Reservation.objects.filter(
                equipment=equipment,
                status__in=[Reservation.Status.APPROVED, Reservation.Status.READY_FOR_ISSUANCE],
            ).first()
        else:
            messages.error(request, f"No equipment matched QR or asset code '{code}'.")

    return render(
        request,
        "inventory/qr_lookup.html",
        {
            "code": code,
            "equipment": equipment,
            "active_borrowing": active_borrowing,
            "ready_reservation": ready_reservation,
        },
    )


@staff_operator_required
def categories_view(request):
    edit_id = request.GET.get("edit")
    edit_instance = get_object_or_404(Category, pk=edit_id) if edit_id else None
    form = CategoryForm(request.POST or None, instance=edit_instance)

    if request.method == "POST":
        if not request.user.is_admin_role:
            raise PermissionDenied("Only administrators can create or edit categories.")
        target_id = request.POST.get("category_id")
        target_obj = get_object_or_404(Category, pk=target_id) if target_id else None
        form = CategoryForm(request.POST, instance=target_obj)
        if form.is_valid():
            saved = form.save()
            log_audit(
                actor=request.user,
                action="CATEGORY_SAVED",
                target=saved,
                new_value={"name": saved.name, "code": saved.code, "is_active": saved.is_active},
            )
            messages.success(request, f"Category '{saved.name}' saved.")
            return redirect("web:categories")

    categories = Category.objects.annotate(item_count=Count("equipment_items")).order_by("name")
    return render(
        request,
        "inventory/categories.html",
        {"categories": categories, "form": form, "edit_instance": edit_instance},
    )


@administrator_required
def category_toggle_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.is_active = not category.is_active
        category.save(update_fields=["is_active"])
        messages.success(
            request,
            f"Category '{category.name}' {'activated' if category.is_active else 'deactivated'}.",
        )
    return redirect("web:categories")


@staff_operator_required
def locations_view(request):
    edit_id = request.GET.get("edit")
    edit_instance = get_object_or_404(Location, pk=edit_id) if edit_id else None
    form = LocationForm(request.POST or None, instance=edit_instance)

    if request.method == "POST":
        if not request.user.is_admin_role:
            raise PermissionDenied("Only administrators can create or edit locations.")
        target_id = request.POST.get("location_id")
        target_obj = get_object_or_404(Location, pk=target_id) if target_id else None
        form = LocationForm(request.POST, instance=target_obj)
        if form.is_valid():
            saved = form.save()
            log_audit(
                actor=request.user,
                action="LOCATION_SAVED",
                target=saved,
                new_value={"name": saved.name, "code": saved.code, "building": saved.building},
            )
            messages.success(request, f"Location '{saved.name}' saved.")
            return redirect("web:locations")

    locations = Location.objects.annotate(item_count=Count("equipment_items")).order_by("building", "name")
    return render(
        request,
        "inventory/locations.html",
        {"locations": locations, "form": form, "edit_instance": edit_instance},
    )


@administrator_required
def location_toggle_view(request, pk):
    location = get_object_or_404(Location, pk=pk)
    if request.method == "POST":
        location.is_active = not location.is_active
        location.save(update_fields=["is_active"])
        messages.success(
            request,
            f"Location '{location.name}' {'activated' if location.is_active else 'deactivated'}.",
        )
    return redirect("web:locations")
