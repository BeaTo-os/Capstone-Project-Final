from rest_framework import serializers

from accounts.permissions import can_custodian_manage_equipment
from inventory.models import Category, Equipment, Location


class CategorySerializer(serializers.ModelSerializer):
    equipment_count = serializers.IntegerField(source="equipment_items.count", read_only=True)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "code",
            "description",
            "is_active",
            "equipment_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "equipment_count"]


class LocationSerializer(serializers.ModelSerializer):
    location_type_display = serializers.CharField(
        source="get_location_type_display", read_only=True
    )
    full_label = serializers.CharField(read_only=True)
    equipment_count = serializers.IntegerField(source="equipment_items.count", read_only=True)

    class Meta:
        model = Location
        fields = [
            "id",
            "name",
            "code",
            "building",
            "room_number",
            "location_type",
            "location_type_display",
            "full_label",
            "description",
            "is_active",
            "equipment_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "full_label", "equipment_count", "created_at", "updated_at"]


class EquipmentSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_code = serializers.CharField(source="category.code", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)
    location_label = serializers.CharField(source="location.full_label", read_only=True)
    condition_display = serializers.CharField(source="get_condition_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    registered_by_name = serializers.CharField(source="registered_by.display_name", read_only=True)
    assigned_custodian_name = serializers.SerializerMethodField()
    is_reservable = serializers.BooleanField(read_only=True)
    can_manage = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = [
            "id",
            "name",
            "asset_code",
            "serial_number",
            "category",
            "category_name",
            "category_code",
            "brand",
            "model",
            "description",
            "location",
            "location_name",
            "location_label",
            "laboratory_or_office",
            "total_quantity",
            "available_quantity",
            "condition",
            "condition_display",
            "status",
            "status_display",
            "acquisition_date",
            "acquisition_cost",
            "image",
            "qr_identifier",
            "qr_code_image",
            "registered_by",
            "registered_by_name",
            "assigned_custodian",
            "assigned_custodian_name",
            "is_active",
            "is_reservable",
            "can_manage",
            "deactivated_at",
            "deactivation_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "qr_identifier",
            "qr_code_image",
            "registered_by",
            "deactivated_at",
            "created_at",
            "updated_at",
        ]

    def get_assigned_custodian_name(self, obj: Equipment) -> str | None:
        return obj.assigned_custodian.display_name if obj.assigned_custodian else None

    def get_can_manage(self, obj: Equipment) -> bool:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return can_custodian_manage_equipment(request.user, obj)

    def validate_serial_number(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def validate(self, attrs):
        total_qty = attrs.get("total_quantity", getattr(self.instance, "total_quantity", 1))
        avail_qty = attrs.get("available_quantity", getattr(self.instance, "available_quantity", total_qty))
        if total_qty < 1:
            raise serializers.ValidationError({"total_quantity": "Total quantity must be at least 1."})
        if avail_qty > total_qty:
            raise serializers.ValidationError(
                {"available_quantity": "Available quantity cannot exceed total quantity."}
            )
        return attrs


class EquipmentActionReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")
