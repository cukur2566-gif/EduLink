
from datetime import time, timedelta

from django.contrib.auth.models import User, AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking, Review
from tutoring.services import ReviewService
from tutoring.views import approved_tutors


class ReviewServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            username="review_student"
        )
        Profile.objects.create(
            user=cls.student,
            role=Profile.Role.STUDENT
        )

        cls.other_student = User.objects.create_user(
            username="other_review_student"
        )
        Profile.objects.create(
            user=cls.other_student,
            role=Profile.Role.STUDENT
        )

        cls.tutor = User.objects.create_user(
            username="review_tutor"
        )
        Profile.objects.create(
            user=cls.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        cls.no_profile_user = User.objects.create_user(
            username="no_review_profile"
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

    def create_review(self, rating=5, comment=""):
        return ReviewService.create_review(
            student=self.student,
            booking_id=self.booking.pk,
            rating=rating,
            comment=comment
        )

    # Successful review creation

    def test_create_valid_review(self):
        review = self.create_review(
            rating=5,
            comment="Excellent session."
        )

        review.refresh_from_db()

        self.assertEqual(review.booking_id, self.booking.pk)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, "Excellent session.")
        self.assertEqual(Review.objects.count(), 1)

    def test_minimum_rating(self):
        review = self.create_review(rating=1)
        self.assertEqual(review.rating, 1)

    def test_maximum_rating(self):
        review = self.create_review(rating=5)
        self.assertEqual(review.rating, 5)

    def test_empty_comment(self):
        review = self.create_review(comment="")
        self.assertEqual(review.comment, "")

    def test_none_comment(self):
        review = self.create_review(comment=None)
        self.assertEqual(review.comment, "")

    def test_comment_is_trimmed(self):
        review = self.create_review(
            comment="  Very helpful session.  "
        )
        self.assertEqual(
            review.comment,
            "Very helpful session."
        )

    def test_whitespace_comment(self):
        review = self.create_review(comment="    ")
        self.assertEqual(review.comment, "")

    def test_maximum_comment_length(self):
        review = self.create_review(comment="a" * 1000)
        self.assertEqual(len(review.comment), 1000)

    def test_comment_exceeds_maximum_length(self):
        with self.assertRaises(ValidationError):
            self.create_review(comment="a" * 1001)

        self.assertEqual(Review.objects.count(), 0)

    # Rating validation

    def test_rating_below_minimum(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=0)

    def test_rating_above_maximum(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=6)

    def test_negative_rating(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=-1)

    def test_decimal_rating(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=2.5)

    def test_string_rating(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating="5")

    def test_boolean_rating(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=True)

    def test_none_rating(self):
        with self.assertRaises(ValidationError):
            self.create_review(rating=None)

    # Booking status restrictions

    def test_pending_booking_cannot_be_reviewed(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.PENDING
        )

        with self.assertRaises(ValidationError):
            self.create_review()

        self.assertEqual(Review.objects.count(), 0)

    def test_confirmed_booking_cannot_be_reviewed(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.CONFIRMED
        )

        with self.assertRaises(ValidationError):
            self.create_review()

        self.assertEqual(Review.objects.count(), 0)

    def test_cancelled_booking_cannot_be_reviewed(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            status=Booking.Status.CANCELLED
        )

        with self.assertRaises(ValidationError):
            self.create_review()

        self.assertEqual(Review.objects.count(), 0)

    # Duplicate review prevention

    def test_duplicate_review_is_rejected(self):
        self.create_review(rating=5)

        with self.assertRaises(ValidationError):
            self.create_review(rating=3)

        self.assertEqual(Review.objects.count(), 1)

    def test_duplicate_preserves_original_review(self):
        review = self.create_review(
            rating=5,
            comment="Original comment"
        )

        with self.assertRaises(ValidationError):
            self.create_review(
                rating=1,
                comment="Replacement comment"
            )

        review.refresh_from_db()

        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, "Original comment")

    # Ownership and role permissions

    def test_guest_cannot_create_review(self):
        with self.assertRaises(PermissionDenied):
            ReviewService.create_review(
                student=AnonymousUser(),
                booking_id=self.booking.pk,
                rating=5
            )

    def test_tutor_cannot_create_review(self):
        with self.assertRaises(PermissionDenied):
            ReviewService.create_review(
                student=self.tutor,
                booking_id=self.booking.pk,
                rating=5
            )

    def test_user_without_profile_cannot_review(self):
        with self.assertRaises(PermissionDenied):
            ReviewService.create_review(
                student=self.no_profile_user,
                booking_id=self.booking.pk,
                rating=5
            )

    def test_other_student_cannot_review_booking(self):
        with self.assertRaises(Http404):
            ReviewService.create_review(
                student=self.other_student,
                booking_id=self.booking.pk,
                rating=5
            )

        self.assertEqual(Review.objects.count(), 0)

    def test_nonexistent_booking(self):
        with self.assertRaises(Http404):
            ReviewService.create_review(
                student=self.student,
                booking_id=999999,
                rating=5
            )

    # Data integrity and rating aggregation

    def test_review_preserves_booking_status(self):
        self.create_review()

        self.booking.refresh_from_db()

        self.assertEqual(
            self.booking.status,
            Booking.Status.DONE
        )

    def test_reverse_review_relationship(self):
        review = self.create_review()

        self.assertEqual(
            self.booking.review.pk,
            review.pk
        )

    def test_tutor_rating_is_updated(self):
        self.create_review(rating=5)

        tutor = approved_tutors().get(pk=self.tutor.pk)

        self.assertEqual(tutor.average_rating, 5.0)
        self.assertEqual(tutor.review_count, 1)

    def test_multiple_reviews_update_average(self):
        self.create_review(rating=5)

        second_slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=3),
            start_time=time(12, 0),
            end_time=time(13, 0)
        )

        second_booking = Booking.objects.create(
            student=self.other_student,
            slot=second_slot,
            status=Booking.Status.DONE
        )

        ReviewService.create_review(
            student=self.other_student,
            booking_id=second_booking.pk,
            rating=4,
            comment="Very good session."
        )

        tutor = approved_tutors().get(pk=self.tutor.pk)

        self.assertAlmostEqual(tutor.average_rating, 4.5)
        self.assertEqual(tutor.review_count, 2)
        self.assertEqual(Review.objects.count(), 2)
