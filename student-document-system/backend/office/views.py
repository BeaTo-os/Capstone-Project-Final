import json

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from accounts.models import Profile
from catalog.models import DocumentRequirement, DocumentType
from records.models import DocumentRequest, ReleaseRecord, RequestHistory, RequestStatus

from .forms import (
    AssignForm,
    DocumentRequirementModalForm,
    DocumentTypeForm,
    OfficeLoginForm,
    ProcessingNoteForm,
    RejectForm,
    ReleaseForm,
    ReleaseReadyForm,
    ReviewForm,
    StaffForm,
    StudentForm,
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
        queryset = scope_requests_for_user(DocumentRequest.objects.all(), self.request.user)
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
        processing_by_type = list(
            queryset.filter(status=RequestStatus.FOR_PROCESSING)
            .values("document_type__name")
            .annotate(total=Count("id"))
            .order_by("-total")
        )
        total_requests = queryset.count()
        divisor = total_requests or 1
        status_summary = [
            {
                "key": key,
                "label": label,
                "count": status_counts.get(key, 0),
                "percent": round((status_counts.get(key, 0) * 100) / divisor),
            }
            for key, label in RequestStatus.CHOICES
        ]
        type_counts = {
            row["document_type"]: row["total"]
            for row in queryset.values("document_type").annotate(total=Count("id"))
        }
        requests_by_type = [
            {
                "name": document_type.name,
                "count": type_counts.get(document_type.pk, 0),
                "percent": round((type_counts.get(document_type.pk, 0) * 100) / divisor),
            }
            for document_type in DocumentType.objects.filter(is_active=True).order_by("name")
        ]
        requests_by_type.sort(key=lambda row: (-row["count"], row["name"]))
        recent = queryset.select_related("student", "student__profile", "document_type")
        query = self.request.GET.get("q", "").strip()
        status_filter = self.request.GET.get("status", "").strip()
        if query:
            recent = recent.filter(
                Q(request_number__icontains=query)
                | Q(student__first_name__icontains=query)
                | Q(student__last_name__icontains=query)
                | Q(student__username__icontains=query)
                | Q(student__profile__student_number__icontains=query)
            )
        if status_filter:
            recent = recent.filter(status=status_filter)
        context.update(
            {
                "today": timezone.localtime(),
                "total_requests": total_requests,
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
                "staff_count": User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN]).count(),
                "recent_requests": recent[:8],
                "query": query,
                "current_status": status_filter,
                "status_choices": RequestStatus.CHOICES,
                "status_summary": status_summary,
                "requests_by_type": requests_by_type,
                "processing_queue": queryset.filter(status=RequestStatus.FOR_PROCESSING).select_related(
                    "student", "document_type", "assigned_to"
                )[:8],
                "processing_by_type": processing_by_type,
                "recent_activities": RequestHistory.objects.select_related(
                    "request",
                    "request__document_type",
                    "performed_by",
                ).order_by("-created_at")[:8],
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
        queryset = User.objects.filter(role=User.Role.STUDENT).select_related("profile").prefetch_related(
            Prefetch(
                "document_requests",
                queryset=DocumentRequest.objects.select_related("document_type").order_by("-submitted_at"),
            )
        )
        query = self.request.GET.get("q", "").strip()
        course = self.request.GET.get("course", "").strip()
        year_level = self.request.GET.get("year_level", "").strip()
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(profile__middle_name__icontains=query)
                | Q(profile__student_number__icontains=query)
            )
        if course:
            queryset = queryset.filter(profile__course=course)
        if year_level:
            queryset = queryset.filter(profile__year_level=year_level)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "")
        context["current_course"] = self.request.GET.get("course", "")
        context["current_year_level"] = self.request.GET.get("year_level", "")
        context["courses"] = (
            User.objects.filter(role=User.Role.STUDENT)
            .exclude(profile__course="")
            .values_list("profile__course", flat=True)
            .distinct()
            .order_by("profile__course")
        )
        context["year_levels"] = Profile.YearLevel.choices
        return context


class StudentCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/student_form.html"
    form_class = StudentForm
    success_url = reverse_lazy("office:students")
    active_page = "students"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_create"] = True
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Student account created.")
        if self.request.POST.get("modal") == "1":
            self.object = form.save()
            return redirect("office:students")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not add this student. Check the form fields.")
        listing = StudentListView()
        listing.setup(self.request)
        listing.object_list = listing.get_queryset()
        context = listing.get_context_data()
        context["edit_form"] = form
        context["open_edit_modal"] = True
        context["open_create_modal"] = True
        return render(self.request, "office/students.html", context)


