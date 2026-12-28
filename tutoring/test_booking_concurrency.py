
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking
from tutoring.services import BookingService


User = get_user_model()


@skipUnless(
    connection.vendor in ('mysql', 'sqlite'),
    'Concurrency tests require MySQL or SQLite.'
)

class BookingConcurrencyTests(TransactionTestCase):

    def setUp(self):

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

        self.student1 = create_user(
            "student1", Profile.Role.STUDENT
        )

        self.student2 = create_user(
            "student2", Profile.Role.STUDENT
        )

        self.tutor = create_user(
            "tutor", Profile.Role.TUTOR, True
        )

        future_date = timezone.localdate() + timedelta(days=7)

        self.slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=future_date,
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        self.second_slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=future_date,
            start_time=time(11, 0),
            end_time=time(12, 0),
        )

    def run_concurrently(self, first, second):
        barrier = Barrier(2)

        def worker(operation):
            try:
                barrier.wait(timeout=10)
                operation()
                return "success"

            except ValidationError:
                return "rejected"

            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(worker, first)
            future2 = executor.submit(worker, second)

            return [
                future1.result(timeout=30),
                future2.result(timeout=30),
            ]

    def create_booking(self, student_id, slot_id):
        student = User.objects.get(pk=student_id)

        return BookingService.create_booking(
            student=student,
            slot_id=slot_id,
            note="Concurrency test.",
        )

    def change_status(self, actor_id, booking_id, status):
        actor = User.objects.get(pk=actor_id)

        return BookingService.change_status(
            actor=actor,
            booking_id=booking_id,
            new_status=status,
        )

    # Test 1: Two students booking the same slot

    def test_two_students_cannot_book_same_slot(self):

        results = self.run_concurrently(
            lambda: self.create_booking(
                self.student1.pk, self.slot.pk
            ),
            lambda: self.create_booking(
                self.student2.pk, self.slot.pk
            ),
        )

        self.assertCountEqual(
            results, ["success", "rejected"]
        )

        self.assertEqual(
            Booking.objects.filter(slot=self.slot).count(),
            1,
        )

        self.assertFalse(self.slot.is_available)

    # Test 2: Duplicate concurrent requests

    def test_same_student_cannot_book_same_slot_twice(self):

        results = self.run_concurrently(
            lambda: self.create_booking(
                self.student1.pk, self.slot.pk
            ),
            lambda: self.create_booking(
                self.student1.pk, self.slot.pk
            ),
        )

        self.assertCountEqual(
            results, ["success", "rejected"]
        )

        self.assertEqual(
            Booking.objects.filter(slot=self.slot).count(),
            1,
        )

    # Test 3: Different slots can both be booked

    def test_different_slots_can_be_booked_concurrently(self):

        results = self.run_concurrently(
            lambda: self.create_booking(
                self.student1.pk, self.slot.pk
            ),
            lambda: self.create_booking(
                self.student2.pk, self.second_slot.pk
            ),
        )

        self.assertCountEqual(
            results, ["success", "success"]
        )

        self.assertEqual(Booking.objects.count(), 2)

    # Test 4: Rebooking a cancelled slot concurrently

    def test_cancelled_slot_can_only_be_rebooked_once(self):

        old_booking = self.create_booking(
            self.student1.pk, self.slot.pk
        )

        self.change_status(
            self.student1.pk,
            old_booking.pk,
            Booking.Status.CANCELLED,
        )

        results = self.run_concurrently(
            lambda: self.create_booking(
                self.student1.pk, self.slot.pk
            ),
            lambda: self.create_booking(
                self.student2.pk, self.slot.pk
            ),
        )

        self.assertCountEqual(
            results, ["success", "rejected"]
        )

        self.assertEqual(
            Booking.objects.filter(
                slot=self.slot,
                status=Booking.Status.PENDING,
            ).count(),
            1,
        )

        self.assertEqual(
            Booking.objects.filter(
                slot=self.slot,
                status=Booking.Status.CANCELLED,
            ).count(),
            1,
        )

    # Test 5: Concurrent confirmation requests

    def test_booking_cannot_be_confirmed_twice_concurrently(self):

        booking = self.create_booking(
            self.student1.pk, self.slot.pk
        )

        results = self.run_concurrently(
            lambda: self.change_status(
                self.tutor.pk,
                booking.pk,
                Booking.Status.CONFIRMED,
            ),
            lambda: self.change_status(
                self.tutor.pk,
                booking.pk,
                Booking.Status.CONFIRMED,
            ),
        )

        self.assertCountEqual(
            results, ["success", "rejected"]
        )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status, Booking.Status.CONFIRMED
        )

    # Test 6: Concurrent cancellation requests

    def test_booking_cannot_be_cancelled_twice_concurrently(self):

        booking = self.create_booking(
            self.student1.pk, self.slot.pk
        )

        results = self.run_concurrently(
            lambda: self.change_status(
                self.student1.pk,
                booking.pk,
                Booking.Status.CANCELLED,
            ),
            lambda: self.change_status(
                self.tutor.pk,
                booking.pk,
                Booking.Status.CANCELLED,
            ),
        )

        self.assertCountEqual(
            results, ["success", "rejected"]
        )

        booking.refresh_from_db()

        self.assertEqual(
            booking.status, Booking.Status.CANCELLED
        )

        self.assertTrue(self.slot.is_available)
