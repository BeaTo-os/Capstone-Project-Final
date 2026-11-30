from django.contrib.auth import authenticate
from rest_framework import serializers

from accounts.models import User
from inventory.models import Location


class LocationMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ["id", "name", "code", "building", "room_number", "location_type"]


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    assigned_locations_detail = LocationMiniSerializer(
        source="assigned_locations", many=True, read_only=True
    )
    assigned_location_ids = serializers.PrimaryKeyRelatedField(
        source="assigned_locations",
        queryset=Location.objects.all(),
        many=True,
        required=False,
        write_only=True,
    )
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "role_display",
            "university_id",
            "department",
            "phone_number",
            "is_active",
            "assigned_locations_detail",
            "assigned_location_ids",
            "password",
            "date_joined",
            "last_login",
        ]
        read_only_fields = ["id", "date_joined", "last_login"]

    def get_full_name(self, obj: User) -> str:
        return obj.display_name

    def validate_university_id(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def create(self, validated_data):
        locations = validated_data.pop("assigned_locations", [])
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Password is required when creating a user."})
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if locations:
            user.assigned_locations.set(locations)
        return user

    def update(self, instance, validated_data):
        locations = validated_data.pop("assigned_locations", None)
        password = validated_data.pop("password", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if password:
            instance.set_password(password)
        instance.save()
        if locations is not None:
            instance.assigned_locations.set(locations)
        return instance


class ProfileUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField(read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    assigned_locations_detail = LocationMiniSerializer(
        source="assigned_locations", many=True, read_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "role_display",
            "university_id",
            "department",
            "phone_number",
            "assigned_locations_detail",
        ]
        read_only_fields = ["id", "username", "role", "university_id"]

    def get_full_name(self, obj: User) -> str:
        return obj.display_name


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username = attrs.get("username", "").strip()
        password = attrs.get("password", "")
        user = authenticate(username=username, password=password)
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This user account has been deactivated.")
        attrs["user"] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