class StudentDetailView(StaffRequiredMixin, DetailView):
    template_name = "office/student_detail.html"
    context_object_name = "student"
    active_page = "students"

    def get(self, request, *args, **kwargs):
        return redirect("office:students")

    def get_queryset(self):
        return User.objects.filter(role=User.Role.STUDENT).select_related("profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["requests"] = self.object.document_requests.select_related("document_type")[:20]
        context["year_levels"] = Profile.YearLevel.choices
        return context


class StudentUpdateView(AdminRequiredMixin, UpdateView):
    template_name = "office/student_form.html"
    form_class = StudentForm
    context_object_name = "student"
    active_page = "students"

    def get_queryset(self):
        return User.objects.filter(role=User.Role.STUDENT).select_related("profile")

    def get_success_url(self):
        if self.request.POST.get("modal") == "1" and self.request.POST.get("next") != "detail":
            return reverse("office:students")
        return reverse("office:student-detail", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Student information updated.")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not update this student. Check the form fields.")
        if self.request.POST.get("next") == "detail":
            detail = StudentDetailView()
            detail.setup(self.request, pk=self.object.pk)
            detail.object = self.object
            context = detail.get_context_data(object=self.object)
            template = "office/student_detail.html"
        else:
            listing = StudentListView()
            listing.setup(self.request)
            listing.object_list = listing.get_queryset()
            context = listing.get_context_data()
            template = "office/students.html"
        context["edit_form"] = form
        context["edit_next"] = self.request.POST.get("next") or "list"
        context["open_edit_modal"] = True
        return render(self.request, template, context)


class StudentDeactivateView(AdminRequiredMixin, View):
    def post(self, request, pk):
        student = get_object_or_404(User, pk=pk, role=User.Role.STUDENT)
        activate = request.POST.get("activate") == "1"
        student.is_active = activate
        student.save(update_fields=["is_active"])
        if activate:
            messages.success(request, "Student account reactivated.")
        else:
            messages.success(request, "Student account deactivated. Request history was kept.")
        return redirect("office:students")


class StaffListView(AdminRequiredMixin, ListView):
    template_name = "office/staff.html"
    context_object_name = "staff_members"
    paginate_by = 15
    active_page = "staff"

    def get_queryset(self):
        queryset = (
            User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN])
            .select_related("profile")
            .prefetch_related(
                Prefetch(
                    "assigned_document_requests",
                    queryset=DocumentRequest.objects.select_related("document_type", "student").order_by("-submitted_at"),
                )
            )
        )
        query = self.request.GET.get("q", "").strip()
        role = self.request.GET.get("role", "").strip()
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(profile__middle_name__icontains=query)
                | Q(profile__employee_id__icontains=query)
                | Q(email__icontains=query)
            )
        if role in {User.Role.STAFF, User.Role.ADMIN}:
            queryset = queryset.filter(role=role)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "")
        context["current_role"] = self.request.GET.get("role", "")
        return context


class StaffCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/staff_form.html"
    form_class = StaffForm
    success_url = reverse_lazy("office:staff")
    active_page = "staff"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_create"] = True
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Staff account created.")
        if self.request.POST.get("modal") == "1":
            self.object = form.save()
            return redirect("office:staff")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not add this staff account. Check the form fields.")
        listing = StaffListView()
        listing.setup(self.request)
        listing.object_list = listing.get_queryset()
        context = listing.get_context_data()
        context["edit_form"] = form
        context["open_edit_modal"] = True
        context["open_create_modal"] = True
        return render(self.request, "office/staff.html", context)


class StaffDetailView(AdminRequiredMixin, DetailView):
    template_name = "office/staff_detail.html"
    context_object_name = "person"
    active_page = "staff"

    def get(self, request, *args, **kwargs):
        return redirect("office:staff")

    def get_queryset(self):
        return User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN]).select_related("profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["assigned_requests"] = self.object.assigned_document_requests.select_related("document_type", "student")[:20]
        return context


class StaffUpdateView(AdminRequiredMixin, UpdateView):
    template_name = "office/staff_form.html"
    form_class = StaffForm
    context_object_name = "person"
    active_page = "staff"

    def get_queryset(self):
        return User.objects.filter(role__in=[User.Role.STAFF, User.Role.ADMIN]).select_related("profile")

    def get_success_url(self):
        if self.request.POST.get("modal") == "1":
            return reverse("office:staff")
        return reverse("office:staff-detail", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Staff information updated.")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not update this staff account. Check the form fields.")
        listing = StaffListView()
        listing.setup(self.request)
        listing.object_list = listing.get_queryset()
        context = listing.get_context_data()
        context["edit_form"] = form
        context["open_edit_modal"] = True
        return render(self.request, "office/staff.html", context)


class StaffDeactivateView(AdminRequiredMixin, View):
    def post(self, request, pk):
        person = get_object_or_404(User, pk=pk, role__in=[User.Role.STAFF, User.Role.ADMIN])
        activate = request.POST.get("activate") == "1"
        if person.is_administrator() and not activate:
            messages.error(request, "Administrator accounts cannot be deactivated.")
            return redirect("office:staff")
        if person.pk == request.user.pk and not activate:
            messages.error(request, "You cannot deactivate your own account.")
            return redirect("office:staff")
        person.is_active = activate
        person.save(update_fields=["is_active"])
        if activate:
            messages.success(request, "Staff account reactivated.")
        else:
            messages.success(request, "Staff account deactivated. Assignment history was kept.")
        return redirect("office:staff")


class DocumentTypeListView(AdminRequiredMixin, ListView):
    """Unified Document Catalog list (document types + requirements summary)."""

    template_name = "office/document_types.html"
    context_object_name = "document_types"
    paginate_by = 15
    active_page = "document_catalog"

    def get_queryset(self):
        queryset = (
            DocumentType.objects.prefetch_related("requirements")
            .annotate(
                requirement_count=Count("requirements", distinct=True),
                request_count=Count("requests", distinct=True),
            )
            .order_by("name")
        )
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query)
                | Q(code__icontains=query)
                | Q(description__icontains=query)
                | Q(requirements__name__icontains=query)
            ).distinct()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "")
        return context


