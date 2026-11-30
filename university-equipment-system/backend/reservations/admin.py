from django.contrib import admin

from reservations.models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        "reference_number",
        "equipment",
        "borrower",
        "quantity",
        "requested_start",
        "requested_end",
        "status",
        "submitted_at",
    )
    list_filter = ("status", "equipment__category", "equipment__location")
    search_fields = ("reference_number", "equipment__asset_code", "equipment__name", "borrower__username")
    readonly_fields = ("reference_number", "submitted_at", "updated_at")
