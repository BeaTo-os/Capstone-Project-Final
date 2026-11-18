import django_filters

from .models import DocumentRequest


class DocumentRequestFilter(django_filters.FilterSet):
    assigned_to = django_filters.CharFilter(method="filter_assigned_to")

    class Meta:
        model = DocumentRequest
        fields = ["status", "document_type", "assigned_to"]

    def filter_assigned_to(self, queryset, name, value):
        if value == "me":
            return queryset.filter(assigned_to=self.request.user)
        return queryset.filter(assigned_to_id=value)
