
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404

from accounts.models import Profile
from courses.models import Category, Course, Lesson, Enrollment
from courses.services import LessonProgressService


class LessonProgressTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='progress_student',
            password='TestPassword@2026'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.other_student = User.objects.create_user(
            username='other_progress_student',
            password='TestPassword@2026'
        )

        Profile.objects.create(
            user=cls.other_student,
            role='student'
        )

        cls.tutor = User.objects.create_user(
            username='progress_tutor',
            password='TestPassword@2026'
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
            title='Django Progress Course',
            description='Testing lesson progress',
            level='beginner',
            price=0,
            is_published=True
        )

        cls.lessons = []

        for order in range(1, 4):

            lesson = Lesson.objects.create(
                course=cls.course,
                title=f'Lesson {order}',
                content=f'Content {order}',
                order=order
            )

            cls.lessons.append(lesson)

        cls.enrollment = Enrollment.objects.create(
            student=cls.student,
            course=cls.course
        )

        cls.other_course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Another Course',
            description='Cross-course testing',
            price=0,
            is_published=True
        )

        cls.other_lesson = Lesson.objects.create(
            course=cls.other_course,
            title='Another Lesson',
            content='Protected content',
            order=1
        )

    def setUp(self):

        self.client.force_login(self.student)

        self.lesson = self.lessons[0]

        self.detail_url = reverse(
            'courses:student_lesson_detail',
            args=[self.course.pk, self.lesson.pk]
        )

        self.completion_url = reverse(
            'courses:student_lesson_completion',
            args=[self.course.pk, self.lesson.pk]
        )

    def complete(self, lesson, completed=True):

        return LessonProgressService.set_completion(
            student=self.student,
            course_id=self.course.pk,
            lesson_id=lesson.pk,
            completed=completed
        )

    # Progress calculation tests

    def test_initial_progress_is_zero(self):
        self.assertEqual(self.enrollment.progress, 0.0)

    def test_one_completed_lesson(self):
        self.complete(self.lessons[0])
        self.assertEqual(self.enrollment.progress, 33.33)

    def test_two_completed_lessons(self):
        self.complete(self.lessons[0])
        self.complete(self.lessons[1])
        self.assertEqual(self.enrollment.progress, 66.67)

    def test_all_lessons_completed(self):
        for lesson in self.lessons:
            self.complete(lesson)

        self.assertEqual(self.enrollment.progress, 100.0)

    def test_undo_completion(self):
        self.complete(self.lesson)
        self.complete(self.lesson, completed=False)

        self.assertEqual(self.enrollment.progress, 0.0)

    def test_duplicate_completion(self):
        self.complete(self.lesson)
        self.complete(self.lesson)

        self.assertEqual(
            self.enrollment.completed_lessons.count(),
            1
        )

    def test_duplicate_undo(self):
        self.complete(self.lesson, completed=False)
        self.complete(self.lesson, completed=False)

        self.assertEqual(self.enrollment.progress, 0.0)

    def test_empty_course_progress(self):

        course = Course.objects.create(
            tutor=self.tutor,
            category=self.category,
            title='Empty Course',
            description='No lessons',
            price=0
        )

        enrollment = Enrollment.objects.create(
            student=self.student,
            course=course
        )

        self.assertEqual(enrollment.progress, 0.0)

    # Service security tests

    def test_tutor_cannot_complete_lesson(self):

        with self.assertRaises(PermissionDenied):

            LessonProgressService.set_completion(
                student=self.tutor,
                course_id=self.course.pk,
                lesson_id=self.lesson.pk,
                completed=True
            )

    def test_non_enrolled_student_cannot_complete(self):

        with self.assertRaises(PermissionDenied):

            LessonProgressService.set_completion(
                student=self.other_student,
                course_id=self.course.pk,
                lesson_id=self.lesson.pk,
                completed=True
            )

    def test_cross_course_completion_rejected(self):

        with self.assertRaises(Http404):
            self.complete(self.other_lesson)

    def test_invalid_completion_value(self):

        with self.assertRaises(ValidationError):
            self.complete(self.lesson, completed='invalid')

    def test_unpublished_course_rejected(self):

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        with self.assertRaises(Http404):
            self.complete(self.lesson)

    def test_unapproved_tutor_course_rejected(self):

        profile = self.tutor.profile
        profile.is_approved = False
        profile.save(update_fields=['is_approved'])

        with self.assertRaises(Http404):
            self.complete(self.lesson)

    def test_student_progress_isolation(self):

        other_enrollment = Enrollment.objects.create(
            student=self.other_student,
            course=self.course
        )

        self.complete(self.lesson)

        self.assertEqual(other_enrollment.progress, 0.0)
        self.assertEqual(self.enrollment.progress, 33.33)

    # HTTP and access control tests

    def test_enrolled_student_access(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

    def test_guest_access_rejected(self):

        self.client.logout()

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 302)

    def test_guest_completion_rejected(self):

        self.client.logout()

        response = self.client.post(
            self.completion_url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 302)

    def test_tutor_access_rejected(self):

        self.client.force_login(self.tutor)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 403)

    def test_tutor_completion_rejected(self):

        self.client.force_login(self.tutor)

        response = self.client.post(
            self.completion_url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 403)

    def test_non_enrolled_student_access_rejected(self):

        self.client.force_login(self.other_student)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 403)

    def test_non_enrolled_completion_rejected(self):

        self.client.force_login(self.other_student)

        response = self.client.post(
            self.completion_url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 403)

    def test_completion_requires_post(self):

        response = self.client.get(self.completion_url)

        self.assertEqual(response.status_code, 405)

    def test_detail_requires_get(self):

        response = self.client.post(self.detail_url)

        self.assertEqual(response.status_code, 405)

    def test_invalid_action(self):

        response = self.client.post(
            self.completion_url,
            {'action': 'invalid'}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.enrollment.progress, 0.0)

    def test_valid_completion_request(self):

        response = self.client.post(
            self.completion_url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.enrollment.progress, 33.33)

    def test_valid_undo_request(self):

        self.complete(self.lesson)

        response = self.client.post(
            self.completion_url,
            {'action': 'incomplete'}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.enrollment.progress, 0.0)

    def test_missing_lesson(self):

        url = reverse(
            'courses:student_lesson_detail',
            args=[self.course.pk, 999999]
        )

        self.assertEqual(
            self.client.get(url).status_code,
            404
        )

    def test_cross_course_lesson_access(self):

        url = reverse(
            'courses:student_lesson_detail',
            args=[self.course.pk, self.other_lesson.pk]
        )

        self.assertEqual(
            self.client.get(url).status_code,
            404
        )

    def test_cross_course_completion_request(self):

        url = reverse(
            'courses:student_lesson_completion',
            args=[self.course.pk, self.other_lesson.pk]
        )

        response = self.client.post(
            url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.enrollment.progress, 0.0)

    def test_forged_student_identity_ignored(self):

        other_enrollment = Enrollment.objects.create(
            student=self.other_student,
            course=self.course
        )

        response = self.client.post(
            self.completion_url,
            {
                'action': 'complete',
                'student_id': self.other_student.pk,
                'enrollment_id': other_enrollment.pk
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(other_enrollment.progress, 0.0)
        self.assertEqual(self.enrollment.progress, 33.33)

    # CSRF tests

    def test_csrf_missing_token(self):

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(
            self.completion_url,
            {'action': 'complete'}
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.enrollment.progress, 0.0)

    def test_csrf_valid_token(self):

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        client.get(self.detail_url)

        token = client.cookies['csrftoken'].value

        response = client.post(
            self.completion_url,
            {
                'action': 'complete',
                'csrfmiddlewaretoken': token
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.enrollment.progress, 33.33)

    # Optimization tests

    def test_optimized_progress_matches_original(self):

        self.complete(self.lessons[0])
        self.complete(self.lessons[1])

        enrollment = (
            Enrollment.objects
            .with_progress()
            .get(pk=self.enrollment.pk)
        )

        self.assertEqual(enrollment.progress, 66.67)
        self.assertEqual(
            enrollment.progress,
            self.enrollment.progress
        )

    def test_optimized_progress_one_query(self):

        self.complete(self.lesson)

        with self.assertNumQueries(1):

            enrollment = (
                Enrollment.objects
                .select_related('course')
                .with_progress()
                .get(pk=self.enrollment.pk)
            )

            self.assertEqual(enrollment.progress, 33.33)

    def test_optimized_progress_no_extra_queries(self):

        enrollment = (
            Enrollment.objects
            .with_progress()
            .get(pk=self.enrollment.pk)
        )

        with self.assertNumQueries(0):
            self.assertEqual(enrollment.progress, 0.0)

    def test_cross_course_completed_data_ignored(self):

        self.enrollment.completed_lessons.add(
            self.other_lesson
        )

        optimized = (
            Enrollment.objects
            .with_progress()
            .get(pk=self.enrollment.pk)
        )

        self.assertEqual(self.enrollment.progress, 0.0)
        self.assertEqual(optimized.progress, 0.0)

    # Learning interface tests

    def test_resume_first_incomplete_lesson(self):

        self.complete(self.lessons[0])

        response = self.client.get(
            reverse(
                'courses:course_detail',
                args=[self.course.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context['resume_lesson']['id'],
            self.lessons[1].pk
        )

        self.assertContains(response, 'Continue Learning')

    def test_completed_course_review_button(self):

        for lesson in self.lessons:
            self.complete(lesson)

        response = self.client.get(
            reverse(
                'courses:course_detail',
                args=[self.course.pk]
            )
        )

        self.assertContains(response, 'Review Course')

    def test_student_course_list_progress(self):

        self.complete(self.lesson)

        response = self.client.get(
            reverse('courses:student_course_list')
        )

        self.assertEqual(response.status_code, 200)

        enrollment = list(
            response.context['enrollments']
        )[0]

        self.assertEqual(enrollment.progress, 33.33)
