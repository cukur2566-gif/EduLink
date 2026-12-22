from datetime import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)


class AvailabilitySlot(models.Model):

    tutor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='availability_slots',
        limit_choices_to={'profile__role': 'tutor'}
    )

    date = models.DateField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_time__gt=models.F('start_time')
                ),
                name='slot_end_after_start'
            )
        ]

    @property
    def start_datetime(self):
        value = datetime.combine(
            self.date, self.start_time
        )

        return timezone.make_aware(value)

    @property
    def end_datetime(self):
        value = datetime.combine(
            self.date, self.end_time
        )

        return timezone.make_aware(value)

    @property
    def is_available(self):
        if self.start_datetime <= timezone.now():
            return False

        return not self.bookings.exclude(
            status='cancelled'
        ).exists()

    def clean(self):
        super().clean()

        if not all([
            self.date,
            self.start_time,
            self.end_time
        ]):
            return

        if self.end_time <= self.start_time:
            raise ValidationError({
                'end_time': 'End time must be after start time.'
            })

        if self.start_datetime <= timezone.now():
            raise ValidationError({
                'date': 'Availability must be in the future.'
            })

        if self.tutor_id:
            overlapping = AvailabilitySlot.objects.filter(
                tutor_id=self.tutor_id,
                date=self.date,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)

            if overlapping.exists():
                raise ValidationError(
                    'This availability overlaps another slot.'
                )

    def __str__(self):
        return (
            f'{self.tutor.username} - {self.date} '
            f'{self.start_time} - {self.end_time}'
        )


class Booking(models.Model):

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        CANCELLED = 'cancelled', 'Cancelled'
        DONE = 'done', 'Done'

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
        limit_choices_to={'profile__role': 'student'}
    )

    slot = models.ForeignKey(
        AvailabilitySlot,
        on_delete=models.CASCADE,
        related_name='bookings'
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING
    )

    note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

        indexes = [
            models.Index(fields=['slot', 'status']),
            models.Index(fields=['student', 'status']),
        ]

    def clean(self):
        super().clean()

        if not self.slot_id:
            return

        if self._state.adding:
            if self.slot.start_datetime <= timezone.now():
                raise ValidationError(
                    'Cannot book a session that has started.'
                )

            if not self.slot.is_available:
                raise ValidationError(
                    'This slot is already booked.'
                )

            profile = getattr(
                self.slot.tutor, 'profile', None
            )

            if (
                not profile
                or profile.role != 'tutor'
                or not profile.is_approved
            ):
                raise ValidationError(
                    'This tutor is not approved.'
                )

    def __str__(self):
        return (
            f'{self.student.username} - '
            f'{self.slot.date} - {self.status}'
        )


class Review(models.Model):

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='review'
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ]
    )

    comment = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    rating__gte=1,
                    rating__lte=5
                ),
                name='review_rating_between_1_and_5'
            )
        ]

    def clean(self):
        super().clean()

        if (
            self.booking_id
            and self.booking.status != Booking.Status.DONE
        ):
            raise ValidationError(
                'Only completed bookings can be reviewed.'
            )

    def __str__(self):
        return f'Booking #{self.booking_id} - {self.rating}/5'