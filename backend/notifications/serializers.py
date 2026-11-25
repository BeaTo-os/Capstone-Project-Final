from rest_framework import serializers

from notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    notification_type_display = serializers.CharField(
        source="get_notification_type_display", read_only=True
    )
    reservation_reference = serializers.SerializerMethodField()
    borrowing_reference = serializers.SerializerMethodField()
    equipment_asset_code = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id",
            "notification_type",
            "notification_type_display",
            "title",
            "message",
            "related_reservation",
            "reservation_reference",
            "related_borrowing",
            "borrowing_reference",
            "related_equipment",
            "equipment_asset_code",
            "is_read",
            "read_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_reservation_reference(self, obj: Notification) -> str | None:
        return obj.related_reservation.reference_number if obj.related_reservation else None

    def get_borrowing_reference(self, obj: Notification) -> str | None:
        return obj.related_borrowing.transaction_reference if obj.related_borrowing else None

    def get_equipment_asset_code(self, obj: Notification) -> str | None:
        return obj.related_equipment.asset_code if obj.related_equipment else None
