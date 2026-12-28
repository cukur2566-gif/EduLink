
from datetime import timedelta, time

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase, APIClient

from accounts.models import Profile
from tutoring.models import Booking
from tutoring.services import AvailabilityService


class APISecurityTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='security_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_student = User.objects.create_user(
            username='security_other_student'
        )

        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username='security_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='security_unapproved'
        )

        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
            is_approved=False
        )

        cls.admin = User.objects.create_superuser(
            username='security_admin',
            email='admin@example.com',
            password='TestPassword123!'
        )

        cls.no_profile_user = User.objects.create_user(
            username='security_no_profile'
        )

        cls.slot = AvailabilityService.create_slot(
            tutor=cls.tutor,
            date=timezone.localdate() + timedelta(days=7),
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        cls.booking_url = reverse(
            'api:booking_list_create'
        )

        cls.course_url = reverse(
            'api:course_list'
        )

    def post_booking(self, data=None):

        if data is None:
            data = {'slot_id': self.slot.pk}

        return self.client.post(
            self.booking_url,
            data,
            format='json'
        )

    # ======================================
    # Guest Permissions
    # ======================================

    def test_guest_cannot_list_bookings(self):

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    def test_guest_cannot_create_booking(self):

        response = self.post_booking()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Booking.objects.count(), 0)

    # ======================================
    # Student Permissions
    # ======================================

    def test_student_can_list_bookings(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 200)

    def test_student_can_create_booking(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking()

        self.assertEqual(response.status_code, 201)

    # ======================================
    # Tutor Permissions
    # ======================================

    def test_tutor_cannot_list_bookings(self):

        self.client.force_authenticate(user=self.tutor)

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    def test_tutor_cannot_create_booking(self):

        self.client.force_authenticate(user=self.tutor)

        response = self.post_booking()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Booking.objects.count(), 0)

    def test_unapproved_tutor_cannot_list_bookings(self):

        self.client.force_authenticate(
            user=self.unapproved_tutor
        )

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    def test_unapproved_tutor_cannot_create_booking(self):

        self.client.force_authenticate(
            user=self.unapproved_tutor
        )

        response = self.post_booking()

        self.assertEqual(response.status_code, 403)

    # ======================================
    # Admin and Missing Profile
    # ======================================

    def test_admin_cannot_list_bookings(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_create_booking(self):

        self.client.force_authenticate(user=self.admin)

        response = self.post_booking()

        self.assertEqual(response.status_code, 403)

    def test_user_without_profile_cannot_list_bookings(self):

        self.client.force_authenticate(
            user=self.no_profile_user
        )

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    def test_user_without_profile_cannot_create_booking(self):

        self.client.force_authenticate(
            user=self.no_profile_user
        )

        response = self.post_booking()

        self.assertEqual(response.status_code, 403)

    def test_superuser_with_student_profile_is_denied(self):

        Profile.objects.create(
            user=self.admin,
            role=Profile.Role.STUDENT
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    # ======================================
    # Mass Assignment Protection
    # ======================================

    def test_cannot_forge_booking_student(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking({
            'slot_id': self.slot.pk,
            'student': self.other_student.pk
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.student_id,
            self.student.pk
        )

    def test_cannot_forge_student_id(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking({
            'slot_id': self.slot.pk,
            'student_id': self.other_student.pk
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.student_id,
            self.student.pk
        )

    def test_cannot_forge_confirmed_status(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking({
            'slot_id': self.slot.pk,
            'status': 'confirmed'
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING
        )

    def test_cannot_forge_done_status(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking({
            'slot_id': self.slot.pk,
            'status': 'done'
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING
        )

    def test_cannot_forge_cancelled_status(self):

        self.client.force_authenticate(user=self.student)

        response = self.post_booking({
            'slot_id': self.slot.pk,
            'status': 'cancelled'
        })

        self.assertEqual(response.status_code, 201)

        booking = Booking.objects.get(
            pk=response.data['id']
        )

        self.assertEqual(
            booking.status,
            Booking.Status.PENDING
        )

    # ======================================
    # HTTP Method Protection
    # ======================================

    def test_booking_put_not_allowed(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.put(
            self.booking_url,
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_booking_patch_not_allowed(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.patch(
            self.booking_url,
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_booking_delete_not_allowed(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.delete(self.booking_url)

        self.assertEqual(response.status_code, 405)

    # ======================================
    # Session Authentication and CSRF
    # ======================================

    def test_session_authenticated_student_can_get(self):

        client = APIClient(enforce_csrf_checks=True)

        client.force_login(self.student)

        response = client.get(self.booking_url)

        self.assertEqual(response.status_code, 200)

    def test_session_post_without_csrf_is_rejected(self):

        client = APIClient(enforce_csrf_checks=True)

        client.force_login(self.student)

        response = client.post(
            self.booking_url,
            {'slot_id': self.slot.pk},
            format='json'
        )

        self.assertEqual(response.status_code, 403)

        self.assertIn(
            'CSRF Failed',
            str(response.data)
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_session_post_with_invalid_csrf_is_rejected(self):

        client = APIClient(enforce_csrf_checks=True)

        client.force_login(self.student)

        client.get(reverse('accounts:login'))

        client.cookies['csrftoken'] = 'A' * 32

        response = client.post(
            self.booking_url,
            {'slot_id': self.slot.pk},
            format='json',
            HTTP_X_CSRFTOKEN='B' * 32
        )

        self.assertEqual(response.status_code, 403)

        self.assertIn(
            'CSRF Failed',
            str(response.data)
        )

        self.assertEqual(Booking.objects.count(), 0)

    def test_session_post_with_valid_csrf_succeeds(self):

        client = APIClient(enforce_csrf_checks=True)

        client.force_login(self.student)

        token = 'A' * 32

        client.cookies['csrftoken'] = token

        response = client.post(
            self.booking_url,
            {'slot_id': self.slot.pk},
            format='json',
            HTTP_X_CSRFTOKEN=token
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            Booking.objects.count(),
            1
        )

    def test_session_logout_blocks_booking_access(self):

        client = APIClient()

        client.force_login(self.student)

        client.logout()

        response = client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)

    # ======================================
    # Public API Access
    # ======================================

    def test_courses_accessible_to_all_roles(self):

        for user in [
            None,
            self.student,
            self.tutor,
            self.unapproved_tutor,
            self.admin,
            self.no_profile_user
        ]:

            with self.subTest(user=user):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    self.course_url
                )

                self.assertEqual(
                    response.status_code,
                    200
                )
