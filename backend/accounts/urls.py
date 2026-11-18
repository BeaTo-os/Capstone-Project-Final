from django.urls import path

from .views import LoginView, LogoutView, MeView, ProfileMeView, RegisterView, StaffListView

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("profile/me/", ProfileMeView.as_view(), name="profile-me"),
    path("staff/", StaffListView.as_view(), name="staff-list"),
]
