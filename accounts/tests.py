from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.utils import timezone

from .models import Profile
from .decorators import (
    student_required,
    tutor_required,
    approved_tutor_required,
)

User = get_user_model()


class AccountsTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username='test_student',
            email='student@test.com',
            password='TestPassword@2026'
        )

        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username='test_tutor',
            email='tutor@test.com',
            password='TestPassword@2026'
        )

        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

    def test_student_registration(self):

        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new_student',
                'first_name': 'Ahmed',
                'last_name': 'Ali',
                'email': 'newstudent@test.com',
                'role': 'student',
                'password1': 'SecurePass@2026',
                'password2': 'SecurePass@2026',
            }
        )

        self.assertRedirects(
            response,
            reverse('accounts:dashboard')
        )

        user = User.objects.get(
            username='new_student'
        )

        self.assertEqual(
            user.profile.role,
            Profile.Role.STUDENT
        )

    def test_tutor_registration_requires_approval(self):

        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new_tutor',
                'first_name': 'Mohammed',
                'last_name': 'Hassan',
                'email': 'newtutor@test.com',
                'role': 'tutor',
                'password1': 'SecurePass@2026',
                'password2': 'SecurePass@2026',
            }
        )

        self.assertRedirects(
            response,
            reverse('accounts:dashboard')
        )

        user = User.objects.get(
            username='new_tutor'
        )

        self.assertEqual(
            user.profile.role,
            Profile.Role.TUTOR
        )

        self.assertFalse(
            user.profile.is_approved
        )

    def test_valid_login(self):

        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'test_student',
                'password': 'TestPassword@2026',
            }
        )

        self.assertRedirects(
            response,
            reverse('accounts:dashboard')
        )

    def test_invalid_login(self):

        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'test_student',
                'password': 'wrong_password',
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )

    def test_guest_dashboard_redirect(self):

        response = self.client.get(
            reverse('accounts:dashboard')
        )

        self.assertRedirects(
            response,
            reverse('accounts:login')
            + '?next='
            + reverse('accounts:dashboard')
        )

    def test_student_dashboard(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse('accounts:dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'accounts/student_dashboard.html'
        )

    def test_tutor_dashboard(self):

        self.client.force_login(self.tutor)

        response = self.client.get(
            reverse('accounts:dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'accounts/tutor_dashboard.html'
        )

    def test_logout_requires_post(self):

        self.client.force_login(self.student)

        response = self.client.get(
            reverse('accounts:logout')
        )

        self.assertEqual(response.status_code, 405)

        response = self.client.post(
            reverse('accounts:logout')
        )

        self.assertRedirects(
            response,
            reverse('accounts:login')
        )

        self.assertNotIn(
            '_auth_user_id',
            self.client.session
        )

    def test_student_cannot_access_tutor_view(self):

        request = RequestFactory().get('/')
        request.user = self.student

        view = tutor_required(
            lambda request: HttpResponse('OK')
        )

        with self.assertRaises(PermissionDenied):
            view(request)

    def test_tutor_cannot_access_student_view(self):

        request = RequestFactory().get('/')
        request.user = self.tutor

        view = student_required(
            lambda request: HttpResponse('OK')
        )

        with self.assertRaises(PermissionDenied):
            view(request)

    def test_unapproved_tutor_denied(self):

        self.tutor.profile.is_approved = False
        self.tutor.profile.save()

        request = RequestFactory().get('/')
        request.user = self.tutor

        view = approved_tutor_required(
            lambda request: HttpResponse('OK')
        )

        with self.assertRaises(PermissionDenied):
            view(request)

    def test_approved_tutor_allowed(self):

        request = RequestFactory().get('/')
        request.user = self.tutor

        view = approved_tutor_required(
            lambda request: HttpResponse('OK')
        )

        self.assertEqual(
            view(request).status_code,
            200
        )

    def test_profile_privilege_escalation(self):

        self.client.force_login(self.student)

        response = self.client.post(
            reverse('accounts:profile_edit'),
            {
                'first_name': 'Ahmed',
                'last_name': 'Ali',
                'email': self.student.email,
                'bio': 'Updated bio',
                'phone': '0591111111',
                'role': 'tutor',
                'is_approved': 'True',
                'specialization': 'Cybersecurity',
                'hourly_rate': '100.00',
            }
        )

        self.assertRedirects(
            response,
            reverse('accounts:profile')
        )

        self.student.profile.refresh_from_db()

        self.assertEqual(
            self.student.profile.bio,
            'Updated bio'
        )

        self.assertEqual(
            self.student.profile.role,
            Profile.Role.STUDENT
        )

        self.assertFalse(
            self.student.profile.is_approved
        )

        self.assertEqual(
            self.student.profile.specialization,
            ''
        )

        self.assertEqual(
            self.student.profile.hourly_rate,
            0
        )

    def test_last_activity_updated(self):

        old_activity = (
            timezone.now() - timedelta(minutes=10)
        )

        Profile.objects.filter(
            user=self.student
        ).update(last_activity=old_activity)

        self.client.force_login(self.student)

        response = self.client.get(
            reverse('accounts:dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.student.profile.refresh_from_db()

        self.assertGreater(
            self.student.profile.last_activity,
            old_activity
        )

    def test_last_activity_throttled(self):

        recent_activity = timezone.now()

        Profile.objects.filter(
            user=self.student
        ).update(last_activity=recent_activity)

        self.student.profile.refresh_from_db()

        previous_activity = (
            self.student.profile.last_activity
        )

        self.client.force_login(self.student)

        response = self.client.get(
            reverse('accounts:dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.student.profile.refresh_from_db()

        self.assertEqual(
            self.student.profile.last_activity,
            previous_activity
        )