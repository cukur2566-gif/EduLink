
from datetime import timedelta, time

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking
from tutoring.services import AvailabilityService


class BookingAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='booking_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_student = User.objects.create_user(
            username='other_booking_student'
        )

        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username='booking_tutor',
            first_name='Approved',
            last_name='Tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='unapproved_booking_tutor'
        )

        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        cls.available_slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(9, 0),
            end_time=time(10, 0)
        )

        cls.booked_slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        cls.other_slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(11, 0),
            end_time=time(12, 0)
        )

        cls.cancelled_slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=cls.future_date,
            start_time=time(12, 0),
            end_time=time(13, 0)
        )

        cls.past_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=timezone.localdate() - timedelta(days=1),
            start_time=time(9, 0),
            end_time=time(10, 0)
        )

        cls.unapproved_slot = AvailabilitySlot.objects.create(
            tutor=cls.unapproved_tutor,
            date=cls.future_date,
            start_time=time(9, 0),
            end_time=time(10, 0)
        )

        cls.booking = Booking.objects.create(
            student=cls.student,
            slot=cls.booked_slot,
            status=Booking.Status.PENDING,
            note='My private booking note.'
        )

        cls.other_booking = Booking.objects.create(
            student=cls.other_student,
            slot=cls.other_slot,
            status=Booking.Status.CONFIRMED,
            note='Other student private note.'
        )

        cls.cancelled_booking = Booking.objects.create(
            student=cls.student,
            slot=cls.cancelled_slot,
            status=Booking.Status.CANCELLED
        )

        cls.url = reverse('api:booking_list_create')

    def setUp(self):

        self.client.force_authenticate(
            user=self.student
        )

    def create_booking(self, data):

        return self.client.post(
            self.url,
            data,
            format='json'
        )

    # ======================================
    # GET Bookings
    # ======================================

    def test_student_can_list_bookings(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_student_sees_own_bookings(self):

        response = self.client.get(self.url)

        ids = {item['id'] for item in response.data}

        self.assertEqual(
            ids,
            {
                self.booking.pk,
                self.cancelled_booking.pk
            }
        )

    def test_other_student_booking_is_hidden(self):

        response = self.client.get(self.url)

        ids = [item['id'] for item in response.data]

        self.assertNotIn(
            self.other_booking.pk,
            ids
        )

    def test_other_student_sees_only_own_bookings(self):

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.get(self.url)

        ids = [item['id'] for item in response.data]

        self.assertEqual(
            ids,
            [self.other_booking.pk]
        )

    def test_other_student_private_note_hidden(self):

        response = self.client.get(self.url)

        self.assertNotContains(
            response,
            'Other student private note.'
        )

    def test_empty_booking_list(self):

        Booking.objects.filter(
            student=self.student
        ).delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_cancelled_bookings_are_included(self):

        response = self.client.get(self.url)

        statuses = [
            item['status']
            for item in response.data
        ]

        self.assertIn('cancelled', statuses)

    def test_booking_slot_serialization(self):

        response = self.client.get(self.url)

        item = next(
            item for item in response.data
            if item['id'] == self.booking.pk
        )

        self.assertEqual(
            item['slot']['id'],
            self.booked_slot.pk
        )

        self.assertEqual(
            item['slot']['tutor_name'],
            'Approved Tutor'
        )

    def test_booking_status_display(self):

        response = self.client.get(self.url)

        item = next(
            item for item in response.data
            if item['id'] == self.booking.pk
        )

        self.assertEqual(
            item['status_display'],
            'Pending'
        )

    def test_booking_note_serialization(self):

        response = self.client.get(self.url)

        item = next(
            item for item in response.data
            if item['id'] == self.booking.pk
        )

        self.assertEqual(
            item['note'],
            'My private booking note.'
        )

    # ======================================
    # Successful POST Requests
    # ======================================

    def test_create_booking(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': 'Learn Django.'
        })

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Booking.objects.filter(
                student=self.student,
                slot=self.available_slot
            ).exists()
        )

    def test_booking_owner_is_authenticated_student(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.student_id,
            self.student.pk
        )

    def test_new_booking_status_is_pending(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['status'],
            'pending'
        )

    def test_create_booking_without_note(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['note'], '')

    def test_create_booking_with_blank_note(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': ''
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['note'], '')

    def test_booking_note_is_trimmed(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': '  Django session  '
        })

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data['note'],
            'Django session'
        )

    def test_note_maximum_allowed_length(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': 'A' * 1000
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data['note']), 1000)

    def test_new_booking_appears_in_list(self):

        created = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(created.status_code, 201)

        response = self.client.get(self.url)

        ids = [item['id'] for item in response.data]

        self.assertIn(created.data['id'], ids)

    def test_cancelled_slot_can_be_rebooked(self):

        response = self.create_booking({
            'slot_id': self.cancelled_slot.pk
        })

        self.assertEqual(response.status_code, 201)

        self.cancelled_booking.refresh_from_db()

        self.assertEqual(
            self.cancelled_booking.status,
            Booking.Status.CANCELLED
        )

    def test_booking_response_contains_slot(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data['slot']['id'],
            self.available_slot.pk
        )

    # ======================================
    # Invalid POST Requests
    # ======================================

    def test_missing_slot_id(self):

        response = self.create_booking({})

        self.assertEqual(response.status_code, 400)
        self.assertIn('slot_id', response.data)

    def test_zero_slot_id(self):

        response = self.create_booking({
            'slot_id': 0
        })

        self.assertEqual(response.status_code, 400)

    def test_negative_slot_id(self):

        response = self.create_booking({
            'slot_id': -1
        })

        self.assertEqual(response.status_code, 400)

    def test_invalid_slot_id_type(self):

        response = self.create_booking({
            'slot_id': 'invalid'
        })

        self.assertEqual(response.status_code, 400)

    def test_null_slot_id(self):

        response = self.create_booking({
            'slot_id': None
        })

        self.assertEqual(response.status_code, 400)

    def test_nonexistent_slot_returns_404(self):

        response = self.create_booking({
            'slot_id': 99999999
        })

        self.assertEqual(response.status_code, 404)

    def test_long_note_rejected(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': 'A' * 1001
        })

        self.assertEqual(response.status_code, 400)
        self.assertIn('note', response.data)

    def test_null_note_rejected(self):

        response = self.create_booking({
            'slot_id': self.available_slot.pk,
            'note': None
        })

        self.assertEqual(response.status_code, 400)

    def test_invalid_request_does_not_create_booking(self):

        before = Booking.objects.count()

        response = self.create_booking({
            'slot_id': 0
        })

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Booking.objects.count(),
            before
        )

    # ======================================
    # Business Rules
    # ======================================

    def test_duplicate_booking_rejected(self):

        response = self.create_booking({
            'slot_id': self.booked_slot.pk
        })

        self.assertEqual(response.status_code, 400)

    def test_other_student_booked_slot_rejected(self):

        response = self.create_booking({
            'slot_id': self.other_slot.pk
        })

        self.assertEqual(response.status_code, 400)

    def test_past_slot_rejected(self):

        response = self.create_booking({
            'slot_id': self.past_slot.pk
        })

        self.assertEqual(response.status_code, 400)

    def test_unapproved_tutor_rejected(self):

        response = self.create_booking({
            'slot_id': self.unapproved_slot.pk
        })

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            'This tutor is not approved.',
            str(response.data)
        )

    def test_second_booking_attempt_rejected(self):

        first = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        second = self.create_booking({
            'slot_id': self.available_slot.pk
        })

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 400)

        self.assertEqual(
            Booking.objects.filter(
                slot=self.available_slot
            ).count(),
            1
        )

    def test_failed_booking_preserves_existing_data(self):

        before = Booking.objects.count()

        response = self.create_booking({
            'slot_id': self.booked_slot.pk
        })

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Booking.objects.count(),
            before
        )
