"""
Role-based permissions. Roles are always re-verified against the
authenticated database user — never trusted from client input.
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsStudent(BasePermission):
    message = "Only students can perform this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == user.Role.STUDENT)


class IsAdmin(BasePermission):
    message = "Only administrators can perform this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == user.Role.ADMIN)


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission: the requester must either own the object
    (via an `owner`/`student`/`user` attribute on the object) or be an admin.
    """

    message = "You do not have permission to access this resource."

    owner_fields = ("owner", "user", "student")

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == user.Role.ADMIN:
            return True

        for field in self.owner_fields:
            if hasattr(obj, field):
                owner = getattr(obj, field)
                # Support both `obj.user == request.user` and `obj.student.user == request.user`.
                owner_user = getattr(owner, "user", owner)
                return owner_user == user

        return obj == user


class ReadOnlyOrAdmin(BasePermission):
    """Anyone authenticated can read (GET/HEAD/OPTIONS); only admins can write."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == request.user.Role.ADMIN
