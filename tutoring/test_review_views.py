
from datetime import time, timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking, Review
from tutoring.services import ReviewService


class ReviewViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username="review_view_student"
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_student = User.objects.create_user(
            username="review_view_other"
        )
        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username="review_view_tutor"
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.no_profile_user = User.objects.create_user(
            username="review_view_no_profile"
        )

        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.tutor,
            date=timezone.localdate() - timedelta(days=2),
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        cls.booking = Booking.objects.create(
            student=cls.student,
            slot=cls.slot,
            status=Booking.Status.DONE
        )

    def setUp(self):
        self.review_url = reverse(
            "tutoring:student_review_create",
            kwargs={"pk": self.booking.pk}
        )

        self.detail_url = reverse(
            "tutoring:student_booking_detail",
            kwargs={"pk": self.booking.pk}
        )

        self.tutor_detail_url = reverse(
            "tutoring:tutor_detail",
            kwargs={"pk": self.tutor.pk}
        )

        self.client.force_login(self.student)

    def submit_review(self, rating=5, comment=""):
        return self.client.post(
            self.review_url,
            {
                "rating": rating,
                "comment": comment
            }
        )

    def create_review(self, rating=5, comment=""):
        return ReviewService.create_review(
            student=self.student,
            booking_id=self.booking.pk,
            rating=rating,
            comment=comment
        )

    # GET and successful submission

    def test_review_page_loads(self):
        response = self.client.get(self.review_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "tutoring/student/review_form.html"
        )

    def test_review_page_context(self):
        response = self.client.get(self.review_url)

        self.assertEqual(
            response.context["booking"].pk,
            self.booking.pk
        )
        self.assertIn("form", response.context)

    def test_get_does_not_create_review(self):
        self.client.get(self.review_url)

        self.assertEqual(Review.objects.count(), 0)

    def test_submit_valid_review(self):
        response = self.submit_review(
            rating=5,
            comment="Excellent session."
        )

        self.assertRedirects(response, self.detail_url)

        review = Review.objects.get(
            booking=self.booking
        )

        self.assertEqual(review.rating, 5)
        self.assertEqual(
            review.comment,
            "Excellent session."
        )

    def test_submit_without_comment(self):
        response = self.client.post(
            self.review_url,
            {"rating": 4}
        )

        self.assertRedirects(response, self.detail_url)

        review = Review.objects.get(
            booking=self.booking
        )

        self.assertEqual(review.rating, 4)
        self.assertEqual(review.comment, "")

    def test_success_message(self):
        response = self.client.post(
            self.review_url,
            {"rating": 5},
            follow=True
        )

        self.assertContains(
            response,
            "Your review has been submitted successfully."
        )

    # Invalid input

    def test_invalid_low_rating(self):
        response = self.submit_review(rating=0)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "rating",
            response.context["form"].errors
        )
        self.assertEqual(Review.objects.count(), 0)

    def test_invalid_high_rating(self):
        response = self.submit_review(rating=6)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "rating",
            response.context["form"].errors
        )
        self.assertEqual(Review.objects.count(), 0)

    def test_missing_rating(self):
        response = self.client.post(
            self.review_url,
            {"comment": "Missing rating"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "rating",
            response.context["form"].errors
        )
        self.assertEqual(Review.objects.count(), 0)

    def test_invalid_decimal_rating(self):
        response = self.submit_review(rating="2.5")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Review.objects.count(), 0)

    def test_comment_too_long(self):
        response = self.submit_review(
            comment="a" * 1001
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "comment",
            response.context["form"].errors
        )
        self.assertEqual(Review.objects.count(), 0)

    # Authentication and authorization

    def test_guest_get_requires_login(self):
        self.client.logout()

        response = self.client.get(self.review_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_guest_post_requires_login(self):
        self.client.logout()

        response = self.submit_review()

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
        self.assertEqual(Review.objects.count(), 0)

    def test_tutor_get_forbidden(self):
        self.client.force_login(self.tutor)

        response = self.client.get(self.review_url)

        self.assertEqual(response.status_code, 403)

    def test_tutor_post_forbidden(self):
        self.client.force_login(self.tutor)

        response = self.submit_review()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_user_without_profile_forbidden(self):
        self.client.force_login(self.no_profile_user)

        response = self.client.get(self.review_url)

        self.assertEqual(response.status_code, 403)

    def test_other_student_get_returns_404(self):
        self.client.force_login(self.other_student)

        response = self.client.get(self.review_url)

        self.assertEqual(response.status_code, 404)

    def test_other_student_post_returns_404(self):
        self.client.force_login(self.other_student)

        response = self.submit_review()

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Review.objects.count(), 0)

    def test_nonexistent_booking_returns_404(self):
        url = reverse(
            "tutoring:student_review_create",
            kwargs={"pk": 999999}
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    # Booking status restrictions

    def test_pending_booking_get_rejected(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.PENDING
        )

        response = self.client.get(self.review_url)

        self.assertRedirects(response, self.detail_url)

    def test_pending_booking_post_rejected(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.PENDING
        )

        response = self.submit_review()

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Review.objects.count(), 0)

    def test_confirmed_booking_post_rejected(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.CONFIRMED
        )

        response = self.submit_review()

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Review.objects.count(), 0)

    def test_cancelled_booking_post_rejected(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.CANCELLED
        )

        response = self.submit_review()

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Review.objects.count(), 0)

    # Duplicate review prevention

    def test_duplicate_review_get_redirects(self):
        self.create_review()

        response = self.client.get(self.review_url)

        self.assertRedirects(response, self.detail_url)

    def test_duplicate_review_post_redirects(self):
        self.create_review(rating=5)

        response = self.submit_review(rating=1)

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Review.objects.count(), 1)

    def test_duplicate_preserves_original(self):
        review = self.create_review(
            rating=5,
            comment="Original comment"
        )

        self.submit_review(
            rating=1,
            comment="Modified comment"
        )

        review.refresh_from_db()

        self.assertEqual(review.rating, 5)
        self.assertEqual(
            review.comment,
            "Original comment"
        )

    # Booking detail integration

    def test_completed_booking_can_be_reviewed(self):
        response = self.client.get(self.detail_url)

        self.assertTrue(response.context["can_review"])
        self.assertIsNone(response.context["review"])

    def test_reviewed_booking_cannot_be_reviewed_again(self):
        review = self.create_review()

        response = self.client.get(self.detail_url)

        self.assertFalse(response.context["can_review"])
        self.assertEqual(
            response.context["review"].pk,
            review.pk
        )

    def test_pending_booking_cannot_be_reviewed(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.PENDING
        )

        response = self.client.get(self.detail_url)

        self.assertFalse(response.context["can_review"])

    def test_existing_review_displayed(self):
        self.create_review(
            comment="Excellent tutoring experience."
        )

        response = self.client.get(self.detail_url)

        self.assertContains(
            response,
            "Excellent tutoring experience."
        )

    # Public review display

    def test_public_tutor_profile_displays_review(self):
        self.create_review(
            rating=5,
            comment="Highly recommended tutor."
        )

        self.client.logout()

        response = self.client.get(
            self.tutor_detail_url
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Highly recommended tutor."
        )

    def test_public_tutor_rating_context(self):
        self.create_review(rating=5)

        self.client.logout()

        response = self.client.get(
            self.tutor_detail_url
        )

        tutor = response.context["tutor"]

        self.assertEqual(tutor.average_rating, 5.0)
        self.assertEqual(tutor.review_count, 1)

    def test_review_comment_is_html_escaped(self):
        self.create_review(
            comment="<script>alert(1)</script>"
        )

        response = self.client.get(
            self.tutor_detail_url
        )

        self.assertNotContains(
            response,
            "<script>alert(1)</script>"
        )

        self.assertContains(
            response,
            "&lt;script&gt;alert(1)&lt;/script&gt;"
        )

    # Request security

    def test_forged_fields_are_ignored(self):
        response = self.client.post(
            self.review_url,
            {
                "rating": 5,
                "comment": "Valid review",
                "booking": 999999,
                "student": self.other_student.pk,
                "created_at": "2000-01-01"
            }
        )

        self.assertRedirects(response, self.detail_url)

        review = Review.objects.get()

        self.assertEqual(
            review.booking_id,
            self.booking.pk
        )
        self.assertEqual(
            review.booking.student_id,
            self.student.pk
        )

    def test_put_method_not_allowed(self):
        response = self.client.put(self.review_url)

        self.assertEqual(response.status_code, 405)

    def test_delete_method_not_allowed(self):
        response = self.client.delete(self.review_url)

        self.assertEqual(response.status_code, 405)

    def test_post_without_csrf_token_rejected(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.student)

        response = csrf_client.post(
            self.review_url,
            {"rating": 5}
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_post_with_valid_csrf_token_accepted(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.student)

        response = csrf_client.get(self.review_url)

        self.assertEqual(response.status_code, 200)

        token = csrf_client.cookies["csrftoken"].value

        response = csrf_client.post(
            self.review_url,
            {
                "rating": 5,
                "comment": "CSRF protected review",
                "csrfmiddlewaretoken": token
            }
        )

        self.assertRedirects(response, self.detail_url)
        self.assertEqual(Review.objects.count(), 1)
