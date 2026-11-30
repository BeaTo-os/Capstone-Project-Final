from rest_framework import serializers

from inventory.models import Equipment
from reservations.models import Reservation


class ReservationSerializer(serializers.ModelSerializer):
    borrower_name = serializers.CharField(source="borrower.display_name", read_only=True)
    borrower_username = serializers.CharField(source="borrower.username", read_only=True)
    borrower_university_id = serializers.CharField(source="borrower.university_id", read_only=True)
    borrower_department = serializers.CharField(source="borrower.department", read_only=True)
    equipment_name = serializers.CharField(source="equipment.name", read_only=True)
    equipment_asset_code = serializers.CharField(source="equipment.asset_code", read_only=True)
    equipment_location = serializers.CharField(source="equipment.location.full_label", read_only=True)
    equipment_category = serializers.CharField(source="equipment.category.name", read_only=True)
    equipment_condition = serializers.CharField(source="equipment.condition", read_only=True)
    equipment_status = serializers.CharField(source="equipment.status", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    reviewer_name = serializers.SerializerMethodField()
    cancelled_by_name = serializers.SerializerMethodField()
    is_cancellable = serializers.BooleanField(read_only=True)
    is_issuable = serializers.BooleanField(read_only=True)
    borrowing_transaction_id = serializers.SerializerMethodField()
    borrowing_reference = serializers.SerializerMethodField()

    class Meta:
        model = Reservation
        fields = [
            "id",
            "reference_number",
            "borrower",
            "borrower_name",
            "borrower_username",
            "borrower_university_id",
            "borrower_department",
            "equipment",
            "equipment_name",
            "equipment_asset_code",
            "equipment_location",
            "equipment_category",
            "equipment_condition",
            "equipment_status",
            "quantity",
            "submitted_at",
            "requested_start",
            "requested_end",
            "purpose",
            "status",
            "status_display",
            "reviewer",
            "reviewer_name",
            "reviewed_at",
            "review_remarks",
            "cancelled_by",
            "cancelled_by_name",
            "cancelled_at",
            "cancellation_reason",
            "is_cancellable",
            "is_issuable",
            "borrowing_transaction_id",
            "borrowing_reference",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "reference_number",
            "borrower",
            "submitted_at",
            "status",
            "reviewer",
            "reviewed_at",
            "review_remarks",
            "cancelled_by",
            "cancelled_at",
            "cancellation_reason",
            "updated_at",
        ]

    def get_reviewer_name(self, obj: Reservation) -> str | None:
        return obj.reviewer.display_name if obj.reviewer else None

    def get_cancelled_by_name(self, obj: Reservation) -> str | None:
        return obj.cancelled_by.display_name if obj.cancelled_by else None

    def get_borrowing_transaction_id(self, obj: Reservation) -> int | None:
        return obj.borrowing_transaction.id if hasattr(obj, "borrowing_transaction") else None

    def get_borrowing_reference(self, obj: Reservation) -> str | None:
        return (
            obj.borrowing_transaction.transaction_reference
            if hasattr(obj, "borrowing_transaction")
            else None
        )


class ReservationCreateSerializer(serializers.Serializer):
    equipment = serializers.PrimaryKeyRelatedField(queryset=Equipment.objects.all())
    quantity = serializers.IntegerField(min_value=1, default=1)
    requested_start = serializers.DateTimeField()
    requested_end = serializers.DateTimeField()
    purpose = serializers.CharField(min_length=3)

    def validate(self, attrs):
        if attrs["requested_end"] <= attrs["requested_start"]:
            raise serializers.ValidationError(
                {"requested_end": "End date/time must be after start date/time."}
            )
        return attrs


class ReservationApproveSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, default="")
    mark_ready = serializers.BooleanField(required=False, default=False)


class ReservationRejectSerializer(serializers.Serializer):
    remarks = serializers.CharField(min_length=2)


class ReservationCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")
