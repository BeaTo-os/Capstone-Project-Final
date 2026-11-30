from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "display_name", "role", "university_id", "department", "is_active")
    list_filter = ("role", "is_active", "department")
    search_fields = ("username", "first_name", "last_name", "email", "university_id")
    filter_horizontal = ("groups", "user_permissions", "assigned_locations")
    fieldsets = DjangoUserAdmin.fieldsets + (
        (
            "University Equipment Profile",
            {"fields": ("role", "university_id", "department", "phone_number", "assigned_locations")},
        ),
    )
