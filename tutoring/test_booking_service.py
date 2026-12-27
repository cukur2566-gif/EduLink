
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking
from tutoring.services import BookingService


User = get_user_model()


class BookingServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_user(username, role, approved=False):
            user = User.objects.create_user(
                username=username,
                password="TestPassword123!",
            )

            Profile.objects.update_or_create(
                user=user,
                defaults={
                    "role": role,
                    "is_approved": approved,
                },
            )

            return user

        cls.student = create_user(
            "booking_student", Profile.Role.STUDENT
        )

        cls.other_student = create_user(
            "other_student", Profile.Role.STUDENT
        )

        cls.tutor = create_user(
            "booking_tutor", Profile.Role.TUTOR, True
        )

        cls.other_tutor = create_user(
            "other_tutor", Profile.Role.TUTOR, True
        )

        cls.unapproved_tutor = create_user(
            "unapproved_tutor", Profile.Role.TUTOR
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )

        cls.unapproved_slot = AvailabilitySlot.objects.create(
            tutor=cls.unapproved_tutor,
            date=cls.future_date,
            start_time=time(12, 0),
            end_time=time(13, 0),
        )

        cls.past_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=timezone.localdate() - timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(11, 0),
        )

    def create_booking(self, student=None, slot=None, note=""):
        return BookingService.create_booking(
            student=student or self.student,
            slot_id=(slot or self.slot).pk,
            note=note,
        )

    def change_status(self, booking, actor, status):
        return BookingService.change_status(
            actor=actor,
            booking_id=booking.pk,
            new_status=status,
        )

    def historical_booking(self, status):
        return Booking.objects.create(
            student=self.student,
            slot=self.past_slot,
            status=status,
        )

    # Booking creation

    def test_create_booking(self):
        booking = self.create_booking()

        self.assertEqual(booking.student, self.student)
        self.assertEqual(booking.slot, self.slot)
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_booking_note_is_saved(self):
        booking = self.create_booking(note="Learn Django")

        booking.refresh_from_db()

        self.assertEqual(booking.note, "Learn Django")

    def test_note_is_trimmed(self):
        booking = self.create_booking(note="  Django  ")

        self.assertEqual(booking.note, "Django")

    def test_empty_note_allowed(self):
        booking = self.create_booking()

        self.assertEqual(booking.note, "")

    def test_maximum_note_length_allowed(self):
        booking = self.create_booking(note="a" * 1000)

        self.assertEqual(len(booking.note), 1000)

    def test_long_note_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_booking(note="a" * 1001)

        self.assertEqual(Booking.objects.count(), 0)

    def test_booked_slot_becomes_unavailable(self):
        self.create_booking()

        self.assertFalse(self.slot.is_available)

    def test_duplicate_booking_rejected(self):
        self.create_booking()

        with self.assertRaises(ValidationError):
            self.create_booking()

        self.assertEqual(Booking.objects.count(), 1)

    def test_other_student_cannot_book_reserved_slot(self):
        self.create_booking()

        with self.assertRaises(ValidationError):
            self.create_booking(student=self.other_student)

        self.assertEqual(Booking.objects.count(), 1)

    def test_past_slot_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_booking(slot=self.past_slot)

    def test_unapproved_tutor_booking_rejected(self):
        with self.assertRaises(ValidationError):
            self.create_booking(slot=self.unapproved_slot)

    def test_missing_slot_returns_404(self):
        with self.assertRaises(Http404):
            BookingService.create_booking(
                student=self.student,
                slot_id=999999,
            )

    # Creation permissions

    def test_guest_cannot_create_booking(self):
        with self.assertRaises(PermissionDenied):
            BookingService.create_booking(
                student=AnonymousUser(),
                slot_id=self.slot.pk,
            )

    def test_tutor_cannot_create_booking(self):
        with self.assertRaises(PermissionDenied):
            self.create_booking(student=self.tutor)

    def test_user_without_profile_cannot_book(self):
        user = User.objects.create_user(
            username="no_profile",
            password="TestPassword123!",
        )

        Profile.objects.filter(user=user).delete()

        with self.assertRaises(PermissionDenied):
            self.create_booking(student=user)

    # Confirmation

    def test_tutor_can_confirm_pending_booking(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CONFIRMED
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CONFIRMED)

    def test_student_cannot_confirm_booking(self):
        booking = self.create_booking()

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.student, Booking.Status.CONFIRMED
            )

    def test_other_tutor_cannot_confirm_booking(self):
        booking = self.create_booking()

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.other_tutor, Booking.Status.CONFIRMED
            )

    def test_confirming_twice_rejected(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CONFIRMED
        )

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.CONFIRMED
            )

    def test_past_pending_booking_cannot_be_confirmed(self):
        booking = self.historical_booking(Booking.Status.PENDING)

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.CONFIRMED
            )

    # Cancellation and rebooking

    def test_student_can_cancel_pending_booking(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.student, Booking.Status.CANCELLED
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_tutor_can_reject_pending_booking(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CANCELLED
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_student_can_cancel_future_confirmed_booking(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CONFIRMED
        )

        self.change_status(
            booking, self.student, Booking.Status.CANCELLED
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_tutor_can_cancel_future_confirmed_booking(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CONFIRMED
        )

        self.change_status(
            booking, self.tutor, Booking.Status.CANCELLED
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_cancelled_slot_becomes_available(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.student, Booking.Status.CANCELLED
        )

        self.assertTrue(self.slot.is_available)

    def test_cancelled_slot_can_be_rebooked(self):
        old_booking = self.create_booking()

        self.change_status(
            old_booking, self.student, Booking.Status.CANCELLED
        )

        new_booking = self.create_booking(
            student=self.other_student
        )

        old_booking.refresh_from_db()

        self.assertNotEqual(old_booking.pk, new_booking.pk)
        self.assertEqual(old_booking.status, Booking.Status.CANCELLED)
        self.assertEqual(new_booking.status, Booking.Status.PENDING)
        self.assertEqual(Booking.objects.count(), 2)

    def test_cancelled_booking_cannot_be_confirmed(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.student, Booking.Status.CANCELLED
        )

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.CONFIRMED
            )

    def test_cancelled_booking_cannot_be_cancelled_twice(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.student, Booking.Status.CANCELLED
        )

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.student, Booking.Status.CANCELLED
            )

    def test_started_confirmed_booking_cannot_be_cancelled(self):
        booking = self.historical_booking(Booking.Status.CONFIRMED)

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.student, Booking.Status.CANCELLED
            )

    # Completion

    def test_future_booking_cannot_be_completed(self):
        booking = self.create_booking()

        self.change_status(
            booking, self.tutor, Booking.Status.CONFIRMED
        )

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.DONE
            )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CONFIRMED)

    def test_ended_confirmed_booking_can_be_completed(self):
        booking = self.historical_booking(Booking.Status.CONFIRMED)

        self.change_status(
            booking, self.tutor, Booking.Status.DONE
        )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.DONE)

    def test_student_cannot_complete_booking(self):
        booking = self.historical_booking(Booking.Status.CONFIRMED)

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.student, Booking.Status.DONE
            )

    def test_pending_booking_cannot_be_completed(self):
        booking = self.historical_booking(Booking.Status.PENDING)

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.DONE
            )

    def test_done_booking_cannot_be_completed_twice(self):
        booking = self.historical_booking(Booking.Status.DONE)

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, Booking.Status.DONE
            )

    def test_done_booking_cannot_be_cancelled(self):
        booking = self.historical_booking(Booking.Status.DONE)

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.student, Booking.Status.CANCELLED
            )

    # Ownership and security

    def test_other_student_cannot_cancel_booking(self):
        booking = self.create_booking()

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.other_student, Booking.Status.CANCELLED
            )

    def test_other_tutor_cannot_cancel_booking(self):
        booking = self.create_booking()

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.other_tutor, Booking.Status.CANCELLED
            )

    def test_guest_cannot_change_booking_status(self):
        booking = self.create_booking()

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, AnonymousUser(), Booking.Status.CANCELLED
            )

    def test_unapproved_tutor_cannot_manage_booking(self):
        booking = self.create_booking()

        Profile.objects.filter(user=self.tutor).update(
            is_approved=False
        )

        with self.assertRaises(PermissionDenied):
            self.change_status(
                booking, self.tutor, Booking.Status.CONFIRMED
            )

    def test_invalid_status_rejected(self):
        booking = self.create_booking()

        with self.assertRaises(ValidationError):
            self.change_status(
                booking, self.tutor, "invalid_status"
            )

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_missing_booking_returns_404(self):
        with self.assertRaises(Http404):
            BookingService.change_status(
                actor=self.tutor,
                booking_id=999999,
                new_status=Booking.Status.CONFIRMED,
            )