def _posted_requirements(post):
    names = post.getlist("requirement_name")
    descriptions = post.getlist("requirement_description")
    flags = post.getlist("requirement_mandatory")
    rows = []
    for index, name in enumerate(names):
        cleaned = (name or "").strip()
        if not cleaned:
            continue
        description = descriptions[index] if index < len(descriptions) else ""
        flag = flags[index] if index < len(flags) else "1"
        rows.append(
            {
                "name": cleaned,
                "description": (description or "").strip(),
                "mandatory": flag == "1",
            }
        )
    return rows


def _save_new_requirements(document_type, post):
    created = 0
    existing = document_type.requirements.count()
    for offset, row in enumerate(_posted_requirements(post), start=1):
        if document_type.requirements.filter(name__iexact=row["name"]).exists():
            continue
        DocumentRequirement.objects.create(
            document_type=document_type,
            name=row["name"],
            description=row["description"],
            is_mandatory=row["mandatory"],
            display_order=existing + offset,
        )
        created += 1
    return created


class DocumentTypeCreateView(AdminRequiredMixin, CreateView):
    template_name = "office/document_type_form.html"
    form_class = DocumentTypeForm
    active_page = "document_catalog"

    def form_valid(self, form):
        self.object = form.save()
        created = _save_new_requirements(self.object, self.request.POST)
        if self.request.POST.get("modal") == "1":
            messages.success(self.request, "Document type created.")
            return redirect("office:document-types")
        if created:
            messages.success(self.request, "Document type created.")
        else:
            messages.success(self.request, "Document type created. You can add requirements below.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not add this document type. Check the form fields.")
        listing = DocumentTypeListView()
        listing.setup(self.request)
        listing.object_list = listing.get_queryset()
        context = listing.get_context_data()
        context["edit_form"] = form
        context["open_edit_modal"] = True
        context["open_create_modal"] = True
        context["pending_requirements"] = _posted_requirements(self.request.POST)
        return render(self.request, "office/document_types.html", context)

    def get_success_url(self):
        return reverse("office:document-type-detail", args=[self.object.pk])


class DocumentTypeDetailView(AdminRequiredMixin, DetailView):
    template_name = "office/document_type_detail.html"
    model = DocumentType
    context_object_name = "document_type"
    active_page = "document_catalog"

    def get(self, request, *args, **kwargs):
        return redirect("office:document-types")

    def get_queryset(self):
        return DocumentType.objects.prefetch_related("requirements")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["requirements"] = self.object.requirements.all()
        context["request_count"] = self.object.requests.count()
        context["requirement_form"] = DocumentRequirementModalForm(initial={"is_mandatory": True})
        return context


class DocumentTypeUpdateView(AdminRequiredMixin, UpdateView):
    template_name = "office/document_type_form.html"
    form_class = DocumentTypeForm
    model = DocumentType
    active_page = "document_catalog"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["requirements"] = self.object.requirements.all()
        context["requirement_form"] = DocumentRequirementModalForm(initial={"is_mandatory": True})
        return context

    def form_valid(self, form):
        messages.success(self.request, "Document type updated.")
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.POST.get("modal") != "1":
            return super().form_invalid(form)
        messages.error(self.request, "Could not update this document type. Check the form fields.")
        if self.request.POST.get("next") == "detail":
            detail = DocumentTypeDetailView()
            detail.setup(self.request, pk=self.object.pk)
            detail.object = self.object
            context = detail.get_context_data(object=self.object)
            template = "office/document_type_detail.html"
        else:
            listing = DocumentTypeListView()
            listing.setup(self.request)
            listing.object_list = listing.get_queryset()
            context = listing.get_context_data()
            template = "office/document_types.html"
        context["edit_form"] = form
        context["edit_next"] = self.request.POST.get("next") or "list"
        context["open_edit_modal"] = True
        return render(self.request, template, context)

    def get_success_url(self):
        if self.request.POST.get("modal") == "1" and self.request.POST.get("next") != "detail":
            return reverse("office:document-types")
        return reverse("office:document-type-detail", args=[self.object.pk])


