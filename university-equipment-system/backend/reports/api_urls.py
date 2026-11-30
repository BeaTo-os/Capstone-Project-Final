from django.urls import include, path
from rest_framework.routers import DefaultRouter

from reports.api_views import (
    AuditLogViewSet,
    DashboardKPIAPIView,
    ReportsSummaryAPIView,
    SystemSettingAPIView,
)

router = DefaultRouter()
router.register(r"audit-logs", AuditLogViewSet, basename="api-audit-logs")

urlpatterns = [
    path("reports/dashboard/", DashboardKPIAPIView.as_view(), name="api-reports-dashboard"),
    path("reports/summary/", ReportsSummaryAPIView.as_view(), name="api-reports-summary"),
    path("settings/", SystemSettingAPIView.as_view(), name="api-settings"),
    path("", include(router.urls)),
]
