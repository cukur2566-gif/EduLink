
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Profile


def role_required(role, approved=False):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:
                raise PermissionDenied(
                    'Administrators cannot access role-specific operations.'
                )

            profile = getattr(request.user, 'profile', None)

            if profile is None:
                raise PermissionDenied(
                    'User profile is required.'
                )

            if profile.role != role:
                raise PermissionDenied(
                    'You do not have permission.'
                )

            if approved and not profile.is_approved:
                raise PermissionDenied(
                    'Your tutor account is awaiting approval.'
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


student_required = role_required(Profile.Role.STUDENT)

tutor_required = role_required(Profile.Role.TUTOR)

approved_tutor_required = role_required(
    Profile.Role.TUTOR,
    approved=True
)
