from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdministrator, IsCustodianOrAdmin
from accounts.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    UserSerializer,
)
from reports.services import log_audit


class LoginAPIView(APIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class ProfileAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileUpdateSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        Token.objects.filter(user=request.user).delete()
        new_token = Token.objects.create(user=request.user)
        return Response(
            {"detail": "Password updated successfully.", "token": new_token.key},
            status=status.HTTP_200_OK,
        )


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.none()
    serializer_class = UserSerializer
    filterset_fields = ["role", "is_active", "department"]
    search_fields = ["username", "first_name", "last_name", "email", "university_id", "department"]
    ordering_fields = ["username", "last_name", "date_joined", "role"]
    http_method_names = ["get", "post", "patch", "put", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [IsCustodianOrAdmin()]
        return [IsAdministrator()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return User.objects.none()
        user = self.request.user
        qs = User.objects.prefetch_related("assigned_locations").all()
        if user.is_admin_role:
            return qs
        if user.is_custodian_role:
            return qs.filter(role=User.Role.BORROWER)
        return qs.none()

    def perform_create(self, serializer):
        created = serializer.save()
        log_audit(
            actor=self.request.user,
            action="USER_CREATED",
            target=created,
            new_value={"username": created.username, "role": created.role},
        )

    def perform_update(self, serializer):
        prev = {"role": serializer.instance.role, "is_active": serializer.instance.is_active}
        updated = serializer.save()
        log_audit(
            actor=self.request.user,
            action="USER_UPDATED",
            target=updated,
            previous_value=prev,
            new_value={"role": updated.role, "is_active": updated.is_active},
        )

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        target = self.get_object()
        if target.id == request.user.id:
            return Response(
                {"detail": "You cannot deactivate your own active administrator account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        prev_active = target.is_active
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        if not target.is_active:
            Token.objects.filter(user=target).delete()
        log_audit(
            actor=request.user,
            action="USER_STATUS_TOGGLED",
            target=target,
            previous_value={"is_active": prev_active},
            new_value={"is_active": target.is_active},
        )
        return Response(UserSerializer(target).data)
