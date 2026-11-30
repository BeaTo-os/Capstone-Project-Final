from django.contrib import admin

from .models import (
    DocumentRequest,
    ReleaseRecord,
    RequestAttachment,
    RequestHistory,
    RequestRequirementCheck,
    StaffAssignment,
)


class RequestAttachmentInline(admin.TabularInline):
    model = RequestAttachment
    extra = 0
    readonly_fields = ("original_name", "file_size", "uploaded_at")


class RequestHistoryInline(admin.TabularInline):
    model = RequestHistory
    extra = 0
    readonly_fields = ("from_status", "to_status", "notes", "performed_by", "created_at")
    can_delete = False


@admin.register(DocumentRequest)
class DocumentRequestAdmin(admin.ModelAdmin):
    list_display = ("request_number", "student", "document_type", "copies", "status", "assigned_to", "submitted_at")
    list_filter = ("status", "document_type")
    search_fields = ("request_number", "student__username", "student__profile__student_number")
    readonly_fields = (
        "request_number",
        "submitted_at",
        "verified_at",
        "processed_at",
        "ready_at",
        "released_at",
        "rejected_at",
        "created_at",
        "updated_at",
    )
    inlines = [RequestAttachmentInline, RequestHistoryInline]


@admin.register(RequestAttachment)
class RequestAttachmentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "request", "requirement", "file_size", "uploaded_at")
    search_fields = ("original_name", "request__request_number")


@admin.register(RequestHistory)
class RequestHistoryAdmin(admin.ModelAdmin):
    list_display = ("request", "from_status", "to_status", "performed_by", "created_at")
    list_filter = ("to_status",)


@admin.register(StaffAssignment)
class StaffAssignmentAdmin(admin.ModelAdmin):
    list_display = ("request", "staff", "assigned_by", "is_active", "assigned_at")
    list_filter = ("is_active",)


@admin.register(ReleaseRecord)
class ReleaseRecordAdmin(admin.ModelAdmin):
    list_display = ("request", "recipient_name", "delivery_method", "released_by", "released_at")
    list_filter = ("delivery_method",)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RequestRequirementCheck)
class RequestRequirementCheckAdmin(admin.ModelAdmin):
    list_display = ("request", "requirement", "is_complete", "checked_by", "checked_at")
    list_filter = ("is_complete",)
