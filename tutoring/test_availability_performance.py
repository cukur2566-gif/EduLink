
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking


User = get_user_model()


class AvailabilityPerformanceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.tutor = User.objects.create_user(
            username="availability_performance_tutor"
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.student = User.objects.create_user(
            username="availability_performance_student"
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_tutor = User.objects.create_user(
            username="availability_performance_other"
        )

        Profile.objects.create(
            user=cls.other_tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(10),
            end_time=time(11)
        )

        cls.url = reverse(
            "tutoring:tutor_availability_list"
        )

    def setUp(self):

        self.client.force_login(self.tutor)

        Profile.objects.filter(
            user=self.tutor
        ).update(
            last_activity=timezone.now()
        )

    # ======================================
    # Helper Methods
    # ======================================

    def measure_page(self):

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        return response, len(queries)

    def get_display_slot(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        return next(
            slot for slot in response.context["slots"]
            if slot.pk == self.slot.pk
        )

    def create_booking(self, status):

        return Booking.objects.create(
            student=self.student,
            slot=self.slot,
            status=status
        )

    def add_slots(self, count=50):

        AvailabilitySlot.objects.bulk_create([
            AvailabilitySlot(
                tutor=self.tutor,
                date=self.future_date + timedelta(
                    days=index + 1
                ),
                start_time=time(10),
                end_time=time(11)
            )
            for index in range(count)
        ])

    # ======================================
    # Query Performance Tests
    # ======================================

    def test_availability_list_query_budget(self):

        response, queries = self.measure_page()

        print("Availability page queries:", queries)

        self.assertEqual(
            len(response.context["slots"]),
            1
        )

        self.assertLessEqual(queries, 6)

    def test_availability_list_no_n_plus_one(self):

        _, before = self.measure_page()

        self.add_slots(50)

        response, after = self.measure_page()

        print(
            "Availability scaling:",
            before,
            "->",
            after
        )

        self.assertEqual(
            len(response.context["slots"]),
            51
        )

        self.assertEqual(before, after)

    def test_availability_list_many_booked_slots(self):

        self.add_slots(50)

        slots = list(
            AvailabilitySlot.objects.filter(
                tutor=self.tutor
            )
        )

        Booking.objects.bulk_create([
            Booking(
                student=self.student,
                slot=slot,
                status=Booking.Status.PENDING
            )
            for slot in slots
        ])

        response, queries = self.measure_page()

        self.assertEqual(
            len(response.context["slots"]),
            51
        )

        self.assertLessEqual(queries, 6)

        for slot in response.context["slots"]:

            self.assertFalse(
                slot.is_available_display
            )

            self.assertFalse(slot.can_modify)

    # ======================================
    # Availability Business Rules
    # ======================================

    def test_future_empty_slot_available(self):

        slot = self.get_display_slot()

        self.assertTrue(slot.is_available_display)
        self.assertTrue(slot.can_modify)
        self.assertEqual(slot.booking_count, 0)
        self.assertEqual(slot.active_booking_count, 0)

    def test_pending_slot_unavailable(self):

        self.create_booking(Booking.Status.PENDING)

        slot = self.get_display_slot()

        self.assertFalse(slot.is_available_display)
        self.assertFalse(slot.can_modify)
        self.assertEqual(slot.active_booking_count, 1)

    def test_confirmed_slot_unavailable(self):

        self.create_booking(Booking.Status.CONFIRMED)

        slot = self.get_display_slot()

        self.assertFalse(slot.is_available_display)
        self.assertFalse(slot.can_modify)

    def test_cancelled_slot_available_but_locked(self):

        self.create_booking(Booking.Status.CANCELLED)

        slot = self.get_display_slot()

        self.assertTrue(slot.is_available_display)
        self.assertFalse(slot.can_modify)
        self.assertEqual(slot.booking_count, 1)
        self.assertEqual(slot.active_booking_count, 0)

    def test_done_slot_unavailable(self):

        AvailabilitySlot.objects.filter(
            pk=self.slot.pk
        ).update(
            date=timezone.localdate() - timedelta(days=1)
        )

        self.create_booking(Booking.Status.DONE)

        slot = self.get_display_slot()

        self.assertFalse(slot.is_available_display)
        self.assertFalse(slot.can_modify)
        self.assertEqual(slot.active_booking_count, 1)

    def test_past_slot_unavailable(self):

        AvailabilitySlot.objects.filter(
            pk=self.slot.pk
        ).update(
            date=timezone.localdate() - timedelta(days=1)
        )

        slot = self.get_display_slot()

        self.assertFalse(slot.is_available_display)
        self.assertFalse(slot.can_modify)

    def test_cancelled_and_pending_bookings(self):

        self.create_booking(Booking.Status.CANCELLED)
        self.create_booking(Booking.Status.PENDING)

        slot = self.get_display_slot()

        self.assertEqual(slot.booking_count, 2)
        self.assertEqual(slot.active_booking_count, 1)
        self.assertFalse(slot.is_available_display)
        self.assertFalse(slot.can_modify)

    def test_multiple_cancelled_bookings(self):

        self.create_booking(Booking.Status.CANCELLED)
        self.create_booking(Booking.Status.CANCELLED)

        slot = self.get_display_slot()

        self.assertEqual(slot.booking_count, 2)
        self.assertEqual(slot.active_booking_count, 0)
        self.assertTrue(slot.is_available_display)
        self.assertFalse(slot.can_modify)

    def test_other_tutor_slots_excluded(self):

        other_slot = AvailabilitySlot.objects.create(
            tutor=self.other_tutor,
            date=self.future_date,
            start_time=time(10),
            end_time=time(11)
        )

        response, queries = self.measure_page()

        slots = list(response.context["slots"])

        self.assertIn(self.slot, slots)
        self.assertNotIn(other_slot, slots)
        self.assertLessEqual(queries, 6)
