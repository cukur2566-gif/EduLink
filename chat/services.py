from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404

from accounts.models import Profile
from notifications.models import Notification
from notifications.services import NotificationService
from tutoring.models import Booking

from .forms import ChatMessageForm
from .models import ChatMessage


class ChatService:

    @staticmethod
    def get_participant_role(user, booking):
        """Return 'student', 'tutor' or raise PermissionDenied."""

        if (
            not user.is_authenticated
            or user.is_superuser
        ):
            raise PermissionDenied(
                'Authentication is required.'
            )

        if booking.student_id == user.pk:
            profile = Profile.objects.filter(
                user=user,
                role=Profile.Role.STUDENT
            ).first()

            if profile is not None:
                return 'student'

        if booking.slot.tutor_id == user.pk:
            profile = Profile.objects.filter(
                user=user,
                role=Profile.Role.TUTOR,
                is_approved=True
            ).first()

            if profile is not None:
                return 'tutor'

        raise PermissionDenied(
            'You cannot access this conversation.'
        )

    @staticmethod
    def get_booking_for_user(user, booking_id):
        booking = get_object_or_404(
            Booking.objects.select_related(
                'student',
                'slot',
                'slot__tutor'
            ),
            pk=booking_id
        )

        role = ChatService.get_participant_role(user, booking)

        return booking, role

    @classmethod
    @transaction.atomic
    def send_message(cls, *, user, booking, role, data):
        """Validate and persist a message, then notify the recipient."""

        if booking.status == Booking.Status.CANCELLED:
            raise ValidationError(
                'Chat is closed for cancelled bookings.'
            )

        form = ChatMessageForm(data)

        if not form.is_valid():
            return form, None

        message = form.save(commit=False)
        message.booking = booking
        message.sender = user
        message.full_clean()
        message.save()

        recipient = (
            booking.slot.tutor
            if role == 'student'
            else booking.student
        )

        NotificationService.create(
            user=recipient,
            kind=Notification.Kind.MESSAGE_RECEIVED,
            message=(
                f'New message from '
                f'{user.get_full_name() or user.username} '
                f'about booking #{booking.pk}.'
            ),
            booking=booking,
        )

        return form, message

    @staticmethod
    def mark_incoming_as_read(booking, recipient):
        ChatMessage.objects.filter(
            booking=booking
        ).exclude(
            sender=recipient
        ).filter(
            is_read=False
        ).update(is_read=True)
