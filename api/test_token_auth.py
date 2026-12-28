from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from rest_framework.authtoken.models import Token

User = get_user_model()


class TokenAuthenticationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username='token_student',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT,
        )

        cls.tutor = User.objects.create_user(
            username='token_tutor',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
        )

    def test_obtain_token_with_valid_credentials(self):
        response = self.client.post(
            reverse('api_token_auth'),
            {
                'username': 'token_student',
                'password': 'TestPassword123!',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
        token = Token.objects.get(key=response.data['token'])
        self.assertEqual(token.user, self.student)

    def test_obtain_token_rejects_invalid_credentials(self):
        response = self.client.post(
            reverse('api_token_auth'),
            {
                'username': 'token_student',
                'password': 'WrongPassword123!',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertNotIn('token', response.data)

    def test_token_authenticates_student_booking_endpoint(self):
        token = Token.objects.create(user=self.student)

        response = self.client.get(
            reverse('api:booking_list_create'),
            HTTP_AUTHORIZATION=f'Token {token.key}',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_token_cannot_access_student_endpoint_as_tutor(self):
        token = Token.objects.create(user=self.tutor)

        response = self.client.get(
            reverse('api:booking_list_create'),
            HTTP_AUTHORIZATION=f'Token {token.key}',
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_token_rejected(self):
        response = self.client.get(
            reverse('api:booking_list_create'),
            HTTP_AUTHORIZATION='Token invalidtoken123',
        )
        self.assertEqual(response.status_code, 403)

    def test_public_course_endpoint_still_works_without_token(self):
        response = self.client.get(reverse('api:course_list'))
        self.assertEqual(response.status_code, 200)
