from django.conf import settings
from django.db import models


class Notification(models.Model):

    class Kind(models.TextChoices):
        BOOKING_CONFIRMED = 'booking_confirmed', 'Booking Confirmed'
        BOOKING_REJECTED = 'booking_rejected', 'Booking Rejected'
        BOOKING_CANCELLED = 'booking_cancelled', 'Booking Cancelled'
        BOOKING_COMPLETED = 'booking_completed', 'Booking Completed'
        REVIEW_RECEIVED = 'review_received', 'Review Received'
        MESSAGE_RECEIVED = 'message_received', 'New Message'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    booking = models.ForeignKey(
        'tutoring.Booking',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications'
    )

    kind = models.CharField(
        max_length=30,
        choices=Kind.choices
    )

    message = models.CharField(max_length=255)

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(
                fields=['user', 'is_read', '-created_at'],
                name='notif_user_read_idx'
            ),
        ]

    def __str__(self):
        return f'{self.user.username}: {self.message}'
