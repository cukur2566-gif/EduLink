from datetime import timedelta
from io import StringIO

from django.contrib.auth import authenticate, get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from courses.models import Course, Enrollment, Lesson
from tutoring.models import AvailabilitySlot, Booking, Review

User = get_user_model()


class SeedDemoDataCommandTests(TestCase):

    def test_seed_command_is_idempotent_and_sets_demo_passwords(self):
        out = StringIO()

        call_command('seed_demo_data', stdout=out)
        first_counts = (
            User.objects.count(),
            Course.objects.count(),
            Lesson.objects.count(),
            Enrollment.objects.count(),
            AvailabilitySlot.objects.count(),
            Booking.objects.count(),
            Review.objects.count(),
        )

        call_command('seed_demo_data', stdout=out)
        second_counts = (
            User.objects.count(),
            Course.objects.count(),
            Lesson.objects.count(),
            Enrollment.objects.count(),
            AvailabilitySlot.objects.count(),
            Booking.objects.count(),
            Review.objects.count(),
        )

        self.assertEqual(first_counts, second_counts)

        for username in ('Abdullah', 'tutor_demo', 'student_demo'):
            self.assertIsNotNone(
                authenticate(
                    username=username,
                    password='EduLink@2027',
                )
            )

        tutor = User.objects.get(username='tutor_demo')
        self.assertTrue(tutor.profile.is_approved)

    def test_admin_password_is_private_and_not_reset_on_rerun(self):
        out = StringIO()
        private_password = 'PrivateAdmin#2027!'

        call_command('seed_demo_data', '--admin-password', private_password, stdout=out)
        call_command('seed_demo_data', stdout=out)

        self.assertTrue(authenticate(username='Abdullah', password=private_password))
        self.assertIsNone(authenticate(username='Abdullah', password='EduLink@2027'))

    def test_demo_slots_cover_next_60_days(self):
        call_command('seed_demo_data', stdout=StringIO())

        today = timezone.localdate()
        future_dates = set(
            AvailabilitySlot.objects.filter(date__gte=today)
            .values_list('date', flat=True)
        )
        self.assertEqual(len(future_dates), 30)
        self.assertEqual(max(future_dates), today + timedelta(days=60))
