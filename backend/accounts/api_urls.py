from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.api_views import (
    ChangePasswordAPIView,
    LoginAPIView,
    LogoutAPIView,
    ProfileAPIView,
    UserViewSet,
)

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="api-users")

urlpatterns = [
    path("auth/login/", LoginAPIView.as_view(), name="api-login"),
    path("auth/logout/", LogoutAPIView.as_view(), name="api-logout"),
    path("auth/profile/", ProfileAPIView.as_view(), name="api-profile"),
    path("auth/change-password/", ChangePasswordAPIView.as_view(), name="api-change-password"),
    path("", include(router.urls)),
]
