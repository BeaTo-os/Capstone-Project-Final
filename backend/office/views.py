import json

from django.contrib import messages
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from catalog.models import DocumentRequirement, DocumentType
from records.models import DocumentRequest, ReleaseRecord, RequestStatus

from .forms import (
    AssignForm,
    DocumentRequirementForm,
    DocumentTypeForm,
    OfficeLoginForm,
    OfficePasswordChangeForm,
    RejectForm,
    ReleaseForm,
    ReviewForm,
    SettingsForm,
    StaffCreateForm,
)
from .mixins import AdminRequiredMixin, StaffRequiredMixin

User = get_user_model()


class OfficeLoginView(LoginView):
    template_name = "office/login.html"
    authentication_form = OfficeLoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if not user.can_process_requests():
            messages.error(self.request, "Students should use the mobile application.")
            return self.form_invalid(form)
        login(self.request, user)
        return redirect("office:dashboard")


class OfficeLogoutView(LogoutView):
    next_page = reverse_lazy("office:login")


class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = "office/dashboard.html"
    active_page = "dashboard"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        queryset = DocumentRequest.objects.all()
        status_counts = {
            row["status"]: row["total"]
            for row in queryset.values("status").annotate(total=Count("id"))
        }
        labels = [label for _, label in RequestStatus.CHOICES]
        keys = [key for key, _ in RequestStatus.CHOICES]
        counts = [status_counts.get(key, 0) for key in keys]
        now = timezone.now()
        released = queryset.filter(status=RequestStatus.RELEASED, submitted_at__isnull=False, released_at__isnull=False)
        turnaround = released.annotate(
            duration=ExpressionWrapper(F("released_at") - F("submitted_at"), output_field=DurationField())
        ).aggregate(average=Avg("duration"))
        average_hours = None
        if turnaround["average"] is not None:
            average_hours = round(turnaround["average"].total_seconds() / 3600, 2)
        context.update(
            {
                "total_requests": queryset.count(),
                "pending_queue": queryset.filter(
                    status__in=[
                        RequestStatus.SUBMITTED,
                        RequestStatus.UNDER_VERIFICATION,
                        RequestStatus.FOR_PROCESSING,
                        RequestStatus.READY_FOR_RELEASE,
                    ]
                ).count(),
                "submitted_count": status_counts.get(RequestStatus.SUBMITTED, 0),
                "verification_count": status_counts.get(RequestStatus.UNDER_VERIFICATION, 0),
                "processing_count": status_counts.get(RequestStatus.FOR_PROCESSING, 0),
                "ready_count": status_counts.get(RequestStatus.READY_FOR_RELEASE, 0),
                "released_count": status_counts.get(RequestStatus.RELEASED, 0),
                "rejected_count": status_counts.get(RequestStatus.REJECTED, 0),
                "released_this_month": queryset.filter(
                    status=RequestStatus.RELEASED,
                    released_at__year=now.year,
                    released_at__month=now.month,
                ).count(),
                "average_hours": average_hours,
                "student_count": User.objects.filter(role=User.Role.STUDENT).count(),
                "staff_count": User.objects.filter(role=User.Role.STAFF).count(),
                "recent_requests": queryset.select_related("student", "document_type")[:8],
                "chart_labels": json.dumps(labels),
                "chart_counts": json.dumps(counts),
            }
        )
        return context


class StudentListView(StaffRequiredMixin, ListView):
    template_name = "office/students.html"
    context_object_name = "students"
    paginate_by = 15
    active_page = "students"

    def get_queryset(self):
        queryset = User.objects.filter(role=User.Role.STUDENT).select_related("profile")
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(profile__student_number__icontains=query)
            )
        return queryset


class StudentDetailView(StaffRequiredMixin, DetailView):
    template_name = "office/student_detail.html"
    context_object_name = "student"
    active_page = "students"

    def get_queryset(self):
        return User.objects.filter(role=User.Role.STUDENT).select_related("profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["requests"] = self.object.document_requests.select_related("document_type")[:20]
        return context


class StaffListView(AdminRequiredMixin, ListView):
    template_name = "office/staff.html"
    context_object_name = "staff_members"
    paginate_by = 15
    active_page = "staff"

    def get_queryset(self):
        return User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN]).select_related("profile")


class StaffCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/staff_form.html"
    form_class = StaffCreateForm
    success_url = reverse_lazy("office:staff")
    active_page = "staff"

    def form_valid(self, form):
        messages.success(self.request, "Staff account created.")
        return super().form_valid(form)


class DocumentTypeListView(StaffRequiredMixin, ListView):
    template_name = "office/document_types.html"
    context_object_name = "document_types"
    queryset = DocumentType.objects.all()
    active_page = "document_types"


class DocumentTypeCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/document_type_form.html"
    form_class = DocumentTypeForm
    success_url = reverse_lazy("office:document-types")
    active_page = "document_types"


class DocumentTypeUpdateView(AdminRequiredMixin, UpdateView):
    template_name = "office/document_type_form.html"
    form_class = DocumentTypeForm
    model = DocumentType
    success_url = reverse_lazy("office:document-types")
    active_page = "document_types"


class DocumentRequirementListView(StaffRequiredMixin, ListView):
    template_name = "office/requirements.html"
    context_object_name = "requirements"
    queryset = DocumentRequirement.objects.select_related("document_type")
    active_page = "requirements"


class DocumentRequirementCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/requirement_form.html"
    form_class = DocumentRequirementForm
    success_url = reverse_lazy("office:requirements")
    active_page = "requirements"


class DocumentRequirementUpdateView(AdminRequiredMixin, UpdateView):
    template_name = "office/requirement_form.html"
    form_class = DocumentRequirementForm
    model = DocumentRequirement
    success_url = reverse_lazy("office:requirements")
    active_page = "requirements"


