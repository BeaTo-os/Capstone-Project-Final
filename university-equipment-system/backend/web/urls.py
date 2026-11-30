from django.urls import path

from web import views, views_admin, views_inventory, views_transactions

app_name = "web"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.dashboard_view, name="dashboard"),
    path("my-portal/", views.borrower_portal_view, name="borrower_portal"),
    path("profile/", views.profile_view, name="profile"),
    # Inventory, Categories, Locations & QR
    path("inventory/", views_inventory.equipment_list_view, name="equipment_list"),
    path("inventory/create/", views_inventory.equipment_create_view, name="equipment_create"),
    path("inventory/qr-lookup/", views_inventory.equipment_qr_lookup_view, name="equipment_qr_lookup"),
    path("inventory/<int:pk>/", views_inventory.equipment_detail_view, name="equipment_detail"),
    path("inventory/<int:pk>/edit/", views_inventory.equipment_edit_view, name="equipment_edit"),
    path(
        "inventory/<int:pk>/toggle-active/",
        views_inventory.equipment_toggle_active_view,
        name="equipment_toggle_active",
    ),
    path(
        "inventory/<int:pk>/regenerate-qr/",
        views_inventory.equipment_regenerate_qr_view,
        name="equipment_regenerate_qr",
    ),
    path(
        "inventory/<int:pk>/qr-download/",
        views_inventory.equipment_qr_download_view,
        name="equipment_qr_download",
    ),
    path(
        "inventory/<int:pk>/qr-label/",
        views_inventory.equipment_qr_label_view,
        name="equipment_qr_label",
    ),
    path("categories/", views_inventory.categories_view, name="categories"),
    path("categories/<int:pk>/toggle/", views_inventory.category_toggle_view, name="category_toggle"),
    path("locations/", views_inventory.locations_view, name="locations"),
    path("locations/<int:pk>/toggle/", views_inventory.location_toggle_view, name="location_toggle"),
    # Reservations & Approval Queue
    path("reservations/", views_transactions.reservations_list_view, name="reservations_list"),
    path("reservations/approvals/", views_transactions.approval_queue_view, name="approval_queue"),
    path("reservations/<int:pk>/", views_transactions.reservation_detail_view, name="reservation_detail"),
    # Issuance, Borrowing, Returns & Overdue
    path("borrowing/issue/", views_transactions.issuance_queue_view, name="issuance_queue"),
    path(
        "borrowing/issue/<int:reservation_id>/",
        views_transactions.issuance_process_view,
        name="issuance_process",
    ),
    path("borrowing/active/", views_transactions.active_borrowings_view, name="active_borrowings"),
    path("borrowing/overdue/", views_transactions.overdue_list_view, name="overdue_list"),
    path("borrowing/returns/", views_transactions.return_history_view, name="return_history"),
    path("borrowing/<int:pk>/", views_transactions.borrowing_detail_view, name="borrowing_detail"),
    path("borrowing/<int:pk>/return/", views_transactions.return_process_view, name="return_process"),
    path("borrowing/<int:pk>/remind/", views_transactions.send_reminder_view, name="send_reminder"),
    # Users, Notifications, Reports, Audit & Settings
    path("users/borrowers/", views_admin.borrowers_list_view, name="borrowers_list"),
    path("users/custodians/", views_admin.custodians_list_view, name="custodians_list"),
    path("users/create/", views_admin.user_create_view, name="user_create"),
    path("users/<int:pk>/", views_admin.user_detail_view, name="user_detail"),
    path("users/<int:pk>/edit/", views_admin.user_edit_view, name="user_edit"),
    path("users/<int:pk>/toggle-active/", views_admin.user_toggle_active_view, name="user_toggle_active"),
    path("notifications/", views_admin.notifications_list_view, name="notifications_list"),
    path("reports/", views_admin.reports_view, name="reports"),
    path("audit-logs/", views_admin.audit_logs_view, name="audit_logs"),
    path("settings/", views_admin.settings_view, name="settings"),
]
