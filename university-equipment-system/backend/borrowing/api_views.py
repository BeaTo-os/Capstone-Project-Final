from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsCustodianOrAdmin, get_authorized_borrowings_queryset
from borrowing.models import BorrowingTransaction
from borrowing.serializers import (
    BorrowingTransactionSerializer,
    IssueEquipmentSerializer,
    ProcessReturnSerializer,
)
from borrowing.services import (
    issue_equipment,
    process_return,
    send_return_reminder,
    sync_overdue_transactions,
)
from notifications.serializers import NotificationSerializer


class BorrowingTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BorrowingTransaction.objects.none()
    serializer_class = BorrowingTransactionSerializer
    filterset_fields = ["status", "borrower", "equipment", "damage_reported"]
    search_fields = [
        "transaction_reference",
        "reservation__reference_number",
        "equipment__name",
        "equipment__asset_code",
        "borrower__username",
        "borrower__first_name",
        "borrower__last_name",
        "borrower__university_id",
    ]
    ordering_fields = ["issued_at", "expected_return_at", "actual_return_at", "status"]

    def get_permissions(self):
        if self.action in {"issue", "return_equipment", "remind"}:
            return [IsCustodianOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BorrowingTransaction.objects.none()
        sync_overdue_transactions()
        base = BorrowingTransaction.objects.select_related(
            "reservation",
            "borrower",
            "equipment",
            "equipment__category",
            "equipment__location",
            "issuing_custodian",
            "return_processor",
        ).all()
        qs = get_authorized_borrowings_queryset(self.request.user, base)
        overdue_only = self.request.query_params.get("overdue_only")
        if overdue_only and overdue_only.lower() in {"1", "true", "yes"}:
            qs = qs.filter(status=BorrowingTransaction.Status.OVERDUE)
        return qs

    @extend_schema(request=IssueEquipmentSerializer, responses={201: BorrowingTransactionSerializer})
    @action(detail=False, methods=["post"])
    def issue(self, request):
        serializer = IssueEquipmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            borrowing = issue_equipment(
                reservation_id=serializer.validated_data["reservation_id"],
                custodian=request.user,
                expected_return_at=serializer.validated_data["expected_return_at"],
                condition_before_release=serializer.validated_data.get("condition_before_release"),
                accessories_included=serializer.validated_data.get("accessories_included", ""),
                release_remarks=serializer.validated_data.get("release_remarks", ""),
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(
            BorrowingTransactionSerializer(borrowing, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(request=ProcessReturnSerializer, responses={200: BorrowingTransactionSerializer})
    @action(
        detail=True,
        methods=["post"],
        url_path="return",
        parser_classes=[MultiPartParser, FormParser, JSONParser],
    )
    def return_equipment(self, request, pk=None):
        borrowing = self.get_object()
        serializer = ProcessReturnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = process_return(
                borrowing_id=borrowing.id,
                custodian=request.user,
                condition_on_return=serializer.validated_data["condition_on_return"],
                missing_accessories=serializer.validated_data.get("missing_accessories", ""),
                damage_reported=serializer.validated_data.get("damage_reported", False),
                damage_notes=serializer.validated_data.get("damage_notes", ""),
                return_remarks=serializer.validated_data.get("return_remarks", ""),
                return_photo=serializer.validated_data.get("return_photo"),
            )
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(
            BorrowingTransactionSerializer(updated, context={"request": request}).data
        )

    @action(detail=False, methods=["get"])
    def overdue(self, request):
        qs = self.get_queryset().filter(status=BorrowingTransaction.Status.OVERDUE)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @extend_schema(responses={200: NotificationSerializer})
    @action(detail=True, methods=["post"])
    def remind(self, request, pk=None):
        borrowing = self.get_object()
        try:
            notif = send_return_reminder(borrowing_id=borrowing.id, actor=request.user)
        except DjangoPermissionDenied as exc:
            raise PermissionDenied(str(exc))
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)
        return Response(NotificationSerializer(notif).data)
