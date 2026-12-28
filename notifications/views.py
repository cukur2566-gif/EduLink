from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    """Show the current user's notifications, newest first."""

    if request.user.is_superuser:
        raise PermissionDenied(
            'Administrators cannot access user notifications.'
        )

    notifications = Notification.objects.filter(
        user=request.user
    ).select_related('booking', 'booking__slot')[:50]

    return render(
        request,
        'notifications/list.html',
        {'notifications': notifications}
    )


@login_required
@require_POST
def notification_mark_read(request, pk):
    """Mark a single notification belonging to the current user as read."""

    if request.user.is_superuser:
        raise PermissionDenied(
            'Administrators cannot access user notifications.'
        )

    notification = get_object_or_404(
        Notification,
        pk=pk,
        user=request.user
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=['is_read'])

    return redirect('notifications:list')


@login_required
@require_POST
def notification_mark_all_read(request):
    """Mark all of the current user's notifications as read."""

    if request.user.is_superuser:
        raise PermissionDenied(
            'Administrators cannot access user notifications.'
        )

    updated = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)

    if updated:
        messages.success(
            request,
            f'{updated} notification(s) marked as read.'
        )

    return redirect('notifications:list')
