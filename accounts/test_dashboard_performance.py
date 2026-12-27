
from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase, RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from accounts.services import DashboardService
from courses.models import Category, Course, Enrollment
from tutoring.models import AvailabilitySlot, Booking, Review


class DashboardPerformanceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username="performance_student"
        )

        Profile.objects.create(
            user=cls.student,
            role="student"
        )

        cls.tutor = User.objects.create_user(
            username="performance_tutor"
        )

        Profile.objects.create(
            user=cls.tutor,
            role="tutor",
            is_approved=True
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

        Enrollment.objects.create(
            student=cls.student,
            course=cls.course
        )

    def student_request(self, favorites=None):

        request = RequestFactory().get(
            "/accounts/dashboard/"
        )

        request.user = (
            User.objects.select_related("profile")
            .get(pk=self.student.pk)
        )

        request.session = {
            "favorite_courses": favorites or []
        }

        return request

    def get_tutor(self):

        return (
            User.objects.select_related("profile")
            .get(pk=self.tutor.pk)
        )

    def create_bulk_data(self, count=20):

        for index in range(count):

            course = Course.objects.create(
                tutor=self.tutor,
                category=self.category,
                title=f"Performance Course {index}",
                description="Performance testing",
                price=Decimal("25.00"),
                is_published=True
            )

            Enrollment.objects.create(
                student=self.student,
                course=course
            )

            future_slot = AvailabilitySlot.objects.create(
                tutor=self.tutor,
                date=timezone.localdate() + timedelta(
                    days=index + 1
                ),
                start_time=time(10, 0),
                end_time=time(11, 0)
            )

            Booking.objects.create(
                student=self.student,
                slot=future_slot,
                status=Booking.Status.PENDING
            )

            past_slot = AvailabilitySlot.objects.create(
                tutor=self.tutor,
                date=timezone.localdate() - timedelta(
                    days=index + 1
                ),
                start_time=time(10, 0),
                end_time=time(11, 0)
            )

            booking = Booking.objects.create(
                student=self.student,
                slot=past_slot,
                status=Booking.Status.DONE
            )

            Review.objects.create(
                booking=booking,
                rating=5
            )

    # Student Service Performance

    def test_student_empty_favorites_query_count(self):

        request = self.student_request()

        with self.assertNumQueries(2):

            stats = DashboardService.student_statistics(
                request
            )

        self.assertEqual(stats["favorites_count"], 0)

    def test_student_with_favorites_query_count(self):

        request = self.student_request(
            favorites=[self.course.pk]
        )

        with self.assertNumQueries(3):

            stats = DashboardService.student_statistics(
                request
            )

        self.assertEqual(stats["favorites_count"], 1)

    def test_student_queries_constant_with_large_dataset(self):

        self.create_bulk_data()

        request = self.student_request()

        with self.assertNumQueries(2):

            stats = DashboardService.student_statistics(
                request
            )

        self.assertEqual(
            stats["enrolled_courses_count"], 21
        )

        self.assertEqual(
            stats["total_bookings_count"], 40
        )

        self.assertEqual(
            stats["submitted_reviews_count"], 20
        )

    def test_student_multiple_favorites_query_count(self):

        self.create_bulk_data()

        favorite_ids = list(
            Course.objects.filter(tutor=self.tutor)
            .values_list("pk", flat=True)
        )

        request = self.student_request(
            favorites=favorite_ids
        )

        with self.assertNumQueries(3):

            stats = DashboardService.student_statistics(
                request
            )

        self.assertEqual(stats["favorites_count"], 21)

    # Tutor Service Performance

    def test_tutor_statistics_query_count(self):

        tutor = self.get_tutor()

        with self.assertNumQueries(5):

            stats = DashboardService.tutor_statistics(
                tutor
            )

        self.assertEqual(
            stats["total_courses_count"], 1
        )

    def test_tutor_queries_constant_with_large_dataset(self):

        self.create_bulk_data()

        tutor = self.get_tutor()

        with self.assertNumQueries(5):

            stats = DashboardService.tutor_statistics(
                tutor
            )

        self.assertEqual(
            stats["total_courses_count"], 21
        )

        self.assertEqual(
            stats["total_enrollments_count"], 21
        )

        self.assertEqual(
            stats["unique_students_count"], 1
        )

        self.assertEqual(
            stats["total_bookings_count"], 40
        )

        self.assertEqual(
            stats["reviews_count"], 20
        )

        self.assertEqual(
            stats["average_rating"], 5.0
        )

    # Full Dashboard Performance

    def test_student_dashboard_query_budget(self):

        self.client.force_login(self.student)

        Profile.objects.filter(
            user=self.student
        ).update(last_activity=timezone.now())

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(
                reverse("accounts:dashboard")
            )

        self.assertEqual(response.status_code, 200)

        self.assertLessEqual(len(queries), 6)

    def test_tutor_dashboard_query_budget(self):

        self.client.force_login(self.tutor)

        Profile.objects.filter(
            user=self.tutor
        ).update(last_activity=timezone.now())

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(
                reverse("accounts:dashboard")
            )

        self.assertEqual(response.status_code, 200)

        self.assertLessEqual(len(queries), 9)

    def test_student_dashboard_large_dataset_query_budget(self):

        self.create_bulk_data()

        self.client.force_login(self.student)

        Profile.objects.filter(
            user=self.student
        ).update(last_activity=timezone.now())

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(
                reverse("accounts:dashboard")
            )

        self.assertEqual(response.status_code, 200)

        self.assertLessEqual(len(queries), 6)

    def test_tutor_dashboard_large_dataset_query_budget(self):

        self.create_bulk_data()

        self.client.force_login(self.tutor)

        Profile.objects.filter(
            user=self.tutor
        ).update(last_activity=timezone.now())

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(
                reverse("accounts:dashboard")
            )

        self.assertEqual(response.status_code, 200)

        self.assertLessEqual(len(queries), 9)
