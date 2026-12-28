from .models import Notification


class NotificationService:

    @staticmethod
    def create(*, user, kind, message, booking=None):
        """Create a single in-site notification for a user."""

        if user is None or not user.is_authenticated:
            return None

        return Notification.objects.create(
            user=user,
            kind=kind,
            message=message,
            booking=booking,
        )

    @classmethod
    def notify_booking_status_change(
        cls,
        *,
        booking,
        new_status,
        actor
    ):
        """Notify the relevant participant after a booking transition."""

        from tutoring.models import Booking

        tutor = booking.slot.tutor
        student = booking.student
        actor_is_tutor = actor.pk == tutor.pk

        if new_status == Booking.Status.CONFIRMED:
            return cls.create(
                user=student,
                kind=Notification.Kind.BOOKING_CONFIRMED,
                message=(
                    f'Your booking #{booking.pk} with '
                    f'{tutor.get_full_name() or tutor.username} '
                    f'was confirmed.'
                ),
                booking=booking,
            )

        if new_status == Booking.Status.CANCELLED:
            if actor_is_tutor:
                return cls.create(
                    user=student,
                    kind=Notification.Kind.BOOKING_REJECTED,
                    message=(
                        f'Your booking #{booking.pk} with '
                        f'{tutor.get_full_name() or tutor.username} '
                        f'was rejected or cancelled.'
                    ),
                    booking=booking,
                )

            return cls.create(
                user=tutor,
                kind=Notification.Kind.BOOKING_CANCELLED,
                message=(
                    f'{student.get_full_name() or student.username} '
                    f'cancelled booking #{booking.pk}.'
                ),
                booking=booking,
            )

        if new_status == Booking.Status.DONE:
            return cls.create(
                user=student,
                kind=Notification.Kind.BOOKING_COMPLETED,
                message=(
                    f'Session #{booking.pk} is complete. '
                    f'You can now leave a review.'
                ),
                booking=booking,
            )

        return None

    @classmethod
    def notify_review_received(cls, *, review):
        """Notify the tutor when a completed session is reviewed."""

        tutor = review.booking.slot.tutor

        return cls.create(
            user=tutor,
            kind=Notification.Kind.REVIEW_RECEIVED,
            message=(
                f'You received a {review.rating}/5 review for '
                f'booking #{review.booking_id}.'
            ),
            booking=review.booking,
        )
