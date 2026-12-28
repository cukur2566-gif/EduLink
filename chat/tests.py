from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from chat.models import ChatMessage
from notifications.models import Notification
from tutoring.models import AvailabilitySlot, Booking

User = get_user_model()


class ChatTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username='chat_student',
            password='TestPassword123!',
            first_name='Chat',
            last_name='Student',
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT,
        )

        cls.other_student = User.objects.create_user(
            username='chat_other_student',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT,
        )

        cls.tutor = User.objects.create_user(
            username='chat_tutor',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='chat_unapproved',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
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
            status=Booking.Status.CONFIRMED,
        )
        cls.cancelled_booking = Booking.objects.create(
            student=cls.student,
            slot=cls.slot,
            status=Booking.Status.CANCELLED,
        )

    def thread_url(self, booking=None):
        return reverse(
            'chat:thread',
            kwargs={'booking_id': (booking or self.booking).pk},
        )

    def test_student_and_tutor_can_chat(self):
        self.client.force_login(self.student)
        response = self.client.post(
            self.thread_url(),
            {'body': 'Hello, can you explain Django ORM?'},
        )
        self.assertRedirects(response, self.thread_url())

        message = ChatMessage.objects.get(booking=self.booking)
        self.assertEqual(message.sender, self.student)
        self.assertTrue(
            Notification.objects.filter(
                user=self.tutor,
                kind=Notification.Kind.MESSAGE_RECEIVED,
                booking=self.booking,
            ).exists()
        )

        self.client.force_login(self.tutor)
        response = self.client.get(self.thread_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django ORM')
        self.assertFalse(
            ChatMessage.objects.filter(
                pk=message.pk, is_read=False
            ).exists()
        )

        response = self.client.post(
            self.thread_url(),
            {'body': 'Sure, see you then!'},
        )
        self.assertRedirects(response, self.thread_url())
        self.assertEqual(
            ChatMessage.objects.filter(booking=self.booking).count(),
            2,
        )
        self.assertTrue(
            Notification.objects.filter(
                user=self.student,
                kind=Notification.Kind.MESSAGE_RECEIVED,
            ).exists()
        )

    def test_incoming_messages_marked_read_on_get(self):
        ChatMessage.objects.create(
            booking=self.booking,
            sender=self.tutor,
            body='Prepare your questions.',
        )

        self.client.force_login(self.student)
        response = self.client.get(self.thread_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            ChatMessage.objects.filter(is_read=False).count(),
            0,
        )

    def test_blank_and_too_long_messages_rejected(self):
        self.client.force_login(self.student)

        response = self.client.post(
            self.thread_url(),
            {'body': '   '},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            ChatMessage.objects.filter(booking=self.booking).count(),
            0,
        )

        response = self.client.post(
            self.thread_url(),
            {'body': 'x' * 2001},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            ChatMessage.objects.filter(booking=self.booking).count(),
            0,
        )

    def test_cancelled_booking_chat_is_read_only(self):
        ChatMessage.objects.create(
            booking=self.cancelled_booking,
            sender=self.student,
            body='Old message.',
        )

        self.client.force_login(self.student)
        response = self.client.get(
            self.thread_url(self.cancelled_booking)
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'read-only')

        response = self.client.post(
            self.thread_url(self.cancelled_booking),
            {'body': 'Should not be sent.'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            ChatMessage.objects.filter(
                booking=self.cancelled_booking
            ).count(),
            1,
        )

    def test_unauthorized_users_cannot_access_thread(self):
        url = self.thread_url()

        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

        for user in (
            self.other_student,
            self.unapproved_tutor,
        ):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(
                self.client.post(
                    url, {'body': 'Intruder'}
                ).status_code,
                403,
            )

        admin = User.objects.create_superuser(
            username='chat_admin',
            password='TestPassword123!',
            email='admin@example.com',
        )
        self.client.force_login(admin)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_inbox_lists_only_own_bookings(self):
        other_booking = Booking.objects.create(
            student=self.other_student,
            slot=self.slot,
            status=Booking.Status.PENDING,
        )

        self.client.force_login(self.student)
        response = self.client.get(reverse('chat:inbox'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'Booking #{self.booking.pk}')
        self.assertNotContains(
            response, f'Booking #{other_booking.pk}'
        )

        self.client.force_login(self.unapproved_tutor)
        self.assertEqual(
            self.client.get(reverse('chat:inbox')).status_code,
            403,
        )
