from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsCustodianOrAdmin, get_authorized_reservations_queryset
from reservations.models import Reservation
from reservations.serializers import (
    ReservationApproveSerializer,
    ReservationCancelSerializer,
    ReservationCreateSerializer,
    ReservationRejectSerializer,
    ReservationSerializer,
)
from reservations.services import (
    approve_reservation,
    cancel_reservation,
    create_reservation,
    mark_reservation_ready,
    reject_reservation,
)


class ReservationViewSet(viewsets.ModelViewSet):
    queryset = Reservation.objects.none()
    serializer_class = ReservationSerializer
    filterset_fields = ["status", "equipment", "borrower", "equipment__category", "equipment__location"]
    search_fields = [
        "reference_number",
        "purpose",
        "equipment__name",
        "equipment__asset_code",
        "borrower__username",
        "borrower__first_name",
        "borrower__last_name",
        "borrower__university_id",
    ]
    ordering_fields = ["submitted_at", "requested_start", "requested_end", "status"]
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action in {"approve", "reject", "mark_ready"}:
            return [IsCustodianOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Reservation.objects.none()
        base = Reservation.objects.select_related(
            "borrower",
            "equipment",
            "equipment__category",
            "equipment__location",
            "reviewer",
            "cancelled_by",
        ).all()
        return get_authorized_reservations_queryset(self.request.user, base)

    @extend_schema(request=ReservationCreateSerializer, responses={201: ReservationSerializer})
    def create(self, request, *args, **kwargs):
        serializer = ReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reservation = create_reservation(
                borrower=request.user,
                equipment_id=serializer.validated_data["equipment"].id,
                requested_start=serializer.validated_data["requested_start"],
                requested_end=serializer.validated_data["requested_end"],
                purpose=serializer.validated_data["purpose"],
                quantity=serializer.validated_data["quantity"],
            )
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(
            ReservationSerializer(reservation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(request=ReservationApproveSerializer, responses={200: ReservationSerializer})
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        reservation = self.get_object()
        serializer = ReservationApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = approve_reservation(
                reservation_id=reservation.id,
                reviewer=request.user,
                remarks=serializer.validated_data.get("remarks", ""),
                mark_ready=serializer.validated_data.get("mark_ready", False),
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(ReservationSerializer(updated, context={"request": request}).data)

    @extend_schema(request=ReservationRejectSerializer, responses={200: ReservationSerializer})
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        reservation = self.get_object()
        serializer = ReservationRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = reject_reservation(
                reservation_id=reservation.id,
                reviewer=request.user,
                remarks=serializer.validated_data["remarks"],
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(ReservationSerializer(updated, context={"request": request}).data)

    @extend_schema(request=ReservationApproveSerializer, responses={200: ReservationSerializer})
    @action(detail=True, methods=["post"], url_path="mark-ready")
    def mark_ready(self, request, pk=None):
        reservation = self.get_object()
        remarks = (request.data.get("remarks") or "") if isinstance(request.data, dict) else ""
        try:
            updated = mark_reservation_ready(
                reservation_id=reservation.id,
                custodian=request.user,
                remarks=remarks,
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(ReservationSerializer(updated, context={"request": request}).data)

    @extend_schema(request=ReservationCancelSerializer, responses={200: ReservationSerializer})
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        serializer = ReservationCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = cancel_reservation(
                reservation_id=reservation.id,
                actor=request.user,
                reason=serializer.validated_data.get("reason", ""),
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(ReservationSerializer(updated, context={"request": request}).data)
