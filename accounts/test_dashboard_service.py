
from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User, AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import TestCase, RequestFactory
from django.utils import timezone

from accounts.models import Profile
from accounts.services import DashboardService
from courses.models import Category, Course, Enrollment
from tutoring.models import AvailabilitySlot, Booking, Review


class DashboardServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username="student"
        )

        Profile.objects.create(
            user=cls.student,
            role="student"
        )

        cls.other_student = User.objects.create_user(
            username="other_student"
        )

        Profile.objects.create(
            user=cls.other_student,
            role="student"
        )

        cls.tutor = User.objects.create_user(
            username="tutor"
        )

        Profile.objects.create(
            user=cls.tutor,
            role="tutor",
            is_approved=True
        )

        cls.other_tutor = User.objects.create_user(
            username="other_tutor"
        )

        Profile.objects.create(
            user=cls.other_tutor,
            role="tutor",
            is_approved=True
        )

        cls.unapproved_tutor = User.objects.create_user(
            username="unapproved_tutor"
        )

        Profile.objects.create(
            user=cls.unapproved_tutor,
            role="tutor",
            is_approved=False
        )

        cls.category = Category.objects.create(
            name="Programming"
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title="Django Course",
            description="Learn Django",
            price=Decimal("50.00"),
            is_published=True
        )

        cls.draft_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title="Draft Course",
            description="Draft content",
            price=Decimal("30.00"),
            is_published=False
        )

        cls.other_course = Course.objects.create(
            tutor=cls.other_tutor,
            category=cls.category,
            title="Python Course",
            description="Learn Python",
            price=Decimal("40.00"),
            is_published=True
        )

        Enrollment.objects.create(
            student=cls.student,
            course=cls.course
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

        cls.past_date = (
            timezone.localdate() - timedelta(days=7)
        )

    def student_stats(self, student=None, favorites=None):

        request = RequestFactory().get(
            "/accounts/dashboard/"
        )

        request.user = student or self.student

        request.session = {
            "favorite_courses": favorites or []
        }

        return DashboardService.student_statistics(
            request
        )

    def create_slot(
        self,
        tutor=None,
        date=None,
        hour=10
    ):

        return AvailabilitySlot.objects.create(
            tutor=tutor or self.tutor,
            date=date or self.future_date,
            start_time=time(hour, 0),
            end_time=time(hour + 1, 0)
        )

    def create_booking(
        self,
        status,
        student=None,
        tutor=None,
        hour=10
    ):

        date = (
            self.past_date
            if status == Booking.Status.DONE
            else self.future_date
        )

        slot = self.create_slot(
            tutor=tutor,
            date=date,
            hour=hour
        )

        return Booking.objects.create(
            student=student or self.student,
            slot=slot,
            status=status
        )

    # Student Statistics

    def test_student_enrolled_courses_count(self):

        stats = self.student_stats()

        self.assertEqual(
            stats["enrolled_courses_count"], 1
        )

    def test_student_empty_statistics(self):

        stats = self.student_stats(
            student=self.other_student
        )

        self.assertTrue(
            all(value == 0 for value in stats.values())
        )

    def test_student_favorites_count(self):

        stats = self.student_stats(
            favorites=[self.course.pk]
        )

        self.assertEqual(stats["favorites_count"], 1)

    def test_student_draft_favorite_excluded(self):

        stats = self.student_stats(
            favorites=[self.draft_course.pk]
        )

        self.assertEqual(stats["favorites_count"], 0)

    def test_student_duplicate_favorites_not_counted(self):

        stats = self.student_stats(
            favorites=[
                self.course.pk,
                self.course.pk
            ]
        )

        self.assertEqual(stats["favorites_count"], 1)

    def test_student_pending_bookings_count(self):

        self.create_booking(Booking.Status.PENDING)

        stats = self.student_stats()

        self.assertEqual(
            stats["pending_bookings_count"], 1
        )

    def test_student_confirmed_bookings_count(self):

        self.create_booking(Booking.Status.CONFIRMED)

        stats = self.student_stats()

        self.assertEqual(
            stats["confirmed_bookings_count"], 1
        )

    def test_student_cancelled_bookings_count(self):

        self.create_booking(Booking.Status.CANCELLED)

        stats = self.student_stats()

        self.assertEqual(
            stats["cancelled_bookings_count"], 1
        )

    def test_student_completed_sessions_count(self):

        self.create_booking(Booking.Status.DONE)

        stats = self.student_stats()

        self.assertEqual(
            stats["completed_sessions_count"], 1
        )

    def test_student_total_bookings_count(self):

        for hour, status in enumerate(
            Booking.Status.values,
            start=8
        ):
            self.create_booking(status, hour=hour)

        stats = self.student_stats()

        self.assertEqual(
            stats["total_bookings_count"], 4
        )

    def test_student_submitted_reviews_count(self):

        booking = self.create_booking(
            Booking.Status.DONE
        )

        Review.objects.create(
            booking=booking,
            rating=5
        )

        stats = self.student_stats()

        self.assertEqual(
            stats["submitted_reviews_count"], 1
        )

        self.assertEqual(
            stats["reviewable_bookings_count"], 0
        )

    def test_student_reviewable_bookings_count(self):

        self.create_booking(Booking.Status.DONE)

        stats = self.student_stats()

        self.assertEqual(
            stats["reviewable_bookings_count"], 1
        )

    def test_student_booking_data_isolation(self):

        self.create_booking(
            Booking.Status.PENDING,
            student=self.other_student
        )

        stats = self.student_stats()

        self.assertEqual(
            stats["total_bookings_count"], 0
        )

    def test_student_review_data_isolation(self):

        booking = self.create_booking(
            Booking.Status.DONE,
            student=self.other_student
        )

        Review.objects.create(
            booking=booking,
            rating=5
        )

        stats = self.student_stats()

        self.assertEqual(
            stats["submitted_reviews_count"], 0
        )

    # Tutor Statistics

    def test_tutor_total_courses_count(self):

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["total_courses_count"], 2
        )

    def test_tutor_published_courses_count(self):

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["published_courses_count"], 1
        )

    def test_tutor_draft_courses_count(self):

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["draft_courses_count"], 1
        )

    def test_tutor_enrollments_count(self):

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["total_enrollments_count"], 1
        )

    def test_tutor_unique_students_count(self):

        second_course = Course.objects.create(
            tutor=self.tutor,
            category=self.category,
            title="Advanced Django",
            description="Advanced content",
            price=Decimal("70.00"),
            is_published=True
        )

        Enrollment.objects.create(
            student=self.student,
            course=second_course
        )

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["total_enrollments_count"], 2
        )

        self.assertEqual(
            stats["unique_students_count"], 1
        )

    def test_tutor_available_slots_count(self):

        self.create_slot()

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 1
        )

    def test_tutor_past_slots_excluded(self):

        self.create_slot(date=self.past_date)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 0
        )

    def test_tutor_pending_slot_excluded(self):

        self.create_booking(Booking.Status.PENDING)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 0
        )

    def test_tutor_confirmed_slot_excluded(self):

        self.create_booking(Booking.Status.CONFIRMED)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 0
        )

    def test_tutor_cancelled_slot_available(self):

        self.create_booking(Booking.Status.CANCELLED)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 1
        )

    def test_tutor_booking_statistics(self):

        for hour, status in enumerate(
            Booking.Status.values,
            start=8
        ):
            self.create_booking(status, hour=hour)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["total_bookings_count"], 4
        )

        self.assertEqual(
            stats["pending_bookings_count"], 1
        )

        self.assertEqual(
            stats["confirmed_bookings_count"], 1
        )

        self.assertEqual(
            stats["cancelled_bookings_count"], 1
        )

        self.assertEqual(
            stats["completed_sessions_count"], 1
        )

    def test_tutor_average_rating(self):

        first = self.create_booking(
            Booking.Status.DONE,
            hour=10
        )

        second = self.create_booking(
            Booking.Status.DONE,
            hour=12
        )

        Review.objects.create(
            booking=first,
            rating=5
        )

        Review.objects.create(
            booking=second,
            rating=4
        )

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(stats["average_rating"], 4.5)
        self.assertEqual(stats["reviews_count"], 2)

    def test_tutor_no_reviews(self):

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertIsNone(stats["average_rating"])
        self.assertEqual(stats["reviews_count"], 0)

    def test_tutor_booking_data_isolation(self):

        self.create_booking(
            Booking.Status.PENDING,
            tutor=self.other_tutor
        )

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["total_bookings_count"], 0
        )

    def test_tutor_review_data_isolation(self):

        booking = self.create_booking(
            Booking.Status.DONE,
            tutor=self.other_tutor
        )

        Review.objects.create(
            booking=booking,
            rating=5
        )

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertIsNone(stats["average_rating"])
        self.assertEqual(stats["reviews_count"], 0)

    def test_tutor_slot_data_isolation(self):

        self.create_slot(tutor=self.other_tutor)

        stats = DashboardService.tutor_statistics(
            self.tutor
        )

        self.assertEqual(
            stats["available_slots_count"], 0
        )

    # Permissions

    def test_unapproved_tutor_denied(self):

        with self.assertRaises(PermissionDenied):

            DashboardService.tutor_statistics(
                self.unapproved_tutor
            )

    def test_student_tutor_statistics_denied(self):

        with self.assertRaises(PermissionDenied):

            DashboardService.tutor_statistics(
                self.student
            )

    def test_anonymous_tutor_statistics_denied(self):

        with self.assertRaises(PermissionDenied):

            DashboardService.tutor_statistics(
                AnonymousUser()
            )

    def test_user_without_profile_denied(self):

        user = User.objects.create_user(
            username="no_profile"
        )

        with self.assertRaises(PermissionDenied):

            DashboardService.tutor_statistics(user)


    # Additional Student Service Security Tests

    def test_student_statistics_anonymous_denied(self):

        with self.assertRaises(PermissionDenied):

            self.student_stats(
                student=AnonymousUser()
            )

    def test_student_statistics_approved_tutor_denied(self):

        with self.assertRaises(PermissionDenied):

            self.student_stats(
                student=self.tutor
            )

    def test_student_statistics_unapproved_tutor_denied(self):

        with self.assertRaises(PermissionDenied):

            self.student_stats(
                student=self.unapproved_tutor
            )

    def test_student_statistics_without_profile_denied(self):

        user = User.objects.create_user(
            username="student_stats_no_profile"
        )

        with self.assertRaises(PermissionDenied):

            self.student_stats(student=user)

    def test_student_statistics_superuser_denied(self):

        admin = User.objects.create_user(
            username="student_stats_admin",
            is_staff=True,
            is_superuser=True
        )

        with self.assertRaises(PermissionDenied):

            self.student_stats(student=admin)

    def test_student_statistics_superuser_with_profile_denied(self):

        admin = User.objects.create_user(
            username="admin_with_student_profile",
            is_staff=True,
            is_superuser=True
        )

        Profile.objects.create(
            user=admin,
            role=Profile.Role.STUDENT
        )

        with self.assertRaises(PermissionDenied):

            self.student_stats(student=admin)

    def test_student_statistics_valid_student_allowed(self):

        stats = self.student_stats(
            student=self.student
        )

        self.assertEqual(
            stats["enrolled_courses_count"],
            1
        )
