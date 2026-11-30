from rest_framework import serializers

from .models import DocumentRequirement, DocumentType


class DocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
        fields = [
            "id",
            "document_type",
            "name",
            "description",
            "is_mandatory",
            "allowed_extensions",
            "max_file_size_mb",
            "display_order",
        ]
        read_only_fields = ["id"]


class DocumentTypeSerializer(serializers.ModelSerializer):
    requirements = DocumentRequirementSerializer(many=True, read_only=True)

    class Meta:
        model = DocumentType
        fields = [
            "id",
            "code",
            "name",
            "description",
            "guidelines",
            "processing_days",
            "fee",
            "is_active",
            "requirements",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
