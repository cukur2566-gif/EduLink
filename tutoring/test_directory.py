
from datetime import timedelta, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from courses.models import Category, Course
from tutoring.models import AvailabilitySlot, Booking, Review


User = get_user_model()


class TutorDirectoryTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.tutor = User.objects.create_user(
            username='approved_tutor',
            first_name='Approved',
            last_name='Tutor',
            email='private@example.com',
            password='TestPassword123!'
        )

        cls.profile = Profile.objects.create(
            user=cls.tutor,
            role='tutor',
            is_approved=True,
            specialization='Web Development',
            hourly_rate=25,
            phone='0591234567',
            bio='Experienced Django tutor.'
        )

        cls.unapproved = User.objects.create_user(
            username='hidden_tutor'
        )

        Profile.objects.create(
            user=cls.unapproved,
            role='tutor',
            is_approved=False
        )

        cls.student = User.objects.create_user(
            username='test_student'
        )

        Profile.objects.create(
            user=cls.student,
            role='student'
        )

        cls.category = Category.objects.create(
            name='Programming'
        )

        cls.course = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Published Django Course',
            description='Learn Django.',
            price=50,
            is_published=True
        )

        cls.draft = Course.objects.create(
            tutor=cls.tutor,
            category=cls.category,
            title='Hidden Draft Course',
            description='Draft content.',
            price=30,
            is_published=False
        )

        tomorrow = timezone.localdate() + timedelta(days=1)
        yesterday = timezone.localdate() - timedelta(days=1)

        cls.available_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=tomorrow,
            start_time=time(9, 0),
            end_time=time(10, 0)
        )

        cls.booked_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=tomorrow,
            start_time=time(11, 0),
            end_time=time(12, 0)
        )

        Booking.objects.create(
            student=cls.student,
            slot=cls.booked_slot,
            status=Booking.Status.CONFIRMED
        )

        cls.cancelled_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=tomorrow,
            start_time=time(13, 0),
            end_time=time(14, 0)
        )

        Booking.objects.create(
            student=cls.student,
            slot=cls.cancelled_slot,
            status=Booking.Status.CANCELLED
        )

        cls.past_slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=yesterday,
            start_time=time(9, 0),
            end_time=time(10, 0)
        )

        cls.list_url = reverse('tutoring:tutor_list')

        cls.detail_url = reverse(
            'tutoring:tutor_detail',
            args=[cls.tutor.pk]
        )

    def test_guest_can_view_tutor_list(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)

    def test_approved_tutor_is_visible(self):
        response = self.client.get(self.list_url)
        self.assertIn(
            self.tutor,
            response.context['tutors']
        )

    def test_unapproved_tutor_is_hidden(self):
        response = self.client.get(self.list_url)
        self.assertNotIn(
            self.unapproved,
            response.context['tutors']
        )

    def test_student_not_listed_as_tutor(self):
        response = self.client.get(self.list_url)
        self.assertNotIn(
            self.student,
            response.context['tutors']
        )

    def test_guest_can_view_tutor_detail(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)

    def test_unapproved_tutor_detail_returns_404(self):
        url = reverse(
            'tutoring:tutor_detail',
            args=[self.unapproved.pk]
        )
        self.assertEqual(
            self.client.get(url).status_code,
            404
        )

    def test_student_detail_returns_404(self):
        url = reverse(
            'tutoring:tutor_detail',
            args=[self.student.pk]
        )
        self.assertEqual(
            self.client.get(url).status_code,
            404
        )

    def test_missing_tutor_returns_404(self):
        url = reverse(
            'tutoring:tutor_detail',
            args=[999999]
        )
        self.assertEqual(
            self.client.get(url).status_code,
            404
        )

    def test_student_can_browse_tutors(self):
        self.client.force_login(self.student)

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            200
        )

        self.assertEqual(
            self.client.get(self.detail_url).status_code,
            200
        )

    def test_tutor_private_information_hidden(self):
        response = self.client.get(self.detail_url)

        self.assertNotContains(
            response,
            self.tutor.email
        )

        self.assertNotContains(
            response,
            self.profile.phone
        )

    def test_published_course_visible(self):
        response = self.client.get(self.detail_url)
        self.assertContains(
            response,
            self.course.title
        )

    def test_draft_course_hidden(self):
        response = self.client.get(self.detail_url)
        self.assertNotContains(
            response,
            self.draft.title
        )

    def test_future_available_slot_visible(self):
        response = self.client.get(self.detail_url)
        self.assertIn(
            self.available_slot,
            response.context['slots']
        )

    def test_booked_slot_hidden(self):
        response = self.client.get(self.detail_url)
        self.assertNotIn(
            self.booked_slot,
            response.context['slots']
        )

    def test_cancelled_slot_available_again(self):
        response = self.client.get(self.detail_url)
        self.assertIn(
            self.cancelled_slot,
            response.context['slots']
        )

    def test_past_slot_hidden(self):
        response = self.client.get(self.detail_url)
        self.assertNotIn(
            self.past_slot,
            response.context['slots']
        )

    def test_no_reviews_initially(self):
        response = self.client.get(self.detail_url)

        self.assertIsNone(
            response.context['tutor'].average_rating
        )

        self.assertEqual(
            response.context['tutor'].review_count,
            0
        )

    def test_average_rating_calculation(self):

        booking1 = Booking.objects.create(
            student=self.student,
            slot=self.past_slot,
            status=Booking.Status.DONE
        )

        Review.objects.create(
            booking=booking1,
            rating=5,
            comment='Excellent tutor.'
        )

        second_slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=2),
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        booking2 = Booking.objects.create(
            student=self.student,
            slot=second_slot,
            status=Booking.Status.DONE
        )

        Review.objects.create(
            booking=booking2,
            rating=4,
            comment='Very helpful.'
        )

        response = self.client.get(self.detail_url)

        tutor = response.context['tutor']

        self.assertEqual(tutor.average_rating, 4.5)
        self.assertEqual(tutor.review_count, 2)
        self.assertEqual(
            response.context['reviews'].count(),
            2
        )

    def test_unapproval_removes_tutor(self):

        self.profile.is_approved = False
        self.profile.save(update_fields=['is_approved'])

        response = self.client.get(self.list_url)

        self.assertNotIn(
            self.tutor,
            response.context['tutors']
        )

        self.assertEqual(
            self.client.get(self.detail_url).status_code,
            404
        )

    def test_list_rejects_post(self):
        self.assertEqual(
            self.client.post(self.list_url).status_code,
            405
        )

    def test_detail_rejects_post(self):
        self.assertEqual(
            self.client.post(self.detail_url).status_code,
            405
        )

    def test_empty_tutor_directory(self):

        Profile.objects.filter(
            role='tutor'
        ).update(is_approved=False)

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.context['tutors'].count(),
            0
        )

        self.assertContains(
            response,
            'No Tutors Available'
        )
