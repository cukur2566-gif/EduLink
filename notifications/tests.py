from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from notifications.models import Notification
from tutoring.models import AvailabilitySlot, Booking
from tutoring.services import BookingService, ReviewService

User = get_user_model()


class NotificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username='notif_student',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT,
        )

        cls.other_student = User.objects.create_user(
            username='notif_other_student',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT,
        )

        cls.tutor = User.objects.create_user(
            username='notif_tutor',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
        )

        future = timezone.localdate() + timedelta(days=7)
        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=future,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        cls.booking = Booking.objects.create(
            student=cls.student,
            slot=cls.slot,
            status=Booking.Status.PENDING,
        )

    def test_confirmation_notifies_student(self):
        BookingService.change_status(
            actor=self.tutor,
            booking_id=self.booking.pk,
            new_status=Booking.Status.CONFIRMED,
        )

        notification = Notification.objects.get(
            user=self.student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
        )
        self.assertEqual(notification.booking, self.booking)
        self.assertFalse(notification.is_read)

    def test_tutor_rejection_notifies_student(self):
        BookingService.change_status(
            actor=self.tutor,
            booking_id=self.booking.pk,
            new_status=Booking.Status.CANCELLED,
        )

        self.assertTrue(
            Notification.objects.filter(
                user=self.student,
                kind=Notification.Kind.BOOKING_REJECTED,
                booking=self.booking,
            ).exists()
        )

    def test_student_cancellation_notifies_tutor(self):
        BookingService.change_status(
            actor=self.student,
            booking_id=self.booking.pk,
            new_status=Booking.Status.CANCELLED,
        )

        self.assertTrue(
            Notification.objects.filter(
                user=self.tutor,
                kind=Notification.Kind.BOOKING_CANCELLED,
                booking=self.booking,
            ).exists()
        )

    def test_completion_notifies_student(self):
        BookingService.change_status(
            actor=self.tutor,
            booking_id=self.booking.pk,
            new_status=Booking.Status.CONFIRMED,
        )

        past = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        past_booking = Booking.objects.create(
            student=self.student,
            slot=past,
            status=Booking.Status.CONFIRMED,
        )

        BookingService.change_status(
            actor=self.tutor,
            booking_id=past_booking.pk,
            new_status=Booking.Status.DONE,
        )

        self.assertTrue(
            Notification.objects.filter(
                user=self.student,
                kind=Notification.Kind.BOOKING_COMPLETED,
                booking=past_booking,
            ).exists()
        )

    def test_review_notifies_tutor(self):
        past = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        past_booking = Booking.objects.create(
            student=self.student,
            slot=past,
            status=Booking.Status.DONE,
        )

        ReviewService.create_review(
            student=self.student,
            booking_id=past_booking.pk,
            rating=5,
            comment='Great session.',
        )

        self.assertTrue(
            Notification.objects.filter(
                user=self.tutor,
                kind=Notification.Kind.REVIEW_RECEIVED,
                booking=past_booking,
            ).exists()
        )

    def test_navbar_shows_unread_badge(self):
        Notification.objects.create(
            user=self.student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
            message='Your booking was confirmed.',
            booking=self.booking,
        )

        self.client.force_login(self.student)
        response = self.client.get(reverse('accounts:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'badge rounded-pill text-bg-danger')
        self.assertContains(
            response, f'href="{reverse("notifications:list")}"'
        )

    def test_list_shows_only_own_notifications(self):
        own = Notification.objects.create(
            user=self.student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
            message='Own notification text.',
        )
        Notification.objects.create(
            user=self.other_student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
            message='Other notification text.',
        )

        self.client.force_login(self.student)
        response = self.client.get(reverse('notifications:list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, own.message)
        self.assertNotContains(response, 'Other notification text.')

    def test_mark_read_only_for_owner_and_post(self):
        own = Notification.objects.create(
            user=self.student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
            message='Mark me.',
        )

        self.client.force_login(self.other_student)
        response = self.client.post(
            reverse('notifications:mark_read', kwargs={'pk': own.pk})
        )
        self.assertEqual(response.status_code, 404)
        own.refresh_from_db()
        self.assertFalse(own.is_read)

        self.client.force_login(self.student)
        response = self.client.get(
            reverse('notifications:mark_read', kwargs={'pk': own.pk})
        )
        self.assertEqual(response.status_code, 405)

        response = self.client.post(
            reverse('notifications:mark_read', kwargs={'pk': own.pk})
        )
        self.assertRedirects(response, reverse('notifications:list'))
        own.refresh_from_db()
        self.assertTrue(own.is_read)

    def test_mark_all_read(self):
        Notification.objects.create(
            user=self.student,
            kind=Notification.Kind.BOOKING_CONFIRMED,
            message='First.',
        )
        Notification.objects.create(
            user=self.student,
            kind=Notification.Kind.BOOKING_COMPLETED,
            message='Second.',
        )

        self.client.force_login(self.student)
        response = self.client.post(
            reverse('notifications:mark_all_read')
        )

        self.assertRedirects(response, reverse('notifications:list'))
        self.assertEqual(
            Notification.objects.filter(
                user=self.student,
                is_read=False,
            ).count(),
            0,
        )

    def test_visitor_redirected_and_admin_denied(self):
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

        admin = User.objects.create_superuser(
            username='notif_admin',
            password='TestPassword123!',
            email='admin@example.com',
        )
        self.client.force_login(admin)
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 403)
