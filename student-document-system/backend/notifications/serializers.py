from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    request_number = serializers.CharField(source="request.request_number", read_only=True)

    class Meta:
        model = Notification
        fields = ["id", "title", "message", "is_read", "request", "request_number", "created_at"]
        read_only_fields = fields
