
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import Profile
from courses.models import Category, Course, Lesson, Enrollment
from courses.favorites import FavoritesService

class FavoritesTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='favorite_student',
            password='TestPass123!'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_student = User.objects.create_user(
            username='other_student',
            password='TestPass123!'
        )

        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username='favorite_tutor',
            password='TestPass123!'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.category = Category.objects.create(
            name='Programming'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Django Favorites Course',
            description='Learn Django development.',
            level=Course.Level.BEGINNER,
            price=50,
            is_published=True
        )

        cls.lesson = Lesson.objects.create(
            course=cls.course,
            title='Introduction to Django',
            content='Django introduction.',
            order=1
        )

    def setUp(self):

        self.client.force_login(self.student)

        self.key = FavoritesService.SESSION_KEY

        self.add_url = reverse(
            'courses:add_favorite',
            args=[self.course.pk]
        )

        self.remove_url = reverse(
            'courses:remove_favorite',
            args=[self.course.pk]
        )

        self.list_url = reverse(
            'courses:favorite_list'
        )

        self.detail_url = reverse(
            'courses:course_detail',
            args=[self.course.pk]
        )

        self.catalog_url = reverse(
            'courses:course_list'
        )

        self.dashboard_url = reverse(
            'accounts:dashboard'
        )

    # Functional Tests

    def test_empty_favorites(self):

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_favorites'], 0)
        self.assertContains(response, 'No Favorites Yet')

    def test_add_favorite(self):

        response = self.client.post(self.add_url)

        self.assertRedirects(response, self.detail_url)

        self.assertIn(
            self.course.pk,
            self.client.session[self.key]
        )

    def test_duplicate_favorite_prevented(self):

        self.client.post(self.add_url)
        self.client.post(self.add_url)

        self.assertEqual(
            self.client.session[self.key].count(self.course.pk),
            1
        )

    def test_remove_favorite(self):

        self.client.post(self.add_url)

        response = self.client.post(self.remove_url)

        self.assertRedirects(response, self.list_url)

        self.assertNotIn(
            self.course.pk,
            self.client.session.get(self.key, [])
        )

    def test_remove_nonexistent_favorite(self):

        response = self.client.post(self.remove_url)

        self.assertRedirects(response, self.list_url)

        self.assertEqual(
            self.client.session.get(self.key, []),
            []
        )

    def test_favorite_list_contains_course(self):

        self.client.post(self.add_url)

        response = self.client.get(self.list_url)

        self.assertContains(response, self.course.title)

        self.assertEqual(
            response.context['total_favorites'],
            1
        )

    def test_favorites_do_not_create_enrollment(self):

        self.client.post(self.add_url)

        self.assertFalse(
            Enrollment.objects.filter(
                student=self.student,
                course=self.course
            ).exists()
        )

    def test_enrollment_progress_preserved(self):

        enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course
        )

        enrollment.completed_lessons.add(self.lesson)

        self.client.post(self.add_url)
        self.client.post(self.remove_url)

        enrollment.refresh_from_db()

        self.assertEqual(enrollment.progress, 100)

    # Permissions and HTTP Methods

    def test_guest_add_denied(self):

        self.client.logout()

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 302)

    def test_guest_remove_denied(self):

        self.client.logout()

        response = self.client.post(self.remove_url)

        self.assertEqual(response.status_code, 302)

    def test_guest_list_denied(self):

        self.client.logout()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 302)

    def test_tutor_add_denied(self):

        self.client.force_login(self.tutor)

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 403)

    def test_tutor_remove_denied(self):

        self.client.force_login(self.tutor)

        response = self.client.post(self.remove_url)

        self.assertEqual(response.status_code, 403)

    def test_tutor_list_denied(self):

        self.client.force_login(self.tutor)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_get_add_rejected(self):

        response = self.client.get(self.add_url)

        self.assertEqual(response.status_code, 405)

        self.assertNotIn(
            self.course.pk,
            self.client.session.get(self.key, [])
        )

    def test_get_remove_rejected(self):

        self.client.post(self.add_url)

        response = self.client.get(self.remove_url)

        self.assertEqual(response.status_code, 405)

        self.assertIn(
            self.course.pk,
            self.client.session[self.key]
        )

    def test_post_list_rejected(self):

        response = self.client.post(self.list_url)

        self.assertEqual(response.status_code, 405)

    # Course Visibility Tests

    def test_missing_course_rejected(self):

        url = reverse(
            'courses:add_favorite',
            args=[999999]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

    def test_draft_course_rejected(self):

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 404)

    def test_unapproved_tutor_course_rejected(self):

        profile = self.tutor.profile
        profile.is_approved = False
        profile.save(update_fields=['is_approved'])

        response = self.client.post(self.add_url)

        self.assertEqual(response.status_code, 404)

    def test_unpublished_favorite_hidden(self):

        self.client.post(self.add_url)

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.get(self.list_url)

        self.assertNotContains(response, self.course.title)

        self.assertEqual(
            response.context['total_favorites'],
            0
        )

    def test_unapproved_tutor_favorite_hidden(self):

        self.client.post(self.add_url)

        profile = self.tutor.profile
        profile.is_approved = False
        profile.save(update_fields=['is_approved'])

        response = self.client.get(self.list_url)

        self.assertNotContains(response, self.course.title)

    def test_unavailable_favorite_can_be_removed(self):

        self.client.post(self.add_url)

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        self.client.post(self.remove_url)

        self.assertNotIn(
            self.course.pk,
            self.client.session.get(self.key, [])
        )

    def test_deleted_course_hidden(self):

        self.client.post(self.add_url)

        self.course.delete()

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.context['total_favorites'],
            0
        )

    # Session Security Tests

    def test_session_isolation(self):

        self.client.post(self.add_url)

        other_client = Client()
        other_client.force_login(self.student)

        self.assertNotIn(
            self.course.pk,
            other_client.session.get(self.key, [])
        )

    def test_other_student_isolation(self):

        self.client.post(self.add_url)

        other_client = Client()
        other_client.force_login(self.other_student)

        response = other_client.get(self.list_url)

        self.assertEqual(
            response.context['total_favorites'],
            0
        )

    def test_logout_clears_favorites(self):

        self.client.post(self.add_url)

        self.client.logout()

        self.assertEqual(
            self.client.session.get(self.key, []),
            []
        )

    def test_forged_user_identity_ignored(self):

        self.client.post(
            self.add_url,
            {'user_id': self.other_student.pk}
        )

        self.assertEqual(
            int(self.client.session['_auth_user_id']),
            self.student.pk
        )

        self.assertIn(
            self.course.pk,
            self.client.session[self.key]
        )

    # CSRF Protection Tests

    def test_add_without_csrf_rejected(self):

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(self.add_url)

        self.assertEqual(response.status_code, 403)

    def test_remove_without_csrf_rejected(self):

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        response = client.post(self.remove_url)

        self.assertEqual(response.status_code, 403)

    def test_valid_csrf_add_and_remove(self):

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)

        client.get(self.detail_url)

        token = client.cookies['csrftoken'].value

        response = client.post(
            self.add_url,
            {'csrfmiddlewaretoken': token}
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            self.course.pk,
            client.session[self.key]
        )

        response = client.post(
            self.remove_url,
            {'csrfmiddlewaretoken': token}
        )

        self.assertEqual(response.status_code, 302)

        self.assertNotIn(
            self.course.pk,
            client.session.get(self.key, [])
        )

    # UI and Dashboard Integration

    def test_course_detail_add_button(self):

        response = self.client.get(self.detail_url)

        self.assertContains(response, 'Add to Favorites')

        self.assertFalse(response.context['is_favorite'])

    def test_course_detail_remove_button(self):

        self.client.post(self.add_url)

        response = self.client.get(self.detail_url)

        self.assertContains(response, 'Remove from Favorites')

        self.assertTrue(response.context['is_favorite'])

    def test_catalog_favorite_state(self):

        self.client.post(self.add_url)

        response = self.client.get(self.catalog_url)

        self.assertIn(
            self.course.pk,
            response.context['favorite_ids']
        )

        self.assertContains(response, 'Remove from Favorites')

    def test_guest_favorite_buttons_hidden(self):

        self.client.logout()

        response = self.client.get(self.detail_url)

        self.assertNotContains(response, 'Add to Favorites')
        self.assertNotContains(response, 'Remove from Favorites')

    def test_tutor_favorite_buttons_hidden(self):

        self.client.force_login(self.tutor)

        response = self.client.get(self.catalog_url)

        self.assertNotContains(response, 'Add to Favorites')
        self.assertNotContains(response, 'Remove from Favorites')

    def test_dashboard_empty_favorites_count(self):

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['favorites_count'],
            0
        )

    def test_dashboard_favorites_count(self):

        self.client.post(self.add_url)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['favorites_count'],
            1
        )

    def test_dashboard_count_after_removal(self):

        self.client.post(self.add_url)
        self.client.post(self.remove_url)

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['favorites_count'],
            0
        )

    def test_dashboard_unavailable_favorite_excluded(self):

        self.client.post(self.add_url)

        self.course.is_published = False
        self.course.save(update_fields=['is_published'])

        response = self.client.get(self.dashboard_url)

        self.assertEqual(
            response.context['favorites_count'],
            0
        )