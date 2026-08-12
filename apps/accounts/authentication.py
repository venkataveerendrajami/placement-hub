"""
Custom DRF authentication backed by manually-issued PyJWT access tokens.

Expected header:
    Authorization: Bearer <access_token>
"""
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions

from apps.accounts.jwt_utils import TokenType, validate_token

User = get_user_model()


class JWTAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).decode("utf-8")

        if not auth_header:
            return None  # No credentials supplied — let other authenticators/permissions decide.

        parts = auth_header.split()

        if parts[0].lower() != self.keyword.lower():
            return None  # Not a Bearer token — not our concern.

        if len(parts) == 1:
            raise exceptions.AuthenticationFailed("Invalid Authorization header. No token provided.")
        if len(parts) > 2:
            raise exceptions.AuthenticationFailed("Invalid Authorization header. Token contains spaces.")

        token = parts[1]
        payload = validate_token(token, expected_type=TokenType.ACCESS)

        user_id = payload.get("user_id")
        if user_id is None:
            raise exceptions.AuthenticationFailed("Invalid token payload.")

        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed("User not found.")

        if not user.is_active:
            raise exceptions.AuthenticationFailed("User account is disabled.")

        # Defense-in-depth: if the DB role has since changed, trust the DB, not the (possibly stale) token.
        request.jwt_payload = payload
        return (user, token)

    def authenticate_header(self, request):
        return self.keyword
