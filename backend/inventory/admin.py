from django.contrib import admin

from inventory.models import Category, Equipment, Location


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active")
    search_fields = ("name", "code")


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "building", "room_number", "location_type", "is_active")
    search_fields = ("name", "code", "building")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = (
        "asset_code",
        "name",
        "category",
        "location",
        "condition",
        "status",
        "available_quantity",
        "total_quantity",
        "is_active",
    )
    list_filter = ("status", "condition", "is_active", "category", "location")
    search_fields = ("asset_code", "name", "serial_number", "qr_identifier")
    readonly_fields = ("qr_identifier", "qr_code_image", "created_at", "updated_at")
