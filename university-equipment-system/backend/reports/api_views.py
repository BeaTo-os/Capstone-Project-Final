from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers as drf_serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdministrator, IsCustodianOrAdmin
from reports.models import AuditLog, SystemSetting
from reports.serializers import AuditLogSerializer, SystemSettingSerializer
from reports.services import build_reports_payload, get_dashboard_kpis, log_audit


class DashboardKPISerializer(drf_serializers.Serializer):
    total_equipment = drf_serializers.IntegerField()
    total_units = drf_serializers.IntegerField()
    available_equipment = drf_serializers.IntegerField()
    reserved_equipment = drf_serializers.IntegerField()
    borrowed_equipment = drf_serializers.IntegerField()
    under_maintenance = drf_serializers.IntegerField()
    inactive_equipment = drf_serializers.IntegerField()
    pending_reservations = drf_serializers.IntegerField()
    pending_start_passed = drf_serializers.IntegerField()
    approved_reservations = drf_serializers.IntegerField()
    active_borrowings = drf_serializers.IntegerField()
    overdue_transactions = drf_serializers.IntegerField()
    returns_today = drf_serializers.IntegerField()
    utilization_rate = drf_serializers.FloatField()


class ReportsSummaryResponseSerializer(drf_serializers.Serializer):
    kpis = DashboardKPISerializer()
    inventory_summary = drf_serializers.DictField()
    reservation_summary = drf_serializers.DictField()
    borrowing_summary = drf_serializers.DictField()
    frequently_borrowed = drf_serializers.ListField()
    borrowing_by_borrower = drf_serializers.ListField()


class DashboardKPIAPIView(APIView):
    permission_classes = [IsCustodianOrAdmin]
    serializer_class = DashboardKPISerializer

    @extend_schema(responses={200: DashboardKPISerializer})
    def get(self, request):
        return Response(get_dashboard_kpis(request.user))


class ReportsSummaryAPIView(APIView):
    permission_classes = [IsCustodianOrAdmin]
    serializer_class = ReportsSummaryResponseSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter("date_from", str, required=False),
            OpenApiParameter("date_to", str, required=False),
            OpenApiParameter("category", int, required=False),
            OpenApiParameter("location", int, required=False),
            OpenApiParameter("equipment", int, required=False),
            OpenApiParameter("borrower", int, required=False),
            OpenApiParameter("custodian", int, required=False),
            OpenApiParameter("status", str, required=False),
        ],
        responses={200: ReportsSummaryResponseSerializer},
    )
    def get(self, request):
        payload = build_reports_payload(
            user=request.user,
            date_from=request.query_params.get("date_from"),
            date_to=request.query_params.get("date_to"),
            category_id=request.query_params.get("category"),
            location_id=request.query_params.get("location"),
            equipment_id=request.query_params.get("equipment"),
            borrower_id=request.query_params.get("borrower"),
            custodian_id=request.query_params.get("custodian"),
            status_filter=request.query_params.get("status"),
        )
        return Response(
            {
                "kpis": payload["kpis"],
                "inventory_summary": payload["inventory_summary"],
                "reservation_summary": payload["reservation_summary"],
                "borrowing_summary": payload["borrowing_summary"],
                "frequently_borrowed": payload["frequently_borrowed"],
                "borrowing_by_borrower": payload["borrowing_by_borrower"],
            }
        )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.none()
    serializer_class = AuditLogSerializer
    permission_classes = [IsCustodianOrAdmin]
    filterset_fields = ["action", "target_model", "actor"]
    search_fields = ["action", "target_label", "remarks", "actor__username"]
    ordering_fields = ["created_at", "action"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AuditLog.objects.none()
        qs = AuditLog.objects.select_related("actor").all()
        if self.request.user.is_admin_role:
            return qs
        return qs.filter(
            Q(actor=self.request.user)
            | Q(target_model__in=["Equipment", "Reservation", "BorrowingTransaction"])
        )


class SystemSettingAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = SystemSettingSerializer

    def get_permissions(self):
        if self.request.method in {"GET", "HEAD", "OPTIONS"}:
            return [IsCustodianOrAdmin()]
        return [IsAdministrator()]

    def get_object(self):
        return SystemSetting.get_solo()

    def perform_update(self, serializer):
        updated = serializer.save(updated_by=self.request.user)
        log_audit(
            actor=self.request.user,
            action="SYSTEM_SETTINGS_UPDATED",
            target=updated,
            new_value=SystemSettingSerializer(updated).data,
        )
