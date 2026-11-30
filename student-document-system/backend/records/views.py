from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsAdministrator,
    IsRecordsStaff,
    IsRecordsStaffOrAdmin,
    IsRequestOwnerOrStaff,
    IsStudent,
)

from .filters import DocumentRequestFilter
from .models import DocumentRequest, ReleaseRecord, RequestStatus
from .serializers import (
    AssignSerializer,
    DocumentRequestCreateSerializer,
    DocumentRequestDetailSerializer,
    DocumentRequestListSerializer,
    ReleaseCreateSerializer,
    ReleaseRecordSerializer,
    ReportSummarySerializer,
    RequestAttachmentSerializer,
    RequestHistorySerializer,
    ReturnForCorrectionSerializer,
    StatusUpdateSerializer,
    VerifySerializer,
)


class DocumentRequestViewSet(viewsets.ModelViewSet):
    queryset = DocumentRequest.objects.all()
    permission_classes = [IsAuthenticated, IsRequestOwnerOrStaff]
    filterset_class = DocumentRequestFilter
    search_fields = ["request_number", "purpose", "student__username", "student__profile__student_number"]
    ordering_fields = ["submitted_at", "updated_at", "status"]
    http_method_names = ["get", "post", "head", "options"]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get_queryset(self):
        queryset = DocumentRequest.objects.select_related(
            "student",
            "student__profile",
            "document_type",
            "assigned_to",
            "release_record",
        ).prefetch_related(
            "attachments",
            "history__performed_by",
            "assignments__staff",
            "document_type__requirements",
        )
        user = self.request.user
        if getattr(self, "swagger_fake_view", False) or not user.is_authenticated:
            return queryset.none()
        if user.is_administrator():
            return queryset
        if user.is_records_staff():
            # Records personnel only work on requests assigned to them.
            return queryset.filter(assigned_to=user)
        return queryset.filter(student=user)

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentRequestCreateSerializer
        if self.action == "retrieve":
            return DocumentRequestDetailSerializer
        return DocumentRequestListSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsStudent()]
        if self.action == "assign":
            return [IsAdministrator()]
        if self.action in {"verify", "update_status", "release", "return_for_correction"}:
            return [IsRecordsStaff()]
        if self.action in {"resubmit", "attachments"}:
            return [IsStudent(), IsRequestOwnerOrStaff()]
        return [IsAuthenticated(), IsRequestOwnerOrStaff()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request = serializer.save()
        return Response(
            DocumentRequestDetailSerializer(document_request, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def attachments(self, request, pk=None):
        document_request = self.get_object()
        serializer = RequestAttachmentSerializer(
            data=request.data,
            context={"request": request, "document_request": document_request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        document_request = self.get_object()
        serializer = RequestHistorySerializer(document_request.history.all(), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsRecordsStaff])
    def verify(self, request, pk=None):
        document_request = self.get_object()
        serializer = VerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if document_request.status == RequestStatus.SUBMITTED:
            document_request.transition(
                new_status=RequestStatus.UNDER_VERIFICATION,
                user=request.user,
                notes="Verification started.",
            )
        if serializer.validated_data["decision"] == "accept":
            document_request.transition(
                new_status=RequestStatus.FOR_PROCESSING,
                user=request.user,
                notes=serializer.validated_data.get("notes") or "Requirements complete.",
            )
        else:
            document_request.transition(
                new_status=RequestStatus.REJECTED,
                user=request.user,
                notes=serializer.validated_data["notes"],
            )
        return Response(DocumentRequestDetailSerializer(document_request, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsRecordsStaff], url_path="status")
    def update_status(self, request, pk=None):
        document_request = self.get_object()
        serializer = StatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request.transition(
            new_status=serializer.validated_data["status"],
            user=request.user,
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(DocumentRequestDetailSerializer(document_request, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAdministrator])
    def assign(self, request, pk=None):
        document_request = self.get_object()
        serializer = AssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request.assign_to(
            staff=serializer.validated_data["staff_id"],
            assigned_by=request.user,
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(DocumentRequestDetailSerializer(document_request, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def resubmit(self, request, pk=None):
        document_request = self.get_object()
        document_request.resubmit_corrections(user=request.user)
        return Response(DocumentRequestDetailSerializer(document_request, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsRecordsStaff],
        url_path="return-for-correction",
    )
    def return_for_correction(self, request, pk=None):
        document_request = self.get_object()
        serializer = ReturnForCorrectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document_request.return_for_correction(
            user=request.user,
            notes=serializer.validated_data["notes"],
        )
        return Response(DocumentRequestDetailSerializer(document_request, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsRecordsStaff])
    def release(self, request, pk=None):
        document_request = self.get_object()
        serializer = ReleaseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        release = document_request.record_release(
            staff=request.user,
            recipient_name=serializer.validated_data["recipient_name"],
            delivery_method=serializer.validated_data["delivery_method"],
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(ReleaseRecordSerializer(release).data, status=status.HTTP_201_CREATED)


class ReleaseRecordViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ReleaseRecordSerializer
    permission_classes = [IsRecordsStaffOrAdmin]
    queryset = ReleaseRecord.objects.select_related("request", "released_by")
    search_fields = ["request__request_number", "recipient_name"]
    filterset_fields = ["delivery_method"]


class ReportSummaryView(APIView):
    permission_classes = [IsRecordsStaffOrAdmin]
    serializer_class = ReportSummarySerializer

    def get(self, request):
        queryset = DocumentRequest.objects.all()
        status_rows = queryset.values("status").annotate(total=Count("id"))
        by_status = {row["status"]: row["total"] for row in status_rows}
        pending_queue = queryset.filter(
            status__in=[
                RequestStatus.SUBMITTED,
                RequestStatus.UNDER_VERIFICATION,
                RequestStatus.FOR_PROCESSING,
                RequestStatus.READY_FOR_RELEASE,
            ]
        ).count()
        now = timezone.now()
        released_this_month = queryset.filter(
            status=RequestStatus.RELEASED,
            released_at__year=now.year,
            released_at__month=now.month,
        ).count()
        turnaround = queryset.filter(
            status=RequestStatus.RELEASED,
            submitted_at__isnull=False,
            released_at__isnull=False,
        ).annotate(
            duration=ExpressionWrapper(F("released_at") - F("submitted_at"), output_field=DurationField())
        ).aggregate(average=Avg("duration"))
        average_hours = None
        if turnaround["average"] is not None:
            average_hours = round(turnaround["average"].total_seconds() / 3600, 2)
        return Response(
            {
                "by_status": by_status,
                "pending_queue": pending_queue,
                "released_this_month": released_this_month,
                "average_turnaround_hours": average_hours,
                "total_requests": queryset.count(),
            }
        )
