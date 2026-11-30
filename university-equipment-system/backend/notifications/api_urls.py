from django.urls import include, path
from rest_framework.routers import DefaultRouter

from notifications.api_views import NotificationViewSet

router = DefaultRouter()
router.register(r"notifications", NotificationViewSet, basename="api-notifications")

urlpatterns = [
    path("", include(router.urls)),
]
