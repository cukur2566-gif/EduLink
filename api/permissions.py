
from rest_framework.permissions import BasePermission

from accounts.models import Profile


class IsStudent(BasePermission):

    message = 'Only students can access this endpoint.'

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:

            return False

        profile = getattr(user, 'profile', None)

        return (
            profile is not None
            and profile.role == Profile.Role.STUDENT
            and not user.is_superuser
        )
