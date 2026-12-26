
from datetime import timedelta, time

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile

from .models import AvailabilitySlot, Booking
from .services import AvailabilityService


User = get_user_model()


class AvailabilityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.tutor = User.objects.create_user(
            username='availability_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True
        )

        cls.other_tutor = User.objects.create_user(
            username='other_tutor'
        )

        Profile.objects.create(
            user=cls.other_tutor,
            role='tutor',
            is_approved=True
        )

        cls.unapproved = User.objects.create_user(
            username='unapproved_tutor'
        )

        Profile.objects.create(
            user=cls.unapproved,
            role='tutor',
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='availability_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        cls.slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(10),
            end_time=time(12)
        )

    def create_slot(
        self,
        tutor=None,
        date=None,
        start=time(13),
        end=time(14)
    ):

        return AvailabilityService.create_slot(
            tutor=tutor or self.tutor,
            date=date or self.future_date,
            start_time=start,
            end_time=end
        )

    def update_slot(self, tutor=None, start=time(13), end=time(14)):

        return AvailabilityService.update_slot(
            tutor=tutor or self.tutor,
            slot_id=self.slot.pk,
            date=self.future_date,
            start_time=start,
            end_time=end
        )

    def delete_slot(self, tutor=None):

        return AvailabilityService.delete_slot(
            tutor=tutor or self.tutor,
            slot_id=self.slot.pk
        )

    def create_booking(self, status=Booking.Status.PENDING):

        return Booking.objects.create(
            student=self.student,
            slot=self.slot,
            status=status
        )

    # Creation and validation

    def test_create_valid_slot(self):

        slot = self.create_slot()

        self.assertEqual(slot.tutor, self.tutor)
        self.assertTrue(slot.is_available)

    def test_reject_overlapping_slot(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(11), end=time(13))

    def test_reject_duplicate_slot(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(10), end=time(12))

    def test_reject_containing_slot(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(9), end=time(13))

    def test_reject_contained_slot(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(10, 30), end=time(11))

    def test_allow_adjacent_slot_after(self):

        slot = self.create_slot(start=time(12), end=time(13))

        self.assertIsNotNone(slot.pk)

    def test_allow_adjacent_slot_before(self):

        slot = self.create_slot(start=time(9), end=time(10))

        self.assertIsNotNone(slot.pk)

    def test_reject_equal_times(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(14), end=time(14))

    def test_reject_reversed_times(self):

        with self.assertRaises(ValidationError):
            self.create_slot(start=time(15), end=time(14))

    def test_reject_past_date(self):

        with self.assertRaises(ValidationError):
            self.create_slot(
                date=timezone.localdate() - timedelta(days=1)
            )

    def test_different_tutors_same_time(self):

        slot = self.create_slot(
            tutor=self.other_tutor,
            start=time(10),
            end=time(12)
        )

        self.assertEqual(slot.tutor, self.other_tutor)

    # Permissions

    def test_student_cannot_create(self):

        with self.assertRaises(PermissionDenied):
            self.create_slot(tutor=self.student)

    def test_unapproved_tutor_cannot_create(self):

        with self.assertRaises(PermissionDenied):
            self.create_slot(tutor=self.unapproved)

    def test_other_tutor_cannot_update(self):

        with self.assertRaises(Http404):
            self.update_slot(tutor=self.other_tutor)

    def test_other_tutor_cannot_delete(self):

        with self.assertRaises(Http404):
            self.delete_slot(tutor=self.other_tutor)

    # Update and delete

    def test_update_valid_slot(self):

        self.update_slot()

        self.slot.refresh_from_db()

        self.assertEqual(self.slot.start_time, time(13))
        self.assertEqual(self.slot.end_time, time(14))

    def test_update_rejects_overlap(self):

        self.create_slot()

        with self.assertRaises(ValidationError):
            self.update_slot(start=time(13), end=time(15))

        self.slot.refresh_from_db()

        self.assertEqual(self.slot.start_time, time(10))

    def test_update_rejects_invalid_times(self):

        with self.assertRaises(ValidationError):
            self.update_slot(start=time(15), end=time(14))

    def test_delete_valid_slot(self):

        self.delete_slot()

        self.assertFalse(
            AvailabilitySlot.objects.filter(
                pk=self.slot.pk
            ).exists()
        )

    def test_booked_slot_cannot_update(self):

        self.create_booking()

        with self.assertRaises(ValidationError):
            self.update_slot()

    def test_booked_slot_cannot_delete(self):

        self.create_booking()

        with self.assertRaises(ValidationError):
            self.delete_slot()

    def test_cancelled_history_cannot_delete(self):

        self.create_booking(Booking.Status.CANCELLED)

        with self.assertRaises(ValidationError):
            self.delete_slot()

    def test_cancelled_history_cannot_update(self):

        self.create_booking(Booking.Status.CANCELLED)

        with self.assertRaises(ValidationError):
            self.update_slot()

    def test_cancelled_slot_is_available(self):

        self.create_booking(Booking.Status.CANCELLED)

        self.assertTrue(self.slot.is_available)

    def test_booked_slot_is_unavailable(self):

        self.create_booking()

        self.assertFalse(self.slot.is_available)

    def test_past_slot_cannot_update(self):

        AvailabilitySlot.objects.filter(
            pk=self.slot.pk
        ).update(
            date=timezone.localdate() - timedelta(days=1)
        )

        with self.assertRaises(ValidationError):
            self.update_slot()

    def test_past_slot_cannot_delete(self):

        AvailabilitySlot.objects.filter(
            pk=self.slot.pk
        ).update(
            date=timezone.localdate() - timedelta(days=1)
        )

        with self.assertRaises(ValidationError):
            self.delete_slot()

    # View tests

    def test_guest_redirected_to_login(self):

        response = self.client.get(
            reverse('tutoring:tutor_availability_list')
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse('accounts:login'),
            response.url
        )

    def test_student_access_denied(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse('tutoring:tutor_availability_list')
        )

        self.assertEqual(response.status_code, 403)

    def test_unapproved_tutor_access_denied(self):

        self.client.force_login(self.unapproved)

        response = self.client.get(
            reverse('tutoring:tutor_availability_list')
        )

        self.assertEqual(response.status_code, 403)

    def test_approved_tutor_can_view_slots(self):

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse('tutoring:tutor_availability_list')
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, 'Manage Availability')

    def test_list_only_owned_slots(self):

        other_slot = self.create_slot(
            tutor=self.other_tutor
        )

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse('tutoring:tutor_availability_list')
        )

        slots = list(response.context['slots'])

        self.assertIn(self.slot, slots)
        self.assertNotIn(other_slot, slots)

    def test_create_page(self):

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse('tutoring:tutor_availability_create')
        )

        self.assertEqual(response.status_code, 200)

    def test_create_post(self):

        self.client.force_login(self.tutor)

        response = self.client.post(
            reverse('tutoring:tutor_availability_create'),
            {
                'date': self.future_date.isoformat(),
                'start_time': '13:00',
                'end_time': '14:00'
            }
        )

        self.assertRedirects(
            response,
            reverse('tutoring:tutor_availability_list')
        )

        self.assertEqual(
            AvailabilitySlot.objects.filter(
                tutor=self.tutor
            ).count(),
            2
        )

    def test_invalid_create_post(self):

        self.client.force_login(self.tutor)

        response = self.client.post(
            reverse('tutoring:tutor_availability_create'),
            {
                'date': self.future_date.isoformat(),
                'start_time': '11:00',
                'end_time': '13:00'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(response.context['form'].errors)

        self.assertEqual(
            AvailabilitySlot.objects.count(),
            1
        )

    def test_update_page(self):

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse(
                'tutoring:tutor_availability_update',
                args=[self.slot.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_update_post(self):

        self.client.force_login(self.tutor)

        response = self.client.post(
            reverse(
                'tutoring:tutor_availability_update',
                args=[self.slot.pk]
            ),
            {
                'date': self.future_date.isoformat(),
                'start_time': '13:00',
                'end_time': '14:00'
            }
        )

        self.assertRedirects(
            response,
            reverse('tutoring:tutor_availability_list')
        )

        self.slot.refresh_from_db()

        self.assertEqual(self.slot.start_time, time(13))

    def test_delete_get_does_not_delete(self):

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse(
                'tutoring:tutor_availability_delete',
                args=[self.slot.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            AvailabilitySlot.objects.filter(
                pk=self.slot.pk
            ).exists()
        )

    def test_delete_post(self):

        self.client.force_login(self.tutor)

        response = self.client.post(
            reverse(
                'tutoring:tutor_availability_delete',
                args=[self.slot.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse('tutoring:tutor_availability_list')
        )

        self.assertFalse(
            AvailabilitySlot.objects.filter(
                pk=self.slot.pk
            ).exists()
        )

    def test_other_tutor_update_view_returns_404(self):

        self.client.force_login(self.other_tutor)

        response = self.client.get(
            reverse(
                'tutoring:tutor_availability_update',
                args=[self.slot.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_other_tutor_delete_view_returns_404(self):

        self.client.force_login(self.other_tutor)

        response = self.client.post(
            reverse(
                'tutoring:tutor_availability_delete',
                args=[self.slot.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            AvailabilitySlot.objects.filter(
                pk=self.slot.pk
            ).exists()
        )
