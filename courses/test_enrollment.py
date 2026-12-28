from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection, connections
from django.test import TransactionTestCase
from django.urls import reverse
from django.test import TestCase, Client
from django.contrib.auth.models import User, AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404

from accounts.models import Profile
from courses.models import Category, Course, Enrollment, Lesson
from courses.services import EnrollmentService


class EnrollmentServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='enrollment_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.tutor = User.objects.create_user(
            username='enrollment_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Web Development'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Development Course',
            description='Learn Django development.',
            level='beginner',
            price=50,
            is_published=True
        )

        Lesson.objects.create(
            course=cls.course,
            title='Introduction to Django',
            content='Django introduction.',
            order=1
        )

    def test_student_can_enroll(self):

        enrollment = EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        self.assertEqual(enrollment.student, self.student)
        self.assertEqual(enrollment.course, self.course)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_duplicate_enrollment_rejected(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        with self.assertRaises(ValidationError):
            EnrollmentService.enroll(
                self.student,
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 1)

    def test_guest_cannot_enroll(self):

        with self.assertRaises(PermissionDenied):
            EnrollmentService.enroll(
                AnonymousUser(),
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_tutor_cannot_enroll(self):

        with self.assertRaises(PermissionDenied):
            EnrollmentService.enroll(
                self.tutor,
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_user_without_profile_cannot_enroll(self):

        user = User.objects.create_user(
            username='no_profile_user'
        )

        with self.assertRaises(PermissionDenied):
            EnrollmentService.enroll(
                user,
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_unpublished_course_rejected(self):

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        with self.assertRaises(Http404):
            EnrollmentService.enroll(
                self.student,
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_unapproved_tutor_course_rejected(self):

        Profile.objects.filter(
            user=self.tutor
        ).update(is_approved=False)

        with self.assertRaises(Http404):
            EnrollmentService.enroll(
                self.student,
                self.course.pk
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_missing_course_rejected(self):

        missing_id = Course.objects.latest('id').pk + 1

        with self.assertRaises(Http404):
            EnrollmentService.enroll(
                self.student,
                missing_id
            )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_initial_progress_is_zero(self):

        enrollment = EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        self.assertEqual(enrollment.progress, 0)
        self.assertEqual(
            enrollment.completed_lessons.count(),
            0
        )

    def test_multiple_students_can_enroll_in_same_course(self):

        other_student = User.objects.create_user(
            username='another_enrollment_student'
        )

        Profile.objects.create(
            user=other_student,
            role='student'
        )

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        EnrollmentService.enroll(
            other_student,
            self.course.pk
        )

        self.assertEqual(
            Enrollment.objects.filter(
                course=self.course
            ).count(),
            2
        )


class EnrollmentViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='view_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.tutor = User.objects.create_user(
            username='view_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Programming'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Python Development Course',
            description='Learn Python programming.',
            level='beginner',
            price=40,
            is_published=True
        )

        cls.enroll_url = reverse(
            'courses:enroll_course',
            args=[cls.course.pk]
        )

        cls.detail_url = reverse(
            'courses:course_detail',
            args=[cls.course.pk]
        )

        cls.my_courses_url = reverse(
            'courses:student_course_list'
        )

    def setUp(self):

        self.client.force_login(self.student)

    def test_student_can_enroll_using_post(self):

        response = self.client.post(self.enroll_url)

        self.assertRedirects(response, self.detail_url)

        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )

    def test_success_message_displayed(self):

        response = self.client.post(
            self.enroll_url,
            follow=True
        )

        self.assertContains(
            response,
            'You have successfully enrolled in this course.'
        )

    def test_duplicate_enrollment_warning(self):

        self.client.post(self.enroll_url)

        response = self.client.post(
            self.enroll_url,
            follow=True
        )

        self.assertContains(
            response,
            'You are already enrolled in this course.'
        )

        self.assertEqual(
            Enrollment.objects.count(),
            1
        )

    def test_get_request_rejected(self):

        response = self.client.get(self.enroll_url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_unpublished_course_returns_404(self):

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.post(self.enroll_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_unapproved_tutor_returns_404(self):

        Profile.objects.filter(
            user=self.tutor
        ).update(is_approved=False)

        response = self.client.post(self.enroll_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_missing_course_returns_404(self):

        missing_url = reverse(
            'courses:enroll_course',
            args=[self.course.pk + 1]
        )

        response = self.client.post(missing_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enrolled_student_sees_enrollment_status(self):

        self.client.post(self.enroll_url)

        response = self.client.get(self.detail_url)

        self.assertContains(
            response,
            'You are enrolled in this course.'
        )

        self.assertNotContains(response, 'Enroll Now')

    def test_my_courses_empty_state(self):

        response = self.client.get(self.my_courses_url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            'No Enrolled Courses Yet'
        )

    def test_enrolled_course_visible_in_my_courses(self):

        self.client.post(self.enroll_url)

        response = self.client.get(self.my_courses_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.course.title)

        self.assertNotContains(
            response,
            'No Enrolled Courses Yet'
        )

        self.assertEqual(
            len(response.context['enrollments']),
            1
        )

    def test_unavailable_course_remains_in_my_courses(self):

        self.client.post(self.enroll_url)

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.get(self.my_courses_url)

        self.assertContains(response, self.course.title)

        self.assertContains(
            response,
            'Course Currently Unavailable'
        )

        self.assertNotContains(response, 'View Course')

        detail_response = self.client.get(self.detail_url)

        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_enrolled_course_cannot_be_deleted(self):

        self.client.post(self.enroll_url)

        self.client.force_login(self.tutor)

        delete_url = reverse(
            'courses:tutor_course_delete',
            args=[self.course.pk]
        )

        response = self.client.post(
            delete_url,
            follow=True
        )

        self.assertContains(
            response,
            'Cannot delete a course with enrolled students.'
        )

        self.assertTrue(
            Course.objects.filter(
                pk=self.course.pk
            ).exists()
        )

        self.assertEqual(
            Enrollment.objects.filter(
                course=self.course
            ).count(),
            1
        )


class EnrollmentSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='security_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.other_student = User.objects.create_user(
            username='other_security_student'
        )

        Profile.objects.create(
            user=cls.other_student,
            role='student'
        )

        cls.tutor = User.objects.create_user(
            username='security_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Cybersecurity'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Web Security Course',
            description='Learn web application security.',
            level='beginner',
            price=60,
            is_published=True
        )

        cls.enroll_url = reverse(
            'courses:enroll_course',
            args=[cls.course.pk]
        )

        cls.detail_url = reverse(
            'courses:course_detail',
            args=[cls.course.pk]
        )

        cls.my_courses_url = reverse(
            'courses:student_course_list'
        )

    def test_guest_cannot_enroll(self):

        response = self.client.post(self.enroll_url)

        login_url = reverse('accounts:login')

        self.assertRedirects(
            response,
            f'{login_url}?next={self.enroll_url}'
        )

        self.assertEqual(Enrollment.objects.count(), 0)

    def test_tutor_cannot_enroll(self):

        self.client.force_login(self.tutor)

        response = self.client.post(self.enroll_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_user_without_profile_cannot_enroll(self):

        user = User.objects.create_user(
            username='security_no_profile'
        )

        self.client.force_login(user)

        response = self.client.post(self.enroll_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_guest_cannot_access_my_courses(self):

        response = self.client.get(self.my_courses_url)

        login_url = reverse('accounts:login')

        self.assertRedirects(
            response,
            f'{login_url}?next={self.my_courses_url}'
        )

    def test_tutor_cannot_access_my_courses(self):

        self.client.force_login(self.tutor)

        response = self.client.get(self.my_courses_url)

        self.assertEqual(response.status_code, 403)

    def test_forged_student_identity_is_ignored(self):

        self.client.force_login(self.student)

        response = self.client.post(
            self.enroll_url,
            {
                'student': self.other_student.pk,
                'student_id': self.other_student.pk,
                'user_id': self.other_student.pk
            }
        )

        self.assertRedirects(response, self.detail_url)

        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )

        self.assertFalse(
            Enrollment.objects.filter(
                student=self.other_student,
                course=self.course
            ).exists()
        )

        self.assertEqual(Enrollment.objects.count(), 1)

    def test_student_can_only_see_own_enrollments(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        other_course = Course.objects.create(
            tutor=self.tutor,
            category=self.category,
            title='Private Enrollment Test Course',
            description='Another student course.',
            level='beginner',
            price=30,
            is_published=True
        )

        EnrollmentService.enroll(
            self.other_student,
            other_course.pk
        )

        self.client.force_login(self.student)

        response = self.client.get(self.my_courses_url)

        self.assertContains(response, self.course.title)
        self.assertNotContains(response, other_course.title)

        enrollments = response.context['enrollments']

        self.assertEqual(len(enrollments), 1)
        self.assertEqual(enrollments[0].student, self.student)

    def test_other_student_enrollment_status_is_hidden(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        self.client.force_login(self.other_student)

        response = self.client.get(self.detail_url)

        self.assertContains(response, 'Enroll Now')

        self.assertNotContains(
            response,
            'You are enrolled in this course.'
        )

    def test_enrollment_without_csrf_cookie_rejected(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.student)

        response = client.post(self.enroll_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enrollment_without_csrf_token_rejected(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.student)
        client.get(self.detail_url)

        response = client.post(self.enroll_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enrollment_with_invalid_csrf_token_rejected(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.student)
        client.get(self.detail_url)

        response = client.post(
            self.enroll_url,
            {'csrfmiddlewaretoken': 'invalid-token'}
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_enrollment_with_valid_csrf_token_accepted(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.student)
        client.get(self.detail_url)

        csrf_token = client.cookies['csrftoken'].value

        response = client.post(
            self.enroll_url,
            {'csrfmiddlewaretoken': csrf_token}
        )

        self.assertRedirects(response, self.detail_url)

        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )


class EnrollmentDashboardTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='dashboard_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.other_student = User.objects.create_user(
            username='other_dashboard_student'
        )

        Profile.objects.create(
            user=cls.other_student,
            role='student'
        )

        cls.tutor = User.objects.create_user(
            username='dashboard_tutor'
        )

        Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Web Development'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Dashboard Course',
            description='Learn Django development.',
            level='beginner',
            price=50,
            is_published=True
        )

        cls.second_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Advanced Django Course',
            description='Learn advanced Django.',
            level='advanced',
            price=80,
            is_published=True
        )

        cls.dashboard_url = reverse(
            'accounts:dashboard'
        )

    def setUp(self):

        self.client.force_login(self.student)

    def test_dashboard_initial_enrollment_count_is_zero(self):

        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['enrolled_courses_count'],
            0
        )

    def test_dashboard_count_updates_after_enrollment(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['enrolled_courses_count'],
            1
        )

    def test_dashboard_counts_multiple_enrollments(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        EnrollmentService.enroll(
            self.student,
            self.second_course.pk
        )

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['enrolled_courses_count'],
            2
        )

    def test_dashboard_excludes_other_student_enrollments(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        EnrollmentService.enroll(
            self.other_student,
            self.course.pk
        )

        EnrollmentService.enroll(
            self.other_student,
            self.second_course.pk
        )

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            Enrollment.objects.count(),
            3
        )

        self.assertEqual(
            response.context['enrolled_courses_count'],
            1
        )

    def test_dashboard_contains_my_courses_link(self):

        response = self.client.get(self.dashboard_url)

        my_courses_url = reverse(
            'courses:student_course_list'
        )

        self.assertContains(
            response,
            f'href="{my_courses_url}"'
        )

    def test_dashboard_retains_unavailable_enrollment_count(self):

        EnrollmentService.enroll(
            self.student,
            self.course.pk
        )

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['enrolled_courses_count'],
            1
        )

    def test_tutor_dashboard_remains_accessible(self):

        self.client.force_login(self.tutor)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'accounts/tutor_dashboard.html'
        )

    def test_guest_dashboard_access_rejected(self):

        self.client.logout()

        response = self.client.get(self.dashboard_url)

        login_url = reverse('accounts:login')

        self.assertRedirects(
            response,
            f'{login_url}?next={self.dashboard_url}'
        )


@skipUnless(
    connection.vendor in ('mysql', 'sqlite'),
    'Concurrency tests require MySQL or SQLite.'
)
class EnrollmentConcurrencyTests(TransactionTestCase):

    def setUp(self):

        self.student = User.objects.create_user(
            username='concurrent_student'
        )

        Profile.objects.create(
            user=self.student,
            role='student'
        )

        self.tutor = User.objects.create_user(
            username='concurrent_tutor'
        )

        Profile.objects.create(
            user=self.tutor,
            role='tutor',
            is_approved=True
        )

        self.category = Category.objects.create(
            name='Concurrency Testing'
        )

        self.course = Course.objects.create(
            tutor=self.tutor,
            category=self.category,
            title='Concurrency Test Course',
            description='Testing concurrent operations.',
            level='beginner',
            price=50,
            is_published=True
        )

    @staticmethod
    def enroll_worker(student_id, course_id, barrier):

        try:
            student = User.objects.get(pk=student_id)

            barrier.wait(timeout=10)

            EnrollmentService.enroll(
                student,
                course_id
            )

            return 'enrolled'

        except ValidationError:
            return 'duplicate'

        except Http404:
            return 'not_found'

        finally:
            connections.close_all()

    @staticmethod
    def delete_worker(tutor_id, course_id, barrier):

        try:
            tutor = User.objects.get(pk=tutor_id)

            client = Client()
            client.force_login(tutor)

            delete_url = reverse(
                'courses:tutor_course_delete',
                args=[course_id]
            )

            barrier.wait(timeout=10)

            response = client.post(delete_url)

            if response.status_code != 302:
                return f'error_{response.status_code}'

            if Course.objects.filter(pk=course_id).exists():
                return 'protected'

            return 'deleted'

        finally:
            connections.close_all()

    def test_concurrent_duplicate_enrollment(self):

        barrier = Barrier(2)

        with ThreadPoolExecutor(max_workers=2) as executor:

            first = executor.submit(
                self.enroll_worker,
                self.student.pk,
                self.course.pk,
                barrier
            )

            second = executor.submit(
                self.enroll_worker,
                self.student.pk,
                self.course.pk,
                barrier
            )

            results = [
                first.result(timeout=30),
                second.result(timeout=30)
            ]

        self.assertCountEqual(
            results,
            ['enrolled', 'duplicate']
        )

        self.assertEqual(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).count(),
            1
        )

    def test_concurrent_enrollment_and_course_deletion(self):

        barrier = Barrier(2)

        with ThreadPoolExecutor(max_workers=2) as executor:

            enrollment_future = executor.submit(
                self.enroll_worker,
                self.student.pk,
                self.course.pk,
                barrier
            )

            deletion_future = executor.submit(
                self.delete_worker,
                self.tutor.pk,
                self.course.pk,
                barrier
            )

            enrollment_result = enrollment_future.result(
                timeout=30
            )

            deletion_result = deletion_future.result(
                timeout=30
            )

        self.assertIn(
            (enrollment_result, deletion_result),
            [
                ('enrolled', 'protected'),
                ('not_found', 'deleted')
            ]
        )

        if enrollment_result == 'enrolled':

            self.assertTrue(
                Course.objects.filter(
                    pk=self.course.pk
                ).exists()
            )

            self.assertEqual(
                Enrollment.objects.filter(
                    course_id=self.course.pk
                ).count(),
                1
            )

        else:

            self.assertFalse(
                Course.objects.filter(
                    pk=self.course.pk
                ).exists()
            )

            self.assertEqual(
                Enrollment.objects.filter(
                    course_id=self.course.pk
                ).count(),
                0
            )