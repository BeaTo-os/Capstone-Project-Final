from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils.dateparse import parse_datetime
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsAdminOrReadOnly,
    IsCustodianOrAdmin,
    can_custodian_manage_equipment,
    get_authorized_equipment_queryset,
)
from borrowing.models import BorrowingTransaction
from inventory.filters import EquipmentFilter
from inventory.models import Category, Equipment, Location
from inventory.serializers import (
    CategorySerializer,
    EquipmentActionReasonSerializer,
    EquipmentSerializer,
    LocationSerializer,
)
from inventory.services import (
    activate_equipment,
    deactivate_equipment,
    sync_equipment_availability_status,
)
from reports.models import AuditLog, SystemSetting
from reports.services import log_audit
from reservations.models import Reservation
from reservations.services import check_equipment_availability


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code", "description"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "code", "created_at"]


class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code", "building", "room_number"]
    filterset_fields = ["is_active", "location_type", "building"]
    ordering_fields = ["name", "building", "code"]


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.none()
    serializer_class = EquipmentSerializer
    filterset_class = EquipmentFilter
    search_fields = [
        "name",
        "asset_code",
        "serial_number",
        "brand",
        "model",
        "qr_identifier",
        "laboratory_or_office",
        "category__name",
        "location__name",
    ]
    ordering_fields = ["name", "asset_code", "status", "condition", "created_at"]
    http_method_names = ["get", "post", "patch", "put", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve", "availability", "history"}:
            return [IsAuthenticated()]
        return [IsCustodianOrAdmin()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Equipment.objects.none()
        base = Equipment.objects.select_related(
            "category", "location", "registered_by", "assigned_custodian"
        ).all()
        return get_authorized_equipment_queryset(self.request.user, base)

    def perform_create(self, serializer):
        user = self.request.user
        location = serializer.validated_data["location"]
        if user.is_custodian_role and not user.assigned_locations.filter(pk=location.id).exists():
            raise PermissionDenied("Custodians may only register equipment in their authorized locations.")
        assigned_custodian = serializer.validated_data.get("assigned_custodian")
        if assigned_custodian is None and user.is_custodian_role:
            assigned_custodian = user
        equipment = serializer.save(
            registered_by=user,
            assigned_custodian=assigned_custodian,
        )
        sync_equipment_availability_status(equipment)
        log_audit(
            actor=user,
            action="EQUIPMENT_CREATED",
            target=equipment,
            new_value={
                "asset_code": equipment.asset_code,
                "name": equipment.name,
                "condition": equipment.condition,
                "status": equipment.status,
            },
        )

    def perform_update(self, serializer):
        equipment = self.get_object()
        if not can_custodian_manage_equipment(self.request.user, equipment):
            raise PermissionDenied("You are not authorized to modify this equipment.")
        prev = {
            "condition": equipment.condition,
            "status": equipment.status,
            "location": equipment.location_id,
            "is_active": equipment.is_active,
        }
        updated = serializer.save()
        sync_equipment_availability_status(updated)
        log_audit(
            actor=self.request.user,
            action="EQUIPMENT_UPDATED",
            target=updated,
            previous_value=prev,
            new_value={
                "condition": updated.condition,
                "status": updated.status,
                "location": updated.location_id,
                "is_active": updated.is_active,
            },
        )
        if prev["condition"] != updated.condition:
            log_audit(
                actor=self.request.user,
                action="CONDITION_CHANGED",
                target=updated,
                previous_value={"condition": prev["condition"]},
                new_value={"condition": updated.condition},
            )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        equipment = self.get_object()
        if not can_custodian_manage_equipment(request.user, equipment):
            raise PermissionDenied("You are not authorized to deactivate this equipment.")
        serializer = EquipmentActionReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = deactivate_equipment(
                equipment=equipment,
                actor=request.user,
                reason=serializer.validated_data.get("reason", ""),
            )
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(EquipmentSerializer(updated, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        equipment = self.get_object()
        if not can_custodian_manage_equipment(request.user, equipment):
            raise PermissionDenied("You are not authorized to activate this equipment.")
        try:
            updated = activate_equipment(equipment=equipment, actor=request.user)
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(EquipmentSerializer(updated, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="regenerate-qr")
    def regenerate_qr(self, request, pk=None):
        equipment = self.get_object()
        if not can_custodian_manage_equipment(request.user, equipment):
            raise PermissionDenied("You are not authorized to regenerate QR for this equipment.")
        equipment.generate_qr_png(save_model=True)
        log_audit(
            actor=request.user,
            action="QR_REGENERATED",
            target=equipment,
            new_value={"qr_identifier": equipment.qr_identifier},
        )
        return Response(EquipmentSerializer(equipment, context={"request": request}).data)

    @extend_schema(
        parameters=[
            OpenApiParameter("start", str, required=True, description="ISO-8601 start datetime"),
            OpenApiParameter("end", str, required=True, description="ISO-8601 end datetime"),
            OpenApiParameter("quantity", int, required=False, description="Requested quantity (default 1)"),
        ]
    )
    @action(detail=True, methods=["get"])
    def availability(self, request, pk=None):
        equipment = self.get_object()
        start_raw = request.query_params.get("start")
        end_raw = request.query_params.get("end")
        qty_raw = request.query_params.get("quantity", "1")
        if not start_raw or not end_raw:
            raise ValidationError("Query parameters 'start' and 'end' are required.")
        start_dt = parse_datetime(start_raw)
        end_dt = parse_datetime(end_raw)
        if not start_dt or not end_dt:
            raise ValidationError("Invalid ISO-8601 datetime format for 'start' or 'end'.")
        try:
            qty = int(qty_raw)
        except ValueError:
            raise ValidationError("Invalid quantity parameter.")
        try:
            result = check_equipment_availability(
                equipment=equipment,
                requested_start=start_dt,
                requested_end=end_dt,
                quantity=qty,
            )
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(result)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        equipment = self.get_object()
        if not request.user.is_staff_operator:
            raise PermissionDenied("Only custodians and administrators can view full equipment history.")
        reservations = list(
            Reservation.objects.filter(equipment=equipment)
            .select_related("borrower")
            .order_by("-submitted_at")[:25]
            .values(
                "id",
                "reference_number",
                "status",
                "quantity",
                "requested_start",
                "requested_end",
                "borrower__username",
                "borrower__first_name",
                "borrower__last_name",
                "submitted_at",
            )
        )
        borrowings = list(
            BorrowingTransaction.objects.filter(equipment=equipment)
            .select_related("borrower", "issuing_custodian")
            .order_by("-issued_at")[:25]
            .values(
                "id",
                "transaction_reference",
                "status",
                "quantity",
                "issued_at",
                "expected_return_at",
                "actual_return_at",
                "condition_before_release",
                "condition_on_return",
                "damage_reported",
                "borrower__username",
                "borrower__first_name",
                "borrower__last_name",
            )
        )
        audits = list(
            AuditLog.objects.filter(target_model="Equipment", target_id=str(equipment.pk))
            .select_related("actor")
            .order_by("-created_at")[:25]
            .values("id", "action", "actor__username", "remarks", "created_at", "previous_value", "new_value")
        )
        return Response(
            {
                "equipment": EquipmentSerializer(equipment, context={"request": request}).data,
                "reservations": reservations,
                "borrowings": borrowings,
                "audit_logs": audits,
            }
        )


class QRLookupAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter("code", str, required=True, description="QR identifier or asset code")
        ],
        responses={200: EquipmentSerializer},
    )
    def get(self, request):
        settings_obj = SystemSetting.get_solo()
        if request.user.is_borrower_role and not settings_obj.allow_borrower_qr_scan:
            raise PermissionDenied("Borrower QR scanning is currently disabled by system settings.")

        code = (request.query_params.get("code") or "").strip()
        if not code:
            raise ValidationError("Query parameter 'code' is required.")

        equipment = (
            Equipment.objects.select_related("category", "location", "assigned_custodian", "registered_by")
            .filter(Q(qr_identifier__iexact=code) | Q(asset_code__iexact=code))
            .first()
        )
        if equipment is None:
            return Response(
                {"error": True, "message": f"No equipment found matching code '{code}'."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.is_borrower_role and not equipment.is_active:
            return Response(
                {"error": True, "message": "This equipment item is inactive."},
                status=status.HTTP_404_NOT_FOUND,
            )

        payload = EquipmentSerializer(equipment, context={"request": request}).data
        if request.user.is_staff_operator:
            active_borrowings = list(
                BorrowingTransaction.objects.filter(
                    equipment=equipment,
                    status__in=[BorrowingTransaction.Status.ACTIVE, BorrowingTransaction.Status.OVERDUE],
                )
                .select_related("borrower")
                .values(
                    "id",
                    "transaction_reference",
                    "status",
                    "borrower__id",
                    "borrower__username",
                    "borrower__first_name",
                    "borrower__last_name",
                    "issued_at",
                    "expected_return_at",
                )
            )
            pending_or_ready_reservations = list(
                Reservation.objects.filter(
                    equipment=equipment,
                    status__in=[
                        Reservation.Status.PENDING,
                        Reservation.Status.APPROVED,
                        Reservation.Status.READY_FOR_ISSUANCE,
                    ],
                )
                .select_related("borrower")
                .values(
                    "id",
                    "reference_number",
                    "status",
                    "quantity",
                    "requested_start",
                    "requested_end",
                    "borrower__id",
                    "borrower__username",
                    "borrower__first_name",
                    "borrower__last_name",
                )
            )
            payload["active_borrowings"] = active_borrowings
            payload["upcoming_reservations"] = pending_or_ready_reservations
        return Response(payload)
