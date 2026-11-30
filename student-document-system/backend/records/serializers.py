from django.contrib.auth import get_user_model
from rest_framework import serializers

from catalog.serializers import DocumentTypeSerializer

from .models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    RequestHistory,
    StaffAssignment,
)
from .workflow import RequestStatus

User = get_user_model()

RELEASE_INSTRUCTIONS = {
    RequestStatus.READY_FOR_RELEASE: (
        "Your document is ready for release. Bring a valid ID to the Records Office "
        "and present this request number."
    ),
    RequestStatus.RELEASED: "This document has already been released.",
    RequestStatus.REJECTED: "This request was rejected. Read the rejection reason and submit a new request if needed.",
}


class RequestAttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = RequestAttachment
        fields = [
            "id",
            "requirement",
            "file",
            "file_url",
            "original_name",
            "file_size",
            "uploaded_at",
        ]
        read_only_fields = ["id", "original_name", "file_size", "uploaded_at", "file_url"]
        extra_kwargs = {
            "requirement": {"required": False, "allow_null": True},
        }

    def get_file_url(self, obj) -> str | None:
        request = self.context.get("request")
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None

    def create(self, validated_data):
        validated_data["request"] = self.context["document_request"]
        return super().create(validated_data)


class RequestHistorySerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(source="performed_by.get_username", read_only=True)

    class Meta:
        model = RequestHistory
        fields = ["id", "from_status", "to_status", "notes", "performed_by", "performed_by_name", "created_at"]
        read_only_fields = fields


class StaffAssignmentSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source="staff.get_username", read_only=True)

    class Meta:
        model = StaffAssignment
        fields = ["id", "staff", "staff_name", "assigned_by", "notes", "is_active", "assigned_at"]
        read_only_fields = fields


class ReleaseRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReleaseRecord
        fields = [
            "id",
            "request",
            "released_by",
            "recipient_name",
            "delivery_method",
            "notes",
            "released_at",
        ]
        read_only_fields = ["id", "request", "released_by", "released_at"]


class DocumentRequestListSerializer(serializers.ModelSerializer):
    document_type_name = serializers.CharField(source="document_type.name", read_only=True)
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    student_username = serializers.CharField(source="student.get_username", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.get_username", read_only=True)

    class Meta:
        model = DocumentRequest
        fields = [
            "id",
            "request_number",
            "student",
            "student_name",
            "student_username",
            "document_type",
            "document_type_name",
            "copies",
            "purpose",
            "status",
            "assigned_to",
            "assigned_to_name",
            "awaiting_student_correction",
            "submitted_at",
            "updated_at",
        ]
        read_only_fields = fields


class DocumentRequestDetailSerializer(DocumentRequestListSerializer):
    document_type_detail = DocumentTypeSerializer(source="document_type", read_only=True)
    attachments = RequestAttachmentSerializer(many=True, read_only=True)
    history = RequestHistorySerializer(many=True, read_only=True)
    assignments = StaffAssignmentSerializer(many=True, read_only=True)
    release_record = ReleaseRecordSerializer(read_only=True)
    release_instructions = serializers.SerializerMethodField()
    correction_remarks = serializers.SerializerMethodField()
    student_number = serializers.CharField(source="student.profile.student_number", read_only=True)

    class Meta(DocumentRequestListSerializer.Meta):
        fields = DocumentRequestListSerializer.Meta.fields + [
            "document_type_detail",
            "review_notes",
            "correction_remarks",
            "rejection_reason",
            "verified_at",
            "processed_at",
            "ready_at",
            "released_at",
            "rejected_at",
            "attachments",
            "history",
            "assignments",
            "release_record",
            "release_instructions",
            "student_number",
        ]

    def get_release_instructions(self, obj) -> str:
        if obj.status == RequestStatus.READY_FOR_RELEASE and (obj.review_notes or "").strip():
            return obj.review_notes.strip()
        if obj.status == RequestStatus.RELEASED and (obj.review_notes or "").strip():
            # Keep last ready/release notes visible after release when staff entered them.
            default = RELEASE_INSTRUCTIONS.get(obj.status, "")
            return f"{obj.review_notes.strip()} {default}".strip()
        return RELEASE_INSTRUCTIONS.get(obj.status, "Track this request for updates from the Records Office.")

    def get_correction_remarks(self, obj) -> str:
        if obj.awaiting_student_correction and (obj.review_notes or "").strip():
            return obj.review_notes.strip()
        return ""


class DocumentRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequest
        fields = ["document_type", "copies", "purpose"]

    def validate_document_type(self, value):
        if not value.is_active:
            raise serializers.ValidationError("This document type is not available.")
        return value

    def validate_copies(self, value):
        if value < 1:
            raise serializers.ValidationError("At least one copy is required.")
        return value

    def create(self, validated_data):
        return DocumentRequest.create_for_student(
            student=self.context["request"].user,
            document_type=validated_data["document_type"],
            copies=validated_data["copies"],
            purpose=validated_data["purpose"],
        )


class VerifySerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["accept", "reject"])
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["decision"] == "reject" and not attrs.get("notes", "").strip():
            raise serializers.ValidationError({"notes": "A rejection reason is required."})
        return attrs


class ReturnForCorrectionSerializer(serializers.Serializer):
    notes = serializers.CharField()

    def validate_notes(self, value):
        notes = (value or "").strip()
        if not notes:
            raise serializers.ValidationError("Remarks are required when returning a request for correction.")
        return notes


class StatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[choice[0] for choice in RequestStatus.CHOICES])
    notes = serializers.CharField(required=False, allow_blank=True)


class AssignSerializer(serializers.Serializer):
    staff_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.STAFF, is_active=True),
    )
    notes = serializers.CharField(required=False, allow_blank=True)


class ReleaseCreateSerializer(serializers.Serializer):
    recipient_name = serializers.CharField(max_length=150)
    delivery_method = serializers.ChoiceField(choices=ReleaseRecord.DeliveryMethod.choices)
    notes = serializers.CharField(required=False, allow_blank=True)


class ReportSummarySerializer(serializers.Serializer):
    by_status = serializers.DictField(child=serializers.IntegerField())
    pending_queue = serializers.IntegerField()
    released_this_month = serializers.IntegerField()
    average_turnaround_hours = serializers.FloatField(allow_null=True)
    total_requests = serializers.IntegerField()
