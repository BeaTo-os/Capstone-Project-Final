from rest_framework import serializers

from borrowing.models import BorrowingTransaction
from inventory.models import Equipment


class BorrowingTransactionSerializer(serializers.ModelSerializer):
    reservation_reference = serializers.SerializerMethodField()
    borrower_name = serializers.CharField(source="borrower.display_name", read_only=True)
    borrower_username = serializers.CharField(source="borrower.username", read_only=True)
    borrower_university_id = serializers.CharField(source="borrower.university_id", read_only=True)
    equipment_name = serializers.CharField(source="equipment.name", read_only=True)
    equipment_asset_code = serializers.CharField(source="equipment.asset_code", read_only=True)
    equipment_location = serializers.CharField(source="equipment.location.full_label", read_only=True)
    equipment_category = serializers.CharField(source="equipment.category.name", read_only=True)
    issuing_custodian_name = serializers.CharField(
        source="issuing_custodian.display_name", read_only=True
    )
    return_processor_name = serializers.SerializerMethodField()
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    condition_before_release_display = serializers.CharField(
        source="get_condition_before_release_display", read_only=True
    )
    condition_on_return_display = serializers.SerializerMethodField()
    is_overdue = serializers.BooleanField(read_only=True)
    overdue_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = BorrowingTransaction
        fields = [
            "id",
            "transaction_reference",
            "reservation",
            "reservation_reference",
            "borrower",
            "borrower_name",
            "borrower_username",
            "borrower_university_id",
            "equipment",
            "equipment_name",
            "equipment_asset_code",
            "equipment_location",
            "equipment_category",
            "quantity",
            "issued_at",
            "expected_return_at",
            "issuing_custodian",
            "issuing_custodian_name",
            "condition_before_release",
            "condition_before_release_display",
            "accessories_included",
            "release_remarks",
            "status",
            "status_display",
            "is_overdue",
            "overdue_days",
            "actual_return_at",
            "return_processor",
            "return_processor_name",
            "condition_on_return",
            "condition_on_return_display",
            "missing_accessories",
            "damage_reported",
            "damage_notes",
            "return_remarks",
            "return_photo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_reservation_reference(self, obj: BorrowingTransaction) -> str | None:
        return obj.reservation.reference_number if obj.reservation else None

    def get_return_processor_name(self, obj: BorrowingTransaction) -> str | None:
        return obj.return_processor.display_name if obj.return_processor else None

    def get_condition_on_return_display(self, obj: BorrowingTransaction) -> str:
        return obj.get_condition_on_return_display() if obj.condition_on_return else ""


class IssueEquipmentSerializer(serializers.Serializer):
    reservation_id = serializers.IntegerField()
    expected_return_at = serializers.DateTimeField()
    condition_before_release = serializers.ChoiceField(
        choices=Equipment.Condition.choices, required=False
    )
    accessories_included = serializers.CharField(required=False, allow_blank=True, default="")
    release_remarks = serializers.CharField(required=False, allow_blank=True, default="")


class ProcessReturnSerializer(serializers.Serializer):
    condition_on_return = serializers.ChoiceField(choices=Equipment.Condition.choices)
    missing_accessories = serializers.CharField(required=False, allow_blank=True, default="")
    damage_reported = serializers.BooleanField(required=False, default=False)
    damage_notes = serializers.CharField(required=False, allow_blank=True, default="")
    return_remarks = serializers.CharField(required=False, allow_blank=True, default="")
    return_photo = serializers.ImageField(required=False, allow_null=True)
