from django.urls import include, path
from rest_framework.routers import DefaultRouter

from reservations.api_views import ReservationViewSet

router = DefaultRouter()
router.register(r"reservations", ReservationViewSet, basename="api-reservations")

urlpatterns = [
    path("", include(router.urls)),
]