class RequestListView(StaffRequiredMixin, ListView):
    template_name = "office/requests.html"
    context_object_name = "requests"
    paginate_by = 15
    active_page = "requests"

    def get_queryset(self):
        queryset = DocumentRequest.objects.select_related("student", "student__profile", "document_type", "assigned_to")
        status_filter = self.request.GET.get("status")
        query = self.request.GET.get("q", "").strip()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if query:
            queryset = queryset.filter(
                Q(request_number__icontains=query)
                | Q(student__username__icontains=query)
                | Q(student__profile__student_number__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = RequestStatus.CHOICES
        context["current_status"] = self.request.GET.get("status", "")
        context["query"] = self.request.GET.get("q", "")
        return context


class VerificationQueueView(RequestListView):
    active_page = "verification"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(status__in=[RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION])
        )


class ProcessingQueueView(RequestListView):
    active_page = "processing"

    def get_queryset(self):
        return super().get_queryset().filter(status=RequestStatus.FOR_PROCESSING)


class RequestDetailView(StaffRequiredMixin, View):
    active_page = "requests"

    def get_object(self):
        return get_object_or_404(
            DocumentRequest.objects.select_related(
                "student",
                "student__profile",
                "document_type",
                "assigned_to",
                "release_record",
            ).prefetch_related("attachments", "history__performed_by", "assignments__staff", "document_type__requirements"),
            pk=self.kwargs["pk"],
        )

    def get(self, request, pk):
        return render(request, "office/request_detail.html", self._context(request, self.get_object()))

    def post(self, request, pk):
        document_request = self.get_object()
        action = request.POST.get("action")
        try:
            if action == "start_verification":
                document_request.transition(
                    new_status=RequestStatus.UNDER_VERIFICATION,
                    user=request.user,
                    notes="Verification started.",
                )
                messages.success(request, "Request moved to Under Verification.")
            elif action == "accept":
                form = ReviewForm(request.POST)
                if form.is_valid():
                    if document_request.status == RequestStatus.SUBMITTED:
                        document_request.transition(
                            new_status=RequestStatus.UNDER_VERIFICATION,
                            user=request.user,
                            notes="Verification started.",
                        )
                    document_request.transition(
                        new_status=RequestStatus.FOR_PROCESSING,
                        user=request.user,
                        notes=form.cleaned_data.get("notes") or "Requirements complete.",
                    )
                    messages.success(request, "Request accepted for processing.")
            elif action == "reject":
                form = RejectForm(request.POST)
                if form.is_valid():
                    if document_request.status == RequestStatus.SUBMITTED:
                        document_request.transition(
                            new_status=RequestStatus.UNDER_VERIFICATION,
                            user=request.user,
                            notes="Verification started.",
                        )
                    document_request.transition(
                        new_status=RequestStatus.REJECTED,
                        user=request.user,
                        notes=form.cleaned_data["notes"],
                    )
                    messages.success(request, "Request rejected.")
                else:
                    messages.error(request, "A rejection reason is required.")
            elif action == "mark_ready":
                document_request.transition(
                    new_status=RequestStatus.READY_FOR_RELEASE,
                    user=request.user,
                    notes=request.POST.get("notes", "Ready for release."),
                )
                messages.success(request, "Request is ready for release.")
            elif action == "assign":
                form = AssignForm(request.POST)
                if form.is_valid():
                    document_request.assign_to(
                        staff=form.cleaned_data["staff"],
                        assigned_by=request.user,
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Request assigned.")
            elif action == "release":
                form = ReleaseForm(request.POST)
                if form.is_valid():
                    document_request.record_release(
                        staff=request.user,
                        recipient_name=form.cleaned_data["recipient_name"],
                        delivery_method=form.cleaned_data["delivery_method"],
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Release recorded.")
                else:
                    messages.error(request, "Please complete the release details.")
        except Exception as exc:
            messages.error(request, str(exc))
        return redirect("office:request-detail", pk=document_request.pk)

    def _context(self, request, document_request):
        unread_count = 0
        if request.user.is_authenticated:
            from notifications.models import Notification

            unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
        return {
            "document_request": document_request,
            "review_form": ReviewForm(),
            "reject_form": RejectForm(),
            "assign_form": AssignForm(),
            "release_form": ReleaseForm(),
            "active_page": "requests",
            "unread_count": unread_count,
            "status": RequestStatus,
        }


class ReleaseListView(StaffRequiredMixin, ListView):
    template_name = "office/releases.html"
    context_object_name = "releases"
    paginate_by = 15
    active_page = "releases"
    queryset = ReleaseRecord.objects.select_related("request", "request__student", "request__document_type", "released_by")


class ReportsView(StaffRequiredMixin, TemplateView):
    template_name = "office/reports.html"
    active_page = "reports"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        queryset = DocumentRequest.objects.select_related("document_type")
        by_type = list(
            queryset.values("document_type__name").annotate(total=Count("id")).order_by("-total")
        )
        status_counts = {
            row["status"]: row["total"]
            for row in queryset.values("status").annotate(total=Count("id"))
        }
        context.update(
            {
                "by_type": by_type,
                "status_counts": status_counts,
                "total_requests": queryset.count(),
                "chart_labels": json.dumps([row["document_type__name"] or "Unknown" for row in by_type] or ["None"]),
                "chart_counts": json.dumps([row["total"] for row in by_type] or [0]),
            }
        )
        return context


class SettingsView(StaffRequiredMixin, View):
    active_page = "settings"

    def get(self, request):
        user = request.user
        settings_form = SettingsForm(
            initial={
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "contact_number": user.profile.contact_number,
            }
        )
        return render(
            request,
            "office/settings.html",
            {
                "settings_form": settings_form,
                "password_form": OfficePasswordChangeForm(user),
                "active_page": "settings",
                "unread_count": 0,
            },
        )

    def post(self, request):
        user = request.user
        if request.POST.get("form_name") == "password":
            password_form = OfficePasswordChangeForm(user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password updated.")
                return redirect("office:settings")
            settings_form = SettingsForm(
                initial={
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "email": user.email,
                    "contact_number": user.profile.contact_number,
                }
            )
        else:
            settings_form = SettingsForm(request.POST)
            password_form = OfficePasswordChangeForm(user)
            if settings_form.is_valid():
                user.first_name = settings_form.cleaned_data["first_name"]
                user.last_name = settings_form.cleaned_data["last_name"]
                user.email = settings_form.cleaned_data["email"]
                user.save()
                user.profile.contact_number = settings_form.cleaned_data["contact_number"]
                user.profile.save()
                messages.success(request, "Profile updated.")
                return redirect("office:settings")
        return render(
            request,
            "office/settings.html",
            {
                "settings_form": settings_form,
                "password_form": password_form,
                "active_page": "settings",
                "unread_count": 0,
            },
        )
