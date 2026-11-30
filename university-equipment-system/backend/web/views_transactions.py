from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import (
    can_custodian_manage_equipment,
    get_authorized_borrowings_queryset,
    get_authorized_reservations_queryset,
)
from borrowing.models import BorrowingTransaction
from borrowing.services import (
    issue_equipment,
    process_return,
    send_return_reminder,
    sync_overdue_transactions,
)
from inventory.models import Category, Location
from reservations.models import Reservation
from reservations.services import (
    approve_reservation,
    cancel_reservation,
    check_equipment_availability,
    mark_reservation_ready,
    reject_reservation,
)
from web.decorators import staff_operator_required
from web.forms import IssuanceForm, ReturnForm


@staff_operator_required
def reservations_list_view(request):
    qs = get_authorized_reservations_queryset(
        request.user,
        Reservation.objects.select_related(
            "borrower", "equipment", "equipment__category", "equipment__location", "reviewer"
        ),
    )

    q = (request.GET.get("q") or "").strip()
    status_val = request.GET.get("status") or ""
    category_id = request.GET.get("category") or ""
    location_id = request.GET.get("location") or ""

    if q:
        qs = qs.filter(
            Q(reference_number__icontains=q)
            | Q(purpose__icontains=q)
            | Q(equipment__name__icontains=q)
            | Q(equipment__asset_code__icontains=q)
            | Q(borrower__username__icontains=q)
            | Q(borrower__first_name__icontains=q)
            | Q(borrower__last_name__icontains=q)
        )
    if status_val:
        qs = qs.filter(status=status_val)
    if category_id:
        qs = qs.filter(equipment__category_id=category_id)
    if location_id:
        qs = qs.filter(equipment__location_id=location_id)

    paginator = Paginator(qs.order_by("-submitted_at"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "reservations/list.html",
        {
            "page_obj": page_obj,
            "status_choices": Reservation.Status.choices,
            "categories": Category.objects.filter(is_active=True),
            "locations": Location.objects.filter(is_active=True),
            "filters": {
                "q": q,
                "status": status_val,
                "category": category_id,
                "location": location_id,
            },
        },
    )


@staff_operator_required
def approval_queue_view(request):
    qs = (
        get_authorized_reservations_queryset(
            request.user,
            Reservation.objects.select_related(
                "borrower", "equipment", "equipment__category", "equipment__location"
            ),
        )
        .filter(status=Reservation.Status.PENDING)
        .order_by("requested_start")
    )

    items = []
    for res in qs:
        avail = check_equipment_availability(
            equipment=res.equipment,
            requested_start=res.requested_start,
            requested_end=res.requested_end,
            quantity=res.quantity,
            exclude_reservation_id=res.id,
        )
        items.append(
            {
                "reservation": res,
                "availability": avail,
                "start_passed": res.requested_start < timezone.now(),
            }
        )

    return render(
        request,
        "reservations/approval_queue.html",
        {"queue_items": items},
    )


@staff_operator_required
def reservation_detail_view(request, pk):
    reservation = get_object_or_404(
        Reservation.objects.select_related(
            "borrower",
            "equipment",
            "equipment__category",
            "equipment__location",
            "reviewer",
            "cancelled_by",
        ),
        pk=pk,
    )
    if not can_custodian_manage_equipment(request.user, reservation.equipment):
        raise PermissionDenied("You are not authorized to access this reservation.")

    availability = check_equipment_availability(
        equipment=reservation.equipment,
        requested_start=reservation.requested_start,
        requested_end=reservation.requested_end,
        quantity=reservation.quantity,
        exclude_reservation_id=reservation.id,
    )
    borrowing = getattr(reservation, "borrowing_transaction", None)

    if request.method == "POST":
        action = request.POST.get("action")
        remarks = request.POST.get("remarks", "")
        try:
            if action == "approve":
                approve_reservation(
                    reservation_id=reservation.id,
                    reviewer=request.user,
                    remarks=remarks,
                    mark_ready=False,
                )
                messages.success(request, f"Reservation {reservation.reference_number} approved.")
            elif action == "approve_ready":
                approve_reservation(
                    reservation_id=reservation.id,
                    reviewer=request.user,
                    remarks=remarks,
                    mark_ready=True,
                )
                messages.success(
                    request, f"Reservation {reservation.reference_number} approved and marked Ready for Issuance."
                )
            elif action == "reject":
                reject_reservation(
                    reservation_id=reservation.id,
                    reviewer=request.user,
                    remarks=remarks,
                )
                messages.warning(request, f"Reservation {reservation.reference_number} rejected.")
            elif action == "mark_ready":
                mark_reservation_ready(
                    reservation_id=reservation.id,
                    custodian=request.user,
                    remarks=remarks,
                )
                messages.success(request, f"Reservation {reservation.reference_number} is Ready for Issuance.")
            elif action == "cancel":
                cancel_reservation(
                    reservation_id=reservation.id,
                    actor=request.user,
                    reason=remarks,
                )
                messages.info(request, f"Reservation {reservation.reference_number} cancelled.")
        except (ValidationError, PermissionDenied) as exc:
            msg = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)
        return redirect("web:reservation_detail", pk=pk)

    return render(
        request,
        "reservations/detail.html",
        {
            "reservation": reservation,
            "availability": availability,
            "borrowing": borrowing,
        },
    )


