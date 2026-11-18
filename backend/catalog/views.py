from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsAdministrator

from .models import DocumentRequirement, DocumentType
from .serializers import DocumentRequirementSerializer, DocumentTypeSerializer


class DocumentTypeViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentTypeSerializer
    search_fields = ["name", "code", "description"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "processing_days"]

    def get_queryset(self):
        queryset = DocumentType.objects.prefetch_related("requirements")
        user = self.request.user
        if user.is_authenticated and user.can_process_requests():
            return queryset
        return queryset.filter(is_active=True)

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAdministrator()]
        return [IsAuthenticated()]

    def perform_destroy(self, instance):
        # Keep history by deactivating instead of deleting.
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])


class DocumentRequirementViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentRequirementSerializer
    queryset = DocumentRequirement.objects.select_related("document_type")
    filterset_fields = ["document_type", "is_mandatory"]
    search_fields = ["name", "description"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAdministrator()]
        return [IsAuthenticated()]
