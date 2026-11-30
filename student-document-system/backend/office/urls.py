from django.urls import path

from . import views

app_name = "office"

urlpatterns = [
    path("login/", views.OfficeLoginView.as_view(), name="login"),
    path("logout/", views.OfficeLogoutView.as_view(), name="logout"),
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("students/", views.StudentListView.as_view(), name="students"),
    path("students/new/", views.StudentCreateView.as_view(), name="student-create"),
    path("students/<int:pk>/", views.StudentDetailView.as_view(), name="student-detail"),
    path("students/<int:pk>/edit/", views.StudentUpdateView.as_view(), name="student-edit"),
    path("students/<int:pk>/status/", views.StudentDeactivateView.as_view(), name="student-status"),
    path("staff/", views.StaffListView.as_view(), name="staff"),
    path("staff/new/", views.StaffCreateView.as_view(), name="staff-create"),
    path("staff/<int:pk>/", views.StaffDetailView.as_view(), name="staff-detail"),
    path("staff/<int:pk>/edit/", views.StaffUpdateView.as_view(), name="staff-edit"),
    path("staff/<int:pk>/status/", views.StaffDeactivateView.as_view(), name="staff-status"),
    path("document-types/", views.DocumentTypeListView.as_view(), name="document-types"),
    path("document-types/new/", views.DocumentTypeCreateView.as_view(), name="document-type-create"),
    path("document-types/<int:pk>/", views.DocumentTypeDetailView.as_view(), name="document-type-detail"),
    path("document-types/<int:pk>/edit/", views.DocumentTypeUpdateView.as_view(), name="document-type-edit"),
    path("document-types/<int:pk>/archive/", views.DocumentTypeArchiveView.as_view(), name="document-type-archive"),
    path("document-types/<int:pk>/delete/", views.DocumentTypeDeleteView.as_view(), name="document-type-delete"),
    path(
        "document-types/<int:pk>/requirements/add/",
        views.DocumentRequirementCreateView.as_view(),
        name="requirement-add",
    ),
    path("requirements/", views.DocumentRequirementListView.as_view(), name="requirements"),
    path("requirements/new/", views.DocumentRequirementCreateView.as_view(), name="requirement-create"),
    path("requirements/<int:pk>/", views.DocumentRequirementDetailView.as_view(), name="requirement-detail"),
    path("requirements/<int:pk>/edit/", views.DocumentRequirementUpdateView.as_view(), name="requirement-edit"),
    path("requirements/<int:pk>/delete/", views.DocumentRequirementDeleteView.as_view(), name="requirement-delete"),
    path("document-management/", views.DocumentManagementView.as_view(), name="document-management"),
    # Legacy routes kept as redirects so old bookmarks and tests still resolve.
    path("requests/", views.RequestListView.as_view(), name="requests"),
    path("requests/verification/", views.VerificationQueueView.as_view(), name="verification"),
    path("requests/processing/", views.ProcessingQueueView.as_view(), name="processing"),
    path("requests/<int:pk>/", views.RequestDetailView.as_view(), name="request-detail"),
    path("releases/", views.ReleaseListView.as_view(), name="releases"),
    path("releases/<int:pk>/", views.ReleaseDetailView.as_view(), name="release-detail"),
    path("reports/", views.ReportsView.as_view(), name="reports"),
    path("settings/", views.SettingsView.as_view(), name="settings"),
]