@staff_operator_required
def issuance_queue_view(request):
    ready_reservations = (
        get_authorized_reservations_queryset(
            request.user,
            Reservation.objects.select_related("borrower", "equipment", "equipment__location"),
        )
        .filter(status__in=[Reservation.Status.APPROVED, Reservation.Status.READY_FOR_ISSUANCE])
        .order_by("requested_start")
    )
    return render(
        request,
        "borrowing/issuance_queue.html",
        {"ready_reservations": ready_reservations},
    )


@staff_operator_required
def issuance_process_view(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related(
            "borrower", "equipment", "equipment__category", "equipment__location"
        ),
        pk=reservation_id,
    )
    if not can_custodian_manage_equipment(request.user, reservation.equipment):
        raise PermissionDenied("You are not authorized to issue this equipment.")

    form = IssuanceForm(
        request.POST or None,
        equipment=reservation.equipment,
        default_return=reservation.requested_end,
    )
    if request.method == "POST" and form.is_valid():
        try:
            borrowing = issue_equipment(
                reservation_id=reservation.id,
                custodian=request.user,
                expected_return_at=form.cleaned_data["expected_return_at"],
                condition_before_release=form.cleaned_data["condition_before_release"],
                accessories_included=form.cleaned_data["accessories_included"],
                release_remarks=form.cleaned_data["release_remarks"],
            )
            messages.success(
                request,
                f"Issued {reservation.equipment.asset_code} under transaction {borrowing.transaction_reference}.",
            )
            return redirect("web:borrowing_detail", pk=borrowing.pk)
        except (ValidationError, PermissionDenied) as exc:
            msg = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)

    return render(
        request,
        "borrowing/issue_form.html",
        {"reservation": reservation, "form": form},
    )