class DocumentTypeArchiveView(AdminRequiredMixin, View):
    def post(self, request, pk):
        document_type = get_object_or_404(DocumentType, pk=pk)
        restore = request.POST.get("restore") == "1"
        document_type.is_active = restore
        document_type.save(update_fields=["is_active", "updated_at"])
        if restore:
            messages.success(request, "Document type is available again.")
        else:
            messages.success(request, "Document type deactivated. Existing requests were kept.")
        return redirect("office:document-types")


class DocumentTypeDeleteView(AdminRequiredMixin, View):
    def post(self, request, pk):
        document_type = get_object_or_404(DocumentType, pk=pk)
        if document_type.requests.exists():
            document_type.is_active = False
            document_type.save(update_fields=["is_active", "updated_at"])
            messages.success(
                request,
                "Document type deleted from the catalog. Existing requests were kept and the type is now unavailable.",
            )
            return redirect("office:document-types")
        document_type.delete()
        messages.success(request, "Document type deleted.")
        return redirect("office:document-types")


def _requirement_next_url(request, document_type_id: int) -> str:
    next_url = (request.POST.get("next") or "").strip()
    if next_url.startswith("/"):
        return next_url
    return reverse("office:document-type-detail", args=[document_type_id])


class DocumentRequirementListView(AdminRequiredMixin, View):
    """Legacy Requirements list → Document Catalog."""

    def get(self, request, *args, **kwargs):
        document_type_id = request.GET.get("document_type", "").strip()
        if document_type_id.isdigit():
            return redirect("office:document-type-detail", pk=int(document_type_id))
        return redirect("office:document-types")


class DocumentRequirementCreateView(AdminRequiredMixin, View):
    """POST creates a requirement for a document type (modal). GET redirects to catalog."""

    def get(self, request, *args, **kwargs):
        document_type_id = request.GET.get("document_type", "").strip()
        if document_type_id.isdigit() and DocumentType.objects.filter(pk=document_type_id).exists():
            return redirect("office:document-type-detail", pk=int(document_type_id))
        return redirect("office:document-types")

    def post(self, request, *args, **kwargs):
        # Prefer nested URL pk; fall back to POST document_type for legacy.
        document_type_id = kwargs.get("pk") or request.POST.get("document_type")
        document_type = get_object_or_404(DocumentType, pk=document_type_id)
        form = DocumentRequirementModalForm(request.POST)
        if form.is_valid():
            requirement = form.save(commit=False)
            requirement.document_type = document_type
            try:
                requirement.full_clean()
                requirement.save()
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc))
            else:
                messages.success(request, f'Requirement "{requirement.name}" added.')
        else:
            messages.error(request, "Could not add requirement. Check the form fields.")
        return redirect(_requirement_next_url(request, document_type.pk))


class DocumentRequirementDetailView(AdminRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        requirement = get_object_or_404(DocumentRequirement.objects.select_related("document_type"), pk=pk)
        return redirect("office:document-type-detail", pk=requirement.document_type_id)


class DocumentRequirementUpdateView(AdminRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        requirement = get_object_or_404(DocumentRequirement, pk=pk)
        return redirect("office:document-type-detail", pk=requirement.document_type_id)

    def post(self, request, pk, *args, **kwargs):
        requirement = get_object_or_404(DocumentRequirement, pk=pk)
        form = DocumentRequirementModalForm(request.POST, instance=requirement)
        if form.is_valid():
            try:
                updated = form.save(commit=False)
                updated.full_clean()
                updated.save()
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc))
            else:
                messages.success(request, f'Requirement "{updated.name}" updated.')
        else:
            messages.error(request, "Could not update requirement. Check the form fields.")
        return redirect(_requirement_next_url(request, requirement.document_type_id))


class DocumentRequirementDeleteView(AdminRequiredMixin, View):
    def post(self, request, pk):
        requirement = get_object_or_404(DocumentRequirement, pk=pk)
        document_type_id = requirement.document_type_id
        name = requirement.name
        requirement.delete()
        messages.success(request, f'Requirement "{name}" deleted.')
        return redirect(_requirement_next_url(request, document_type_id))


DOCUMENT_MANAGEMENT_STAGES = {
    "all": {
        "label": "All Requests",
        "statuses": None,
        "actions": set(),
        "action_label": "View",
        "admin_only": False,
    },
    "triage": {
        "label": "Assign",
        "statuses": [RequestStatus.SUBMITTED],
        "actions": {"assign"},
        "action_label": "Assign",
        "admin_only": True,
    },
    "verification": {
        "label": "For Verification",
        "statuses": [RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION],
        "actions": {
            "start_verification",
            "accept",
            "reject",
            "check_requirement",
            "return_for_correction",
        },
        "action_label": "Verify",
        "admin_only": False,
    },
    "processing": {
        "label": "For Processing",
        "statuses": [RequestStatus.FOR_PROCESSING],
        "actions": {"remark", "mark_ready", "start_processing"},
        "action_label": "Process",
        "admin_only": False,
    },
    "ready": {
        "label": "Ready for Release",
        "statuses": [RequestStatus.READY_FOR_RELEASE],
        "actions": {"release"},
        "action_label": "Release",
        "admin_only": False,
    },
    "released": {
        "label": "Released Record",
        "statuses": [RequestStatus.RELEASED],
        "actions": set(),
        "action_label": "View",
        "admin_only": False,
    },
}


