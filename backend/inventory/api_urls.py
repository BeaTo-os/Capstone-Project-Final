from django.urls import include, path
from rest_framework.routers import DefaultRouter

from inventory.api_views import (
    CategoryViewSet,
    EquipmentViewSet,
    LocationViewSet,
    QRLookupAPIView,
)

router = DefaultRouter()
router.register(r"categories", CategoryViewSet, basename="api-categories")
router.register(r"locations", LocationViewSet, basename="api-locations")
router.register(r"equipment", EquipmentViewSet, basename="api-equipment")

urlpatterns = [
    path("equipment/qr-lookup/", QRLookupAPIView.as_view(), name="api-equipment-qr-lookup"),
    path("", include(router.urls)),
]
