from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DocumentRequestViewSet, ReleaseRecordViewSet, ReportSummaryView

router = DefaultRouter()
router.register("requests", DocumentRequestViewSet, basename="request")
router.register("releases", ReleaseRecordViewSet, basename="release")

urlpatterns = [
    path("reports/summary/", ReportSummaryView.as_view(), name="report-summary"),
    path("", include(router.urls)),
]