def visible_management_stages(user):
    """Admin: All Requests + Assign + Released Record. Staff: workflow stages without Assign."""
    if user.is_administrator():
        return {
            key: DOCUMENT_MANAGEMENT_STAGES[key]
            for key in ("all", "triage", "released")
            if key in DOCUMENT_MANAGEMENT_STAGES
        }
    return {
        key: meta
        for key, meta in DOCUMENT_MANAGEMENT_STAGES.items()
        if not meta.get("admin_only")
    }


def scope_requests_for_user(queryset, user):
    """Administrators see all; records personnel see assigned requests only."""
    if user.is_administrator():
        return queryset
    if user.is_records_staff():
        return queryset.filter(assigned_to=user)
    return queryset.none()


def resolve_management_stage(raw: str) -> str:
    stage = (raw or "all").strip().lower()
    if stage in {"requests", "registry"}:
        return "all"
    if stage in DOCUMENT_MANAGEMENT_STAGES:
        return stage
    return "all"


class DocumentManagementView(StaffRequiredMixin, ListView):
    template_name = "office/document_management.html"
    context_object_name = "requests"
    paginate_by = 15
    active_page = "document_management"

    def get_stage(self) -> str:
        stage = resolve_management_stage(self.request.GET.get("stage", "all"))
        stages = visible_management_stages(self.request.user)
        if stage not in stages:
            return "all"
        return stage

    def get_queryset(self):
        queryset = scope_requests_for_user(
            DocumentRequest.objects.select_related(
                "student",
                "student__profile",
                "document_type",
                "assigned_to",
            ),
            self.request.user,
        )
        stage = self.get_stage()
        stage_statuses = DOCUMENT_MANAGEMENT_STAGES[stage]["statuses"]
        if stage_statuses is not None:
            queryset = queryset.filter(status__in=stage_statuses)
            # Triage shows Submitted requests that still need routing (or reassignment).
            if stage == "triage":
                queryset = queryset.filter(status=RequestStatus.SUBMITTED)
        elif self.request.GET.get("status"):
            status = self.request.GET.get("status")
            # Released requests are listed under the Released Record tab, not the status filter.
            if status and status != RequestStatus.RELEASED:
                queryset = queryset.filter(status=status)

        query = self.request.GET.get("q", "").strip()
        document_type_id = self.request.GET.get("document_type", "").strip()
        student_query = self.request.GET.get("student", "").strip()
        ordering = self.request.GET.get("sort", "-submitted_at")
        allowed_sorts = {
            "submitted_at",
            "-submitted_at",
            "request_number",
            "-request_number",
            "status",
            "-status",
        }
        if ordering not in allowed_sorts:
            ordering = "-submitted_at"

        if query:
            queryset = queryset.filter(
                Q(request_number__icontains=query)
                | Q(student__username__icontains=query)
                | Q(student__first_name__icontains=query)
                | Q(student__last_name__icontains=query)
                | Q(student__profile__student_number__icontains=query)
            )
        if document_type_id.isdigit():
            queryset = queryset.filter(document_type_id=document_type_id)
        if student_query:
            queryset = queryset.filter(
                Q(student__username__icontains=student_query)
                | Q(student__first_name__icontains=student_query)
                | Q(student__last_name__icontains=student_query)
                | Q(student__profile__student_number__icontains=student_query)
            )
        return queryset.order_by(ordering)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stage = self.get_stage()
        stages = visible_management_stages(self.request.user)
        base = scope_requests_for_user(DocumentRequest.objects.all(), self.request.user)
        tab_counts = {
            "all": base.count(),
            "triage": DocumentRequest.objects.filter(status=RequestStatus.SUBMITTED).count()
            if self.request.user.is_administrator()
            else 0,
            "verification": base.filter(
                status__in=[RequestStatus.SUBMITTED, RequestStatus.UNDER_VERIFICATION]
            ).count(),
            "processing": base.filter(status=RequestStatus.FOR_PROCESSING).count(),
            "ready": base.filter(status=RequestStatus.READY_FOR_RELEASE).count(),
            "released": base.filter(status=RequestStatus.RELEASED).count(),
        }
        is_admin = self.request.user.is_administrator()
        status_choices = [
            choice for choice in RequestStatus.CHOICES if choice[0] != RequestStatus.RELEASED
        ]
        context.update(
            {
                "status_choices": status_choices,
                "current_status": self.request.GET.get("status", ""),
                "query": self.request.GET.get("q", ""),
                "current_document_type": self.request.GET.get("document_type", ""),
                "student_query": self.request.GET.get("student", ""),
                "current_sort": self.request.GET.get("sort", "-submitted_at"),
                "document_types": DocumentType.objects.all(),
                "current_stage": stage,
                "stage_meta": DOCUMENT_MANAGEMENT_STAGES[stage],
                "stages": stages,
                "tab_counts": tab_counts,
                "show_status_filter": stage == "all",
                "is_admin": is_admin,
                "show_search_filters": False,
                "show_sort_filter": False,
                "action_label": (
                    "Assign"
                    if is_admin and stage != "released"
                    else DOCUMENT_MANAGEMENT_STAGES[stage]["action_label"]
                ),
            }
        )
        return context


