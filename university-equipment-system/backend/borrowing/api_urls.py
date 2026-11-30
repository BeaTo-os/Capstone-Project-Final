from django.urls import include, path
from rest_framework.routers import DefaultRouter

from borrowing.api_views import BorrowingTransactionViewSet

router = DefaultRouter()
router.register(r"borrowings", BorrowingTransactionViewSet, basename="api-borrowings")

urlpatterns = [
    path("", include(router.urls)),
]
