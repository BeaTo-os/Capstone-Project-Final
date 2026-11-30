from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin

from notifications.models import Notification


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only records personnel and administrators may use the Valex web office."""

    login_url = "office:login"

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.can_process_requests()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("active_page", getattr(self, "active_page", ""))
        context["unread_count"] = Notification.objects.filter(
            user=self.request.user,
            is_read=False,
        ).count()
        return context


class AdminRequiredMixin(StaffRequiredMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_administrator()