# Backwards-compatible aliases / redirects for old bookmarks.
class RequestListView(StaffRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        params = request.GET.copy()
        params.setdefault("stage", "all")
        return redirect(f"{reverse('office:document-management')}?{params.urlencode()}")


class VerificationQueueView(StaffRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        return redirect(f"{reverse('office:document-management')}?stage=verification")


class ProcessingQueueView(StaffRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        return redirect(f"{reverse('office:document-management')}?stage=processing")


class RequestDetailView(StaffRequiredMixin, View):
    active_page = "document_management"
    actions_by_stage = {key: meta["actions"] for key, meta in DOCUMENT_MANAGEMENT_STAGES.items()}

    def get_object(self):
        document_request = get_object_or_404(
            DocumentRequest.objects.select_related(
                "student",
                "student__profile",
                "document_type",
                "assigned_to",
                "release_record",
                "release_record__released_by",
            ).prefetch_related(
                "attachments",
                "history__performed_by",
                "assignments__staff",
                "document_type__requirements",
                "requirement_checks__requirement",
                "requirement_checks__checked_by",
            ),
            pk=self.kwargs["pk"],
        )
        user = self.request.user
        # Administrators may open any request to assign (triage) or monitor status.
        if user.is_administrator():
            return document_request
        if document_request.staff_can_handle(user):
            return document_request
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied("This request is assigned to another staff member.")

    def _stage(self, request, document_request=None) -> str:
        raw = (request.POST.get("stage") or request.GET.get("stage") or request.GET.get("from") or "").strip()
        # Map legacy from= values.
        aliases = {
            "requests": "all",
            "registry": "all",
            "ready_for_release": "ready",
        }
        stage = resolve_management_stage(aliases.get(raw, raw))
        if document_request and stage == "all":
            # Keep monitoring view when explicitly opened from All Requests.
            return "all"
        if document_request and stage not in DOCUMENT_MANAGEMENT_STAGES:
            return "all"
        return stage

    def _verification_started(self, request, document_request) -> bool:
        if document_request.status == RequestStatus.UNDER_VERIFICATION:
            return True
        messages.error(
            request,
            "Start verification first before reviewing requirements or updating status.",
        )
        return False

    def _detail_redirect(self, pk, stage: str):
        url = reverse("office:request-detail", args=[pk])
        return redirect(f"{url}?stage={stage}")

    def get(self, request, pk):
        return render(request, "office/request_detail.html", self._context(request, self.get_object()))

    def post(self, request, pk):
        document_request = self.get_object()
        stage = self._stage(request, document_request)
        action = request.POST.get("action")
        allowed_actions = self.actions_by_stage.get(stage, set())
        if action not in allowed_actions:
            messages.error(
                request,
                "That action is not allowed in this Document Management stage.",
            )
            return self._detail_redirect(document_request.pk, stage)
        try:
            if action != "assign" and request.user.is_administrator():
                raise ValidationError(
                    "Administrators assign and monitor requests only. "
                    "Verification, processing, and release are for the assigned records personnel."
                )
            if action == "start_verification":
                if document_request.status != RequestStatus.SUBMITTED:
                    raise ValidationError("Only submitted requests can start verification.")
                document_request.transition(
                    new_status=RequestStatus.UNDER_VERIFICATION,
                    user=request.user,
                    notes="Verification started.",
                )
                messages.success(request, "Verification started.")
            elif action == "accept":
                if not self._verification_started(request, document_request):
                    return self._detail_redirect(document_request.pk, stage)
                form = ReviewForm(request.POST)
                if form.is_valid():
                    if not document_request.mandatory_requirements_complete():
                        messages.error(
                            request,
                            "Mark all required items complete before verifying this request.",
                        )
                    else:
                        document_request.transition(
                            new_status=RequestStatus.FOR_PROCESSING,
                            user=request.user,
                            notes=form.cleaned_data.get("notes") or "Requirements verified.",
                        )
                        messages.success(request, "Request verified and moved to processing.")
                        return self._detail_redirect(document_request.pk, "processing")
            elif action == "reject":
                if not self._verification_started(request, document_request):
                    return self._detail_redirect(document_request.pk, stage)
                form = RejectForm(request.POST)
                if form.is_valid():
                    document_request.transition(
                        new_status=RequestStatus.REJECTED,
                        user=request.user,
                        notes=form.cleaned_data["notes"],
                    )
                    messages.success(request, "Request rejected.")
                    return self._detail_redirect(document_request.pk, "all")
                messages.error(request, "A rejection reason is required.")
            elif action == "return_for_correction":
                if not self._verification_started(request, document_request):
                    return self._detail_redirect(document_request.pk, stage)
                form = RejectForm(request.POST)
                if form.is_valid():
                    document_request.return_for_correction(
                        user=request.user,
                        notes=form.cleaned_data["notes"],
                    )
                    messages.success(request, "Request returned to the student for corrections.")
                else:
                    messages.error(request, "Remarks are required when returning a request for correction.")
            elif action == "check_requirement":
                if not self._verification_started(request, document_request):
                    return self._detail_redirect(document_request.pk, stage)
                requirement = get_object_or_404(
                    DocumentRequirement,
                    pk=request.POST.get("requirement_id"),
                    document_type=document_request.document_type,
                )
                document_request.set_requirement_check(
                    requirement=requirement,
                    is_complete=request.POST.get("is_complete") == "1",
                    user=request.user,
                    remarks=request.POST.get("remarks", ""),
                )
                messages.success(request, "Requirement check updated.")
            elif action == "start_processing":
                if document_request.status != RequestStatus.FOR_PROCESSING:
                    raise ValidationError("Only processing-stage requests can be started.")
                document_request.add_remark(
                    user=request.user,
                    notes=request.POST.get("notes") or "Processing started.",
                )
                messages.success(request, "Processing started.")
            elif action == "mark_ready":
                if document_request.status != RequestStatus.FOR_PROCESSING:
                    raise ValidationError("Only processing-stage requests can be marked ready.")
                ready_form = ReleaseReadyForm(request.POST)
                if not ready_form.is_valid():
                    messages.error(
                        request,
                        "Release instructions are required before marking this request ready.",
                    )
                    return self._detail_redirect(document_request.pk, "processing")
                document_request.transition(
                    new_status=RequestStatus.READY_FOR_RELEASE,
                    user=request.user,
                    notes=ready_form.cleaned_data["notes"].strip(),
                )
                messages.success(request, "Request moved to Ready for Release.")
                return self._detail_redirect(document_request.pk, "ready")
            elif action == "assign":
                if not request.user.is_administrator():
                    raise ValidationError("Only administrators can assign requests.")
                if stage != "triage":
                    raise ValidationError("Staff assignment is only available in Assign.")
                form = AssignForm(request.POST)
                if form.is_valid():
                    document_request.assign_to(
                        staff=form.cleaned_data["staff"],
                        assigned_by=request.user,
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Request assigned to records personnel.")
                    return self._detail_redirect(document_request.pk, "verification")
            elif action == "remark":
                form = ProcessingNoteForm(request.POST)
                if form.is_valid() and form.cleaned_data.get("notes"):
                    if document_request.status != RequestStatus.FOR_PROCESSING:
                        raise ValidationError("Processing remarks are only allowed in the processing stage.")
                    document_request.add_remark(user=request.user, notes=form.cleaned_data["notes"])
                    messages.success(request, "Processing note saved.")
                else:
                    messages.error(request, "Enter a processing note before saving.")
            elif action == "release":
                if document_request.status != RequestStatus.READY_FOR_RELEASE:
                    raise ValidationError("Only ready requests can be released.")
                form = ReleaseForm(request.POST)
                if form.is_valid():
                    document_request.record_release(
                        staff=request.user,
                        recipient_name=form.cleaned_data["recipient_name"],
                        delivery_method=form.cleaned_data["delivery_method"],
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Release recorded.")
                    return redirect(f"{reverse('office:document-management')}?stage=released")
                messages.error(request, "Please complete the release details.")
        except Exception as exc:
            messages.error(request, str(exc))
        return self._detail_redirect(document_request.pk, stage)

    def _context(self, request, document_request):
        unread_count = 0
        if request.user.is_authenticated:
            from notifications.models import Notification

            unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
        document_request.requirement_checks.filter(is_complete=True).exclude(remarks="").update(remarks="")
        checks = {item.requirement_id: item for item in document_request.requirement_checks.all()}
        requirement_rows = [
            {"requirement": requirement, "check": checks.get(requirement.id)}
            for requirement in document_request.document_type.requirements.all()
        ]
        stage = self._stage(request, document_request)
        # Keep stage/status aligned so wrong-tab actions stay hidden.
        status = document_request.status
        if stage == "triage" and status != RequestStatus.SUBMITTED:
            stage = "all"
        elif stage == "verification" and status not in {
            RequestStatus.SUBMITTED,
            RequestStatus.UNDER_VERIFICATION,
        }:
            stage = "all"
        elif stage == "processing" and status != RequestStatus.FOR_PROCESSING:
            stage = "all"
        elif stage == "ready" and status != RequestStatus.READY_FOR_RELEASE:
            stage = "all"

        is_admin = request.user.is_administrator()
        can_handle = document_request.staff_can_handle(request.user)
        can_verify = can_handle and status in {
            RequestStatus.SUBMITTED,
            RequestStatus.UNDER_VERIFICATION,
        }
        can_process = can_handle and status == RequestStatus.FOR_PROCESSING
        can_release = can_handle and status == RequestStatus.READY_FOR_RELEASE
        is_released = status == RequestStatus.RELEASED
        can_assign = is_admin and status == RequestStatus.SUBMITTED
        # Admin monitors on every stage; clerks use All Requests for search/tracking shortcuts.
        show_monitoring_panel = is_admin or stage == "all"

        return {
            "document_request": document_request,
            "requirement_rows": requirement_rows,
            "review_form": ReviewForm(),
            "processing_note_form": ProcessingNoteForm(),
            "reject_form": RejectForm(),
            "release_ready_form": ReleaseReadyForm(),
            "show_stage_label": DOCUMENT_MANAGEMENT_STAGES[stage]["label"].casefold()
            != RequestStatus.LABELS.get(status, status).casefold(),
            "assign_form": AssignForm(),
            "release_form": ReleaseForm(
                student_name=document_request.student.get_full_name() or document_request.student.username
            ),
            "active_page": "document_management",
            "current_stage": stage,
            "stage_meta": DOCUMENT_MANAGEMENT_STAGES[stage],
            "is_all_stage": stage == "all",
            "is_triage": stage == "triage" and can_assign,
            "is_verification": stage == "verification" and can_verify,
            "is_processing": stage == "processing" and can_process,
            "is_ready": stage == "ready" and can_release,
            "is_released": is_released,
            "show_monitoring_panel": show_monitoring_panel,
            "can_verify": can_verify,
            "can_process": can_process,
            "can_release": can_release,
            "can_assign": can_assign,
            "is_admin": is_admin,
            "verification_started": status == RequestStatus.UNDER_VERIFICATION,
            "requirements_ready": document_request.mandatory_requirements_complete(),
            "back_url": f"{reverse('office:document-management')}?stage={stage}",
            "back_label": "Back",
            "unread_count": unread_count,
            "status": RequestStatus,
        }


class ReleaseListView(StaffRequiredMixin, ListView):
    template_name = "office/releases.html"
    context_object_name = "releases"
    paginate_by = 15
    active_page = "releases"

    def get_queryset(self):
        queryset = ReleaseRecord.objects.select_related(
            "request",
            "request__student",
            "request__student__profile",
            "request__document_type",
            "released_by",
        )
        query = self.request.GET.get("q", "").strip()
        method = self.request.GET.get("method", "").strip()
        if query:
            queryset = queryset.filter(
                Q(request__request_number__icontains=query)
                | Q(recipient_name__icontains=query)
                | Q(request__student__username__icontains=query)
                | Q(request__student__profile__student_number__icontains=query)
            )
        if method:
            queryset = queryset.filter(delivery_method=method)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "")
        context["current_method"] = self.request.GET.get("method", "")
        context["delivery_methods"] = ReleaseRecord.DeliveryMethod.choices
        return context


class ReleaseDetailView(StaffRequiredMixin, DetailView):
    template_name = "office/release_detail.html"
    context_object_name = "release"
    active_page = "releases"

    def get_queryset(self):
        return ReleaseRecord.objects.select_related(
            "request",
            "request__student",
            "request__student__profile",
            "request__document_type",
            "released_by",
        )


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
        released = queryset.filter(
            status=RequestStatus.RELEASED,
            submitted_at__isnull=False,
            released_at__isnull=False,
        )
        turnaround = released.annotate(
            duration=ExpressionWrapper(F("released_at") - F("submitted_at"), output_field=DurationField())
        ).aggregate(average=Avg("duration"), total=Count("id"))
        average_turnaround_label = "No released requests yet"
        average_hours = None
        if turnaround["average"] is not None:
            total_hours = turnaround["average"].total_seconds() / 3600
            average_hours = round(total_hours, 1)
            if total_hours >= 48:
                average_turnaround_label = f"{round(total_hours / 24, 1)} days"
            else:
                average_turnaround_label = f"{average_hours} hours"
        context.update(
            {
                "by_type": by_type,
                "status_counts": status_counts,
                "total_requests": queryset.count(),
                "released_for_turnaround": turnaround["total"] or 0,
                "average_hours": average_hours,
                "average_turnaround_label": average_turnaround_label,
                "chart_labels": json.dumps([row["document_type__name"] or "Unknown" for row in by_type] or ["None"]),
                "chart_counts": json.dumps([row["total"] for row in by_type] or [0]),
            }
        )
        return context


class SettingsView(StaffRequiredMixin, View):
    """Legacy /settings/ — profile edits live under Staff."""

    def get(self, request):
        if request.user.is_administrator():
            return redirect("office:staff-edit", pk=request.user.pk)
        return redirect("office:dashboard")

    def post(self, request):
        return self.get(request)
