from django.contrib import admin

from reports.models import AuditLog, SystemSetting


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target_model", "target_label")
    list_filter = ("action", "target_model")
    search_fields = ("target_label", "remarks", "actor__username")
    readonly_fields = (
        "actor",
        "action",
        "target_model",
        "target_id",
        "target_label",
        "previous_value",
        "new_value",
        "remarks",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("institution_name", "default_max_borrow_days", "updated_at")
