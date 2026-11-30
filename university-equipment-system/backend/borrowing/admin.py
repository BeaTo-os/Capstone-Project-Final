from django.contrib import admin

from borrowing.models import BorrowingTransaction


@admin.register(BorrowingTransaction)
class BorrowingTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_reference",
        "equipment",
        "borrower",
        "quantity",
        "issued_at",
        "expected_return_at",
        "actual_return_at",
        "status",
    )
    list_filter = ("status", "damage_reported", "equipment__category", "equipment__location")
    search_fields = (
        "transaction_reference",
        "reservation__reference_number",
        "equipment__asset_code",
        "borrower__username",
    )
    readonly_fields = ("transaction_reference", "created_at", "updated_at")
