from rest_framework import serializers

from reports.models import AuditLog, SystemSetting


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.SerializerMethodField()
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_username",
            "actor_name",
            "action",
            "target_model",
            "target_id",
            "target_label",
            "previous_value",
            "new_value",
            "remarks",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_username(self, obj: AuditLog) -> str:
        return obj.actor.username if obj.actor else "system"

    def get_actor_name(self, obj: AuditLog) -> str:
        return obj.actor.display_name if obj.actor else "System"


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = [
            "id",
            "institution_name",
            "default_max_borrow_days",
            "return_reminder_hours_before",
            "allow_borrower_qr_scan",
            "require_approval_for_reservations",
            "support_email",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]
