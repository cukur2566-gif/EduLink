
from datetime import timedelta, time

from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase

from accounts.models import Profile
from courses.models import Category, Course, Lesson
from tutoring.models import AvailabilitySlot, Booking


class APIPerformanceTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='performance_student'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username='performance_tutor',
            first_name='Performance',
            last_name='Tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Performance Category'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Performance Course',
            description='API performance testing.',
            price=50,
            is_published=True
        )

        Lesson.objects.create(
            course=cls.course,
            title='First Lesson',
            content='Private content.',
            order=1
        )

        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=timezone.localdate() + timedelta(days=7),
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        cls.booking = Booking.objects.create(
            student=cls.student,
            slot=cls.slot,
            status=Booking.Status.PENDING
        )

        cls.course_list_url = reverse(
            'api:course_list'
        )

        cls.course_detail_url = reverse(
            'api:course_detail',
            kwargs={'pk': cls.course.pk}
        )

        cls.booking_url = reverse(
            'api:booking_list_create'
        )

    # ======================================
    # Helper Methods
    # ======================================

    def measure_get(self, url):

        with CaptureQueriesContext(connection) as queries:

            response = self.client.get(
                url,
                HTTP_ACCEPT='application/json'
            )

        self.assertEqual(response.status_code, 200)

        return response, len(queries)

    def add_courses(self, count=20):

        for index in range(count):

            course = Course.objects.create(
                tutor=self.tutor,
                category=self.category,
                title=f'Extra Course {index}',
                description='Performance test course.',
                price=25,
                is_published=True
            )

            Lesson.objects.bulk_create([
                Lesson(
                    course=course,
                    title=f'Lesson {number}',
                    content='Private content.',
                    order=number
                )
                for number in range(1, 6)
            ])

    def add_lessons(self, count=50):

        Lesson.objects.bulk_create([
            Lesson(
                course=self.course,
                title=f'Extra Lesson {index}',
                content='Private content.',
                order=index + 2
            )
            for index in range(count)
        ])

    def add_bookings(self, count=30):

        for index in range(count):

            slot = AvailabilitySlot.objects.create(
                tutor=self.tutor,
                date=timezone.localdate() + timedelta(
                    days=index + 10
                ),
                start_time=time(10, 0),
                end_time=time(11, 0)
            )

            Booking.objects.create(
                student=self.student,
                slot=slot,
                status=Booking.Status.PENDING
            )

    # ======================================
    # Public Course List Performance
    # ======================================

    def test_course_list_query_budget(self):

        response, queries = self.measure_get(
            self.course_list_url
        )

        print('Course list queries:', queries)

        self.assertEqual(len(response.data), 1)

        self.assertLessEqual(queries, 2)

    def test_course_list_no_n_plus_one(self):

        _, before = self.measure_get(
            self.course_list_url
        )

        self.add_courses(20)

        response, after = self.measure_get(
            self.course_list_url
        )

        print(
            'Course list scaling:',
            before,
            '->',
            after
        )

        self.assertEqual(len(response.data), 21)

        self.assertEqual(before, after)

    def test_course_list_with_many_lessons(self):

        self.add_courses(20)

        response, queries = self.measure_get(
            self.course_list_url
        )

        self.assertEqual(len(response.data), 21)

        self.assertLessEqual(queries, 2)

        extra_courses = [
            item for item in response.data
            if item['id'] != self.course.pk
        ]

        for item in extra_courses:

            self.assertEqual(
                item['lesson_count'],
                5
            )

    # ======================================
    # Course Detail Performance
    # ======================================

    def test_course_detail_query_budget(self):

        response, queries = self.measure_get(
            self.course_detail_url
        )

        print('Course detail queries:', queries)

        self.assertEqual(
            response.data['lesson_count'],
            1
        )

        self.assertLessEqual(queries, 3)

    def test_course_detail_no_n_plus_one(self):

        _, before = self.measure_get(
            self.course_detail_url
        )

        self.add_lessons(50)

        response, after = self.measure_get(
            self.course_detail_url
        )

        print(
            'Course detail scaling:',
            before,
            '->',
            after
        )

        self.assertEqual(
            response.data['lesson_count'],
            51
        )

        self.assertEqual(
            len(response.data['lessons']),
            51
        )

        self.assertEqual(before, after)

    def test_course_detail_without_lessons(self):

        self.course.lessons.all().delete()

        response, queries = self.measure_get(
            self.course_detail_url
        )

        self.assertEqual(
            response.data['lesson_count'],
            0
        )

        self.assertEqual(
            response.data['lessons'],
            []
        )

        self.assertLessEqual(queries, 3)

    # ======================================
    # Booking List Performance
    # ======================================

    def test_booking_list_query_budget(self):

        self.client.force_authenticate(
            user=self.student
        )

        response, queries = self.measure_get(
            self.booking_url
        )

        print('Booking list queries:', queries)

        self.assertEqual(len(response.data), 1)

        self.assertLessEqual(queries, 3)

    def test_booking_list_no_n_plus_one(self):

        self.client.force_authenticate(
            user=self.student
        )

        _, before = self.measure_get(
            self.booking_url
        )

        self.add_bookings(30)

        response, after = self.measure_get(
            self.booking_url
        )

        print(
            'Booking list scaling:',
            before,
            '->',
            after
        )

        self.assertEqual(len(response.data), 31)

        self.assertEqual(before, after)

    def test_booking_list_with_many_bookings(self):

        self.client.force_authenticate(
            user=self.student
        )

        self.add_bookings(50)

        response, queries = self.measure_get(
            self.booking_url
        )

        self.assertEqual(len(response.data), 51)

        self.assertLessEqual(queries, 3)

    def test_empty_booking_list_query_budget(self):

        Booking.objects.filter(
            student=self.student
        ).delete()

        self.client.force_authenticate(
            user=self.student
        )

        response, queries = self.measure_get(
            self.booking_url
        )

        self.assertEqual(response.data, [])

        self.assertLessEqual(queries, 3)
