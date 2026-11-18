from django.urls import path

from . import views

app_name = "office"

urlpatterns = [
    path("login/", views.OfficeLoginView.as_view(), name="login"),
    path("logout/", views.OfficeLogoutView.as_view(), name="logout"),
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("students/", views.StudentListView.as_view(), name="students"),
    path("students/<int:pk>/", views.StudentDetailView.as_view(), name="student-detail"),
    path("staff/", views.StaffListView.as_view(), name="staff"),
    path("staff/new/", views.StaffCreateView.as_view(), name="staff-create"),
    path("document-types/", views.DocumentTypeListView.as_view(), name="document-types"),
    path("document-types/new/", views.DocumentTypeCreateView.as_view(), name="document-type-create"),
    path("document-types/<int:pk>/edit/", views.DocumentTypeUpdateView.as_view(), name="document-type-edit"),
    path("requirements/", views.DocumentRequirementListView.as_view(), name="requirements"),
    path("requirements/new/", views.DocumentRequirementCreateView.as_view(), name="requirement-create"),
    path("requirements/<int:pk>/edit/", views.DocumentRequirementUpdateView.as_view(), name="requirement-edit"),
    path("requests/", views.RequestListView.as_view(), name="requests"),
    path("requests/verification/", views.VerificationQueueView.as_view(), name="verification"),
    path("requests/processing/", views.ProcessingQueueView.as_view(), name="processing"),
    path("requests/<int:pk>/", views.RequestDetailView.as_view(), name="request-detail"),
    path("releases/", views.ReleaseListView.as_view(), name="releases"),
    path("reports/", views.ReportsView.as_view(), name="reports"),
    path("settings/", views.SettingsView.as_view(), name="settings"),
]
