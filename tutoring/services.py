
from django.contrib.auth import get_user_model
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Profile

from .models import AvailabilitySlot


User = get_user_model()


class AvailabilityService:

    @staticmethod
    def _lock_tutor(tutor):

        if not tutor.is_authenticated:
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
