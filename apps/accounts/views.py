import secrets
from datetime import datetime, timezone as dt_timezone

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.jwt_utils import (
    TokenType,
    generate_access_token,
    generate_refresh_token,
    hash_token,
    validate_token,
)
from apps.accounts.models import PasswordResetToken, RevokedToken
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)
from apps.common.responses import error_response, success_response

User = get_user_model()

RESET_TOKEN_LIFETIME_MINUTES = 30


def _issue_token_pair(user):
    return generate_access_token(user), generate_refresh_token(user)


def _revoke_refresh_token(user, raw_token: str, payload: dict):
    """Persist a hash of the refresh token so it can never be used again."""
    expires_at = datetime.fromtimestamp(payload["exp"], tz=dt_timezone.utc)
    RevokedToken.objects.get_or_create(
        token_hash=hash_token(raw_token),
        defaults={
            "user": user,
            "token_type": TokenType.REFRESH,
            "expires_at": expires_at,
        },
    )


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.save()
        access_token, refresh_token = _issue_token_pair(user)

        return success_response(
            message="Registration successful",
            data={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"].lower().strip()
        password = serializer.validated_data["password"]

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            user = None

        # Deliberately identical error for "no such user" and "wrong password"
        # so login can't be used to enumerate registered emails.
        if user is None or not user.check_password(password):
            return error_response(
                "Invalid email or password", errors={"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return error_response(
                "This account has been disabled", errors={"detail": "Inactive account"}, status=status.HTTP_403_FORBIDDEN
            )

        access_token, refresh_token = _issue_token_pair(user)

        return success_response(
            message="Login successful",
            data={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": UserSerializer(user).data,
            },
        )


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        raw_refresh_token = serializer.validated_data["refresh_token"]
        payload = validate_token(raw_refresh_token, expected_type=TokenType.REFRESH)

        token_hash = hash_token(raw_refresh_token)
        if RevokedToken.objects.filter(token_hash=token_hash).exists():
            return error_response(
                "This refresh token has been revoked. Please log in again.",
                errors={"detail": "Token revoked"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            user = User.objects.get(pk=payload["user_id"])
        except User.DoesNotExist:
            return error_response("User not found", status=status.HTTP_404_NOT_FOUND)

        if not user.is_active:
            return error_response("This account has been disabled", status=status.HTTP_403_FORBIDDEN)

        # Rotate refresh tokens: revoke the one just used, issue a brand new pair.
        _revoke_refresh_token(user, raw_refresh_token, payload)
        access_token, new_refresh_token = _issue_token_pair(user)

        return success_response(
            message="Token refreshed successfully",
            data={"access_token": access_token, "refresh_token": new_refresh_token},
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        raw_refresh_token = serializer.validated_data["refresh_token"]

        try:
            payload = validate_token(raw_refresh_token, expected_type=TokenType.REFRESH)
        except Exception:
            # Even if the token is already invalid/expired, logout should not fail loudly.
            return success_response(message="Logged out successfully")

        if payload.get("user_id") == request.user.id:
            _revoke_refresh_token(request.user, raw_refresh_token, payload)

        return success_response(message="Logged out successfully")


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response(message="User retrieved successfully", data=UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return success_response(message="Profile updated successfully", data=serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return error_response(
                "Old password is incorrect", errors={"old_password": "Incorrect password"}, status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])

        return success_response(message="Password changed successfully. Please log in again.")


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"].lower().strip()

        # Always return a generic success message — never reveal whether an email is registered.
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return success_response(
                message="If an account with that email exists, a password reset link has been sent."
            )

        raw_token = secrets.token_urlsafe(48)
        PasswordResetToken.objects.create(
            user=user,
            token_hash=hash_token(raw_token),
            expires_at=timezone.now() + timezone.timedelta(minutes=RESET_TOKEN_LIFETIME_MINUTES),
        )

        # Email delivery is abstracted here; in development this goes to the console backend.
        from django.core.mail import send_mail
        from django.conf import settings as dj_settings

        send_mail(
            subject="Reset your Placement Portal password",
            message=(
                f"Use the following token to reset your password (valid for "
                f"{RESET_TOKEN_LIFETIME_MINUTES} minutes):\n\n{raw_token}"
            ),
            from_email=dj_settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )

        return success_response(message="If an account with that email exists, a password reset link has been sent.")


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation failed", errors=serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        raw_token = serializer.validated_data["token"]
        token_hash = hash_token(raw_token)

        try:
            reset_token = PasswordResetToken.objects.select_related("user").get(token_hash=token_hash)
        except PasswordResetToken.DoesNotExist:
            return error_response(
                "Invalid or expired reset token", errors={"token": "Invalid token"}, status=status.HTTP_400_BAD_REQUEST
            )

        if not reset_token.is_valid:
            return error_response(
                "Invalid or expired reset token", errors={"token": "Expired or already used"}, status=status.HTTP_400_BAD_REQUEST
            )

        user = reset_token.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])

        reset_token.used_at = timezone.now()
        reset_token.save(update_fields=["used_at"])

        return success_response(message="Password has been reset successfully. Please log in.")
