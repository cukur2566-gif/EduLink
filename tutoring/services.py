
from django.contrib.auth import get_user_model
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Profile
from notifications.services import NotificationService

from .models import AvailabilitySlot, Booking, Review
User = get_user_model()


class AvailabilityService:

    @staticmethod
    def _lock_tutor(tutor):

        if not tutor.is_authenticated or tutor.is_superuser:
            raise PermissionDenied(
                'Authentication is required.'
            )

        locked_tutor = User.objects.select_for_update().get(
            pk=tutor.pk
        )

        profile = Profile.objects.select_for_update().filter(
            user=locked_tutor
        ).first()

        if (
            not profile
            or profile.role != Profile.Role.TUTOR
            or not profile.is_approved
        ):
            raise PermissionDenied(
                'Only approved tutors can manage availability.'
            )

        return locked_tutor

    @staticmethod
    def _get_locked_slot(tutor, slot_id):

        return get_object_or_404(
            AvailabilitySlot.objects.select_for_update(),
            pk=slot_id,
            tutor=tutor
        )

    @staticmethod
    def _validate_modification(slot):

        if slot.bookings.exists():
            raise ValidationError(
                'Cannot modify or delete a slot with booking history.'
            )

        if slot.start_datetime <= timezone.now():
            raise ValidationError(
                'Cannot modify or delete a past or started slot.'
            )

    @classmethod
    @transaction.atomic
    def create_slot(
        cls,
        *,
        tutor,
        date,
        start_time,
        end_time
    ):

        tutor = cls._lock_tutor(tutor)

        slot = AvailabilitySlot(
            tutor=tutor,
            date=date,
            start_time=start_time,
            end_time=end_time
        )

        slot.full_clean()
        slot.save()

        return slot

    @classmethod
    @transaction.atomic
    def update_slot(
        cls,
        *,
        tutor,
        slot_id,
        date,
        start_time,
        end_time
    ):

        tutor = cls._lock_tutor(tutor)

        slot = cls._get_locked_slot(
            tutor,
            slot_id
        )

        cls._validate_modification(slot)

        slot.date = date
        slot.start_time = start_time
        slot.end_time = end_time

        slot.full_clean()
        slot.save()

        return slot

    @classmethod
    @transaction.atomic
    def delete_slot(
        cls,
        *,
        tutor,
        slot_id
    ):

        tutor = cls._lock_tutor(tutor)

        slot = cls._get_locked_slot(
            tutor,
            slot_id
        )

        cls._validate_modification(slot)

        slot.delete()


# ==========================================
# Booking Service
# ==========================================


