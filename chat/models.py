from django.conf import settings
from django.db import models


class ChatMessage(models.Model):

    booking = models.ForeignKey(
        'tutoring.Booking',
        on_delete=models.CASCADE,
        related_name='messages'
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_messages'
    )

    body = models.TextField()

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        indexes = [
            models.Index(
                fields=['booking', 'created_at'],
                name='chat_booking_created_idx'
            ),
        ]

    def __str__(self):
        return (
            f'Booking #{self.booking_id} - '
            f'{self.sender.username}: '
            f'{self.body[:40]}'
        )
