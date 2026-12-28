from .models import Notification


def unread_notifications(request):
    """Expose unread notification count for the role-aware navbar."""

    user = getattr(request, 'user', None)

    if (
        user is None
        or not user.is_authenticated
        or user.is_superuser
    ):
        return {'unread_notifications_count': 0}

    return {
        'unread_notifications_count': Notification.objects.filter(
            user=user,
            is_read=False
        ).count()
    }