@staff_operator_required
def active_borrowings_view(request):
    sync_overdue_transactions()
    qs = get_authorized_borrowings_queryset(
        request.user,
        BorrowingTransaction.objects.select_related(
            "reservation", "borrower", "equipment", "equipment__location", "issuing_custodian"
        ),
    ).filter(status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE])

    q = (request.GET.get("q") or "").strip()
    status_val = request.GET.get("status") or ""
    if q:
        qs = qs.filter(
            Q(transaction_reference__icontains=q)
            | Q(equipment__name__icontains=q)
            | Q(equipment__asset_code__icontains=q)
            | Q(borrower__username__icontains=q)
            | Q(borrower__first_name__icontains=q)
            | Q(borrower__last_name__icontains=q)
        )
    if status_val:
        qs = qs.filter(status=status_val)

    paginator = Paginator(qs.order_by("expected_return_at"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "borrowing/active_list.html",
        {"page_obj": page_obj, "filters": {"q": q, "status": status_val}},
    )


@staff_operator_required
def borrowing_detail_view(request, pk):
    sync_overdue_transactions()
    borrowing = get_object_or_404(
        BorrowingTransaction.objects.select_related(
            "reservation",
            "borrower",
            "equipment",
            "equipment__category",
            "equipment__location",
            "issuing_custodian",
            "return_processor",
        ),
        pk=pk,
    )
    if not can_custodian_manage_equipment(request.user, borrowing.equipment):
        raise PermissionDenied("You are not authorized to view this borrowing transaction.")
    return render(request, "borrowing/detail.html", {"borrowing": borrowing})


@staff_operator_required
def return_process_view(request, pk):
    sync_overdue_transactions()
    borrowing = get_object_or_404(
        BorrowingTransaction.objects.select_related(
            "reservation", "borrower", "equipment", "equipment__location", "issuing_custodian"
        ),
        pk=pk,
    )
    if not can_custodian_manage_equipment(request.user, borrowing.equipment):
        raise PermissionDenied("You are not authorized to process return for this equipment.")

    form = ReturnForm(request.POST or None, request.FILES or None, borrowing=borrowing)
    if request.method == "POST" and form.is_valid():
        try:
            updated = process_return(
                borrowing_id=borrowing.id,
                custodian=request.user,
                condition_on_return=form.cleaned_data["condition_on_return"],
                missing_accessories=form.cleaned_data["missing_accessories"],
                damage_reported=form.cleaned_data["damage_reported"],
                damage_notes=form.cleaned_data["damage_notes"],
                return_remarks=form.cleaned_data["return_remarks"],
                return_photo=form.cleaned_data.get("return_photo"),
            )
            messages.success(
                request,
                f"Return recorded for {updated.transaction_reference}. Equipment status: {updated.equipment.get_status_display()}.",
            )
            return redirect("web:borrowing_detail", pk=updated.pk)
        except (ValidationError, PermissionDenied) as exc:
            msg = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)

    return render(
        request,
        "returns/process_return.html",
        {"borrowing": borrowing, "form": form},
    )


@staff_operator_required
def return_history_view(request):
    qs = get_authorized_borrowings_queryset(
        request.user,
        BorrowingTransaction.objects.select_related(
            "borrower", "equipment", "equipment__location", "issuing_custodian", "return_processor"
        ),
    ).filter(status=BorrowingTransaction.Status.RETURNED)

    q = (request.GET.get("q") or "").strip()
    damage_filter = request.GET.get("damage") or ""
    if q:
        qs = qs.filter(
            Q(transaction_reference__icontains=q)
            | Q(equipment__name__icontains=q)
            | Q(equipment__asset_code__icontains=q)
            | Q(borrower__username__icontains=q)
            | Q(borrower__first_name__icontains=q)
            | Q(borrower__last_name__icontains=q)
        )
    if damage_filter == "yes":
        qs = qs.filter(damage_reported=True)
    elif damage_filter == "no":
        qs = qs.filter(damage_reported=False)

    paginator = Paginator(qs.order_by("-actual_return_at"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "returns/history.html",
        {"page_obj": page_obj, "filters": {"q": q, "damage": damage_filter}},
    )


@staff_operator_required
def overdue_list_view(request):
    sync_overdue_transactions()
    qs = get_authorized_borrowings_queryset(
        request.user,
        BorrowingTransaction.objects.select_related(
            "borrower", "equipment", "equipment__location", "issuing_custodian"
        ),
    ).filter(status=BorrowingTransaction.Status.OVERDUE)

    q = (request.GET.get("q") or "").strip()
    location_id = request.GET.get("location") or ""
    if q:
        qs = qs.filter(
            Q(transaction_reference__icontains=q)
            | Q(equipment__name__icontains=q)
            | Q(equipment__asset_code__icontains=q)
            | Q(borrower__username__icontains=q)
            | Q(borrower__first_name__icontains=q)
            | Q(borrower__last_name__icontains=q)
        )
    if location_id:
        qs = qs.filter(equipment__location_id=location_id)

    paginator = Paginator(qs.order_by("expected_return_at"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "borrowing/overdue_list.html",
        {
            "page_obj": page_obj,
            "locations": Location.objects.filter(is_active=True),
            "filters": {"q": q, "location": location_id},
        },
    )


@staff_operator_required
def send_reminder_view(request, pk):
    if request.method == "POST":
        try:
            send_return_reminder(borrowing_id=pk, actor=request.user)
            messages.success(request, "Return reminder notification sent to borrower.")
        except (ValidationError, PermissionDenied) as exc:
            msg = " ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            messages.error(request, msg)
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url:
        return redirect(next_url)
    return redirect("web:overdue_list")
