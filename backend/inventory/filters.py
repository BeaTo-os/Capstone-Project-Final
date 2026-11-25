import django_filters

from inventory.models import Equipment


class EquipmentFilter(django_filters.FilterSet):
    category = django_filters.NumberFilter(field_name="category_id")
    location = django_filters.NumberFilter(field_name="location_id")
    condition = django_filters.CharFilter(field_name="condition")
    status = django_filters.CharFilter(field_name="status")
    is_active = django_filters.BooleanFilter(field_name="is_active")
    available_only = django_filters.BooleanFilter(method="filter_available_only")

    class Meta:
        model = Equipment
        fields = ["category", "location", "condition", "status", "is_active"]

    def filter_available_only(self, queryset, name, value):
        if value:
            return queryset.filter(
                is_active=True,
                status=Equipment.Status.AVAILABLE,
                available_quantity__gt=0,
            )
        return queryset