class BookingService:

    MAX_NOTE_LENGTH = 1000

    @staticmethod
    def _validate_student(student):

        if not student.is_authenticated or student.is_superuser:
            raise PermissionDenied(
                'Authentication is required.'
            )

        if not Profile.objects.filter(
            user=student,
            role=Profile.Role.STUDENT
        ).exists():
            raise PermissionDenied(
                'Only students can create bookings.'
            )

    @classmethod
    @transaction.atomic
    def create_booking(cls, *, student, slot_id, note=''):

        cls._validate_student(student)

        note = (note or '').strip()

        if len(note) > cls.MAX_NOTE_LENGTH:
            raise ValidationError(
                'Notes cannot exceed 1000 characters.'
            )

        slot = get_object_or_404(
            AvailabilitySlot,
            pk=slot_id
        )

        # Use the same lock order as AvailabilityService.
        tutor = User.objects.select_for_update().get(
            pk=slot.tutor_id
        )

        profile = Profile.objects.select_for_update().filter(
            user=tutor
        ).first()

        if (
            not profile
            or profile.role != Profile.Role.TUTOR
            or not profile.is_approved
        ):
            raise ValidationError(
                'This tutor is not approved.'
            )

        slot = get_object_or_404(
            AvailabilitySlot.objects.select_for_update(),
            pk=slot_id,
            tutor=tutor
        )

        if slot.start_datetime <= timezone.now():
            raise ValidationError(
                'Cannot book a session that has started.'
            )

        if not slot.is_available:
            raise ValidationError(
                'This slot is already booked.'
            )

        booking = Booking(
            student=student,
            slot=slot,
            note=note,
            status=Booking.Status.PENDING
        )

        booking.full_clean()
        booking.save()

        return booking

    @classmethod
    @transaction.atomic
    def change_status(cls, *, actor, booking_id, new_status):

        if not actor.is_authenticated or actor.is_superuser:
            raise PermissionDenied(
                'Authentication is required.'
            )

        booking = get_object_or_404(
            Booking.objects.select_related('slot'),
            pk=booking_id
        )

        # Lock tutor, profile, slot and booking in order.
        tutor = User.objects.select_for_update().get(
            pk=booking.slot.tutor_id
        )

        tutor_profile = Profile.objects.select_for_update().filter(
            user=tutor
        ).first()

        slot = get_object_or_404(
            AvailabilitySlot.objects.select_for_update(),
            pk=booking.slot_id,
            tutor=tutor
        )

        booking = get_object_or_404(
            Booking.objects.select_for_update(),
            pk=booking_id,
            slot=slot
        )

        actor_profile = Profile.objects.filter(
            user=actor
        ).first()

        is_student = (
            actor_profile is not None
            and actor_profile.role == Profile.Role.STUDENT
            and booking.student_id == actor.pk
        )

        is_tutor = (
            tutor_profile is not None
            and tutor_profile.role == Profile.Role.TUTOR
            and tutor_profile.is_approved
            and tutor.pk == actor.pk
        )

        if not is_student and not is_tutor:
            raise PermissionDenied(
                'You cannot manage this booking.'
            )

        current_status = booking.status
        now = timezone.now()

        if new_status == Booking.Status.CONFIRMED:

            if not is_tutor:
                raise PermissionDenied(
                    'Only the tutor can confirm bookings.'
                )

            if current_status != Booking.Status.PENDING:
                raise ValidationError(
                    'Only pending bookings can be confirmed.'
                )

            if slot.start_datetime <= now:
                raise ValidationError(
                    'Cannot confirm a session that has started.'
                )

        elif new_status == Booking.Status.CANCELLED:

            if current_status not in [
                Booking.Status.PENDING,
                Booking.Status.CONFIRMED
            ]:
                raise ValidationError(
                    'This booking cannot be cancelled.'
                )

            if (
                current_status == Booking.Status.CONFIRMED
                and slot.start_datetime <= now
            ):
                raise ValidationError(
                    'Confirmed sessions cannot be cancelled '
                    'after their start time.'
                )

        elif new_status == Booking.Status.DONE:

            if not is_tutor:
                raise PermissionDenied(
                    'Only the tutor can complete bookings.'
                )

            if current_status != Booking.Status.CONFIRMED:
                raise ValidationError(
                    'Only confirmed bookings can be completed.'
                )

            if slot.end_datetime > now:
                raise ValidationError(
                    'The session has not ended yet.'
                )

        else:
            raise ValidationError(
                'Invalid booking status.'
            )

        booking.status = new_status

        booking.full_clean()

        booking.save(
            update_fields=['status', 'updated_at']
        )

        NotificationService.notify_booking_status_change(
            booking=booking,
            new_status=new_status,
            actor=actor,
        )

        return booking


class ReviewService:

    MAX_COMMENT_LENGTH = 1000

    @staticmethod
    def _validate_student(student):

        if not student.is_authenticated or student.is_superuser:
            raise PermissionDenied(
                "Authentication is required."
            )

        if not Profile.objects.filter(
            user=student,
            role=Profile.Role.STUDENT,
        ).exists():
            raise PermissionDenied(
                "Only students can create reviews."
            )

    @classmethod
    @transaction.atomic
    def create_review(
        cls,
        *,
        student,
        booking_id,
        rating,
        comment="",
    ):

        # 1. Validate student permissions
        cls._validate_student(student)

        # 2. Validate rating
        if (
            type(rating) is not int
            or not 1 <= rating <= 5
        ):
            raise ValidationError(
                "Rating must be an integer between 1 and 5."
            )

        # 3. Validate comment
        comment = (comment or "").strip()

        if len(comment) > cls.MAX_COMMENT_LENGTH:
            raise ValidationError(
                "Comment cannot exceed 1000 characters."
            )

        # 4. Lock the student's booking
        booking = get_object_or_404(
            Booking.objects.select_for_update(),
            pk=booking_id,
            student=student,
        )

        # 5. Require completed booking
        if booking.status != Booking.Status.DONE:
            raise ValidationError(
                "Only completed bookings can be reviewed."
            )

        # 6. Prevent duplicate reviews
        if Review.objects.filter(
            booking=booking
        ).exists():
            raise ValidationError(
                "This booking has already been reviewed."
            )

        # 7. Create review
        review = Review(
            booking=booking,
            rating=rating,
            comment=comment,
        )

        review.full_clean()
        review.save()

        NotificationService.notify_review_received(
            review=review
        )

        return review
