from django.contrib import admin

from .models import DocumentRequirement, DocumentType


class DocumentRequirementInline(admin.TabularInline):
    model = DocumentRequirement
    extra = 1


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "processing_days", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    prepopulated_fields = {"code": ("name",)}
    inlines = [DocumentRequirementInline]


@admin.register(DocumentRequirement)
class DocumentRequirementAdmin(admin.ModelAdmin):
    list_display = ("name", "document_type", "is_mandatory", "display_order")
    list_filter = ("is_mandatory", "document_type")
    search_fields = ("name",)
