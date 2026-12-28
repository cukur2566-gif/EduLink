from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile

User = get_user_model()


class TutorDashboardChartTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.tutor = User.objects.create_user(
            username='chart_tutor',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
        )

        cls.unapproved_tutor = User.objects.create_user(
            username='chart_unapproved',
            password='TestPassword123!',
        )
        Profile.objects.create(
            user=cls.unapproved_tutor,
            role=Profile.Role.TUTOR,
        )

    def test_approved_tutor_dashboard_renders_chartjs(self):
        self.client.force_login(self.tutor)
        response = self.client.get(reverse('accounts:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'chart.umd.min.js')
        self.assertContains(response, 'bookingStatusChart')
        self.assertContains(response, 'coursePublishingChart')
        self.assertContains(response, 'new Chart(')

    def test_unapproved_tutor_dashboard_has_no_chart(self):
        self.client.force_login(self.unapproved_tutor)
        response = self.client.get(reverse('accounts:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'chart.umd.min.js')
