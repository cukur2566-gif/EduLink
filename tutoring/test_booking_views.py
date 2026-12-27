
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking

User = get_user_model()

class BookingViewTests(TestCase):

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
            "student", Profile.Role.STUDENT
        )

        cls.other_student = create_user(
            "other_student", Profile.Role.STUDENT
        )

        cls.tutor = create_user(
            "tutor", Profile.Role.TUTOR, True
        )

        cls.other_tutor = create_user(
            "other_tutor", Profile.Role.TUTOR, True
        )

        cls.unapproved_tutor = create_user(
            "unapproved", Profile.Role.TUTOR
        )

        future_date = timezone.localdate() + timedelta(days=7)

        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=future_date,
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        cls.free_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=future_date,
            start_time=time(11, 0),
            end_time=time(12, 0),
        )

        cls.past_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=timezone.localdate() - timedelta(days=1),
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        cls.unapproved_slot = AvailabilitySlot.objects.create(
            tutor=cls.unapproved_tutor,
            date=future_date,
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        cls.booking = Booking.objects.create(
            student=cls.student,
            slot=cls.slot,
            status=Booking.Status.PENDING,
            note="Learn Django ORM.",
        )

    def url(self, name, **kwargs):
        return reverse(
            f"tutoring:{name}",
            kwargs=kwargs or None,
        )

    def login(self, user):
        self.client.force_login(user)

    def booking_status(self):
        self.booking.refresh_from_db()
        return self.booking.status

    def historical_booking(self, status):
        return Booking.objects.create(
            student=self.student,
            slot=self.past_slot,
            status=status,
        )

    # Guest permissions

    def test_guest_student_list_redirects(self):
        response = self.client.get(
            self.url("student_booking_list")
        )
        self.assertEqual(response.status_code, 302)

    def test_guest_tutor_list_redirects(self):
        response = self.client.get(
            self.url("tutor_booking_list")
        )
        self.assertEqual(response.status_code, 302)

    def test_guest_booking_create_redirects(self):
        response = self.client.get(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            )
        )
        self.assertEqual(response.status_code, 302)

    def test_guest_cannot_confirm_booking(self):
        response = self.client.post(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )

    # Student views

    def test_student_booking_list(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pending")

    def test_student_booking_detail(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_detail", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Learn Django ORM.")

    def test_student_cannot_view_other_booking(self):
        self.login(self.other_student)

        response = self.client.get(
            self.url("student_booking_detail", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_student_list_excludes_other_bookings(self):
        self.login(self.other_student)

        response = self.client.get(
            self.url("student_booking_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["bookings"]), 0)

    def test_student_can_filter_pending_bookings(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_list"),
            {"status": "pending"},
        )

        self.assertEqual(len(response.context["bookings"]), 1)

    def test_student_can_filter_cancelled_bookings(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_list"),
            {"status": "cancelled"},
        )

        self.assertEqual(len(response.context["bookings"]), 0)

    def test_invalid_status_filter_is_ignored(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_list"),
            {"status": "invalid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["bookings"]), 1)

    # Booking creation

    def test_booking_form_page(self):
        self.login(self.student)

        response = self.client.get(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_student_can_create_booking(self):
        self.login(self.student)

        response = self.client.post(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            ),
            {"note": "Learn REST APIs"},
        )

        self.assertEqual(response.status_code, 302)

        booking = Booking.objects.get(slot=self.free_slot)

        self.assertEqual(booking.student, self.student)
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertEqual(booking.note, "Learn REST APIs")

    def test_invalid_note_does_not_create_booking(self):
        self.login(self.student)

        response = self.client.post(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            ),
            {"note": "a" * 1001},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Booking.objects.filter(slot=self.free_slot).exists()
        )

    def test_duplicate_booking_is_rejected(self):
        self.login(self.student)

        response = self.client.post(
            self.url(
                "student_booking_create",
                slot_id=self.slot.pk,
            ),
            {"note": "Duplicate"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Booking.objects.filter(slot=self.slot).count(), 1
        )

    def test_unapproved_tutor_slot_returns_404(self):
        self.login(self.student)

        response = self.client.get(
            self.url(
                "student_booking_create",
                slot_id=self.unapproved_slot.pk,
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_missing_slot_returns_404(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_create", slot_id=999999)
        )

        self.assertEqual(response.status_code, 404)

    def test_submitted_status_and_student_are_ignored(self):
        self.login(self.student)

        response = self.client.post(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            ),
            {
                "note": "Test",
                "status": "confirmed",
                "student": self.other_student.pk,
                "slot": self.slot.pk,
            },
        )

        self.assertEqual(response.status_code, 302)

        booking = Booking.objects.get(slot=self.free_slot)

        self.assertEqual(booking.student, self.student)
        self.assertEqual(booking.status, Booking.Status.PENDING)

    # Student cancellation

    def test_cancel_get_does_not_change_status(self):
        self.login(self.student)

        response = self.client.get(
            self.url("student_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )

    def test_student_can_cancel_booking(self):
        self.login(self.student)

        response = self.client.post(
            self.url("student_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.booking_status(), Booking.Status.CANCELLED
        )
        self.assertTrue(self.slot.is_available)

    def test_student_cannot_cancel_other_booking(self):
        self.login(self.other_student)

        response = self.client.post(
            self.url("student_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )

    def test_student_can_cancel_past_pending_booking(self):
        self.login(self.student)

        booking = self.historical_booking(Booking.Status.PENDING)

        response = self.client.get(
            self.url("student_booking_detail", pk=booking.pk)
        )

        self.assertTrue(response.context["can_cancel"])

        response = self.client.post(
            self.url("student_booking_cancel", pk=booking.pk)
        )

        self.assertEqual(response.status_code, 302)

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_student_cannot_cancel_past_confirmed_booking(self):
        self.login(self.student)

        booking = self.historical_booking(Booking.Status.CONFIRMED)

        response = self.client.get(
            self.url("student_booking_detail", pk=booking.pk)
        )

        self.assertFalse(response.context["can_cancel"])

        response = self.client.post(
            self.url("student_booking_cancel", pk=booking.pk)
        )

        self.assertEqual(response.status_code, 302)

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CONFIRMED)

    # Tutor views

    def test_tutor_booking_list(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["bookings"]), 1)

    def test_tutor_booking_detail(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_detail", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["can_confirm"])
        self.assertTrue(response.context["can_cancel"])
        self.assertFalse(response.context["can_complete"])

    def test_other_tutor_cannot_view_booking(self):
        self.login(self.other_tutor)

        response = self.client.get(
            self.url("tutor_booking_detail", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 404)

    def test_other_tutor_list_excludes_booking(self):
        self.login(self.other_tutor)

        response = self.client.get(
            self.url("tutor_booking_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["bookings"]), 0)

    def test_tutor_can_filter_bookings(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_list"),
            {"status": "pending"},
        )

        self.assertEqual(len(response.context["bookings"]), 1)

    # Tutor status transitions

    def test_tutor_can_confirm_booking(self):
        self.login(self.tutor)

        response = self.client.post(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.booking_status(), Booking.Status.CONFIRMED
        )

    def test_tutor_can_reject_booking(self):
        self.login(self.tutor)

        response = self.client.post(
            self.url("tutor_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.booking_status(), Booking.Status.CANCELLED
        )

    def test_other_tutor_cannot_confirm_booking(self):
        self.login(self.other_tutor)

        response = self.client.post(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )

    def test_tutor_can_cancel_past_pending_booking(self):
        self.login(self.tutor)

        booking = self.historical_booking(Booking.Status.PENDING)

        response = self.client.get(
            self.url("tutor_booking_detail", pk=booking.pk)
        )

        self.assertTrue(response.context["can_cancel"])
        self.assertFalse(response.context["can_confirm"])

        response = self.client.post(
            self.url("tutor_booking_cancel", pk=booking.pk)
        )

        self.assertEqual(response.status_code, 302)

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.CANCELLED)

    def test_tutor_can_complete_ended_session(self):
        self.login(self.tutor)

        booking = self.historical_booking(Booking.Status.CONFIRMED)

        response = self.client.get(
            self.url("tutor_booking_detail", pk=booking.pk)
        )

        self.assertTrue(response.context["can_complete"])
        self.assertFalse(response.context["can_cancel"])

        response = self.client.post(
            self.url("tutor_booking_complete", pk=booking.pk)
        )

        self.assertEqual(response.status_code, 302)

        booking.refresh_from_db()

        self.assertEqual(booking.status, Booking.Status.DONE)

    def test_tutor_cannot_complete_future_session(self):
        self.login(self.tutor)

        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.CONFIRMED
        )

        response = self.client.post(
            self.url("tutor_booking_complete", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.booking_status(), Booking.Status.CONFIRMED
        )

    # Role permissions

    def test_student_cannot_access_tutor_list(self):
        self.login(self.student)

        response = self.client.get(
            self.url("tutor_booking_list")
        )

        self.assertEqual(response.status_code, 403)

    def test_student_cannot_confirm_booking(self):
        self.login(self.student)

        response = self.client.post(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 403)

    def test_tutor_cannot_access_student_list(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("student_booking_list")
        )

        self.assertEqual(response.status_code, 403)

    def test_tutor_cannot_create_student_booking(self):
        self.login(self.tutor)

        response = self.client.post(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            ),
            {"note": "Unauthorized"},
        )

        self.assertEqual(response.status_code, 403)

    def test_unapproved_tutor_cannot_manage_bookings(self):
        self.login(self.unapproved_tutor)

        response = self.client.get(
            self.url("tutor_booking_list")
        )

        self.assertEqual(response.status_code, 403)

    # HTTP methods

    def test_confirm_requires_post(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 405)

    def test_tutor_cancel_requires_post(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 405)

    def test_complete_requires_post(self):
        self.login(self.tutor)

        response = self.client.get(
            self.url("tutor_booking_complete", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 405)

    # CSRF protection

    def test_booking_creation_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            self.url(
                "student_booking_create",
                slot_id=self.free_slot.pk,
            ),
            {"note": "No CSRF token"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            Booking.objects.filter(slot=self.free_slot).exists()
        )

    def test_student_cancellation_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            self.url("student_booking_cancel", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )

    def test_tutor_confirmation_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.tutor)

        response = client.post(
            self.url("tutor_booking_confirm", pk=self.booking.pk)
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self.booking_status(), Booking.Status.PENDING
        )