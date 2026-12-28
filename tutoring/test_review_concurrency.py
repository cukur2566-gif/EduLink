
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import Profile
from tutoring.models import AvailabilitySlot, Booking, Review
from tutoring.services import ReviewService
from tutoring.views import approved_tutors


@skipUnless(
    connection.vendor in ('mysql', 'sqlite'),
    'Concurrency tests require MySQL or SQLite.'
)
class ReviewConcurrencyTests(TransactionTestCase):

    def setUp(self):

        self.student = User.objects.create_user(
            username="concurrent_review_student"
        )
        Profile.objects.create(
            user=self.student,
            role=Profile.Role.STUDENT
        )

        self.other_student = User.objects.create_user(
            username="concurrent_review_other"
        )
        Profile.objects.create(
            user=self.other_student,
            role=Profile.Role.STUDENT
        )

        self.tutor = User.objects.create_user(
            username="concurrent_review_tutor"
        )
        Profile.objects.create(
            user=self.tutor,
            role=Profile.Role.TUTOR,
            is_approved=True
        )

        self.slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=2),
            start_time=time(10, 0),
            end_time=time(11, 0)
        )

        self.booking = Booking.objects.create(
            student=self.student,
            slot=self.slot,
            status=Booking.Status.DONE
        )

        self.second_slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() - timedelta(days=3),
            start_time=time(12, 0),
            end_time=time(13, 0)
        )

        self.second_booking = Booking.objects.create(
            student=self.other_student,
            slot=self.second_slot,
            status=Booking.Status.DONE
        )

    @staticmethod
    def review_worker(
        barrier,
        student_id,
        booking_id,
        rating,
        comment
    ):
        try:
            student = User.objects.get(pk=student_id)

            barrier.wait(timeout=15)

            review = ReviewService.create_review(
                student=student,
                booking_id=booking_id,
                rating=rating,
                comment=comment
            )

            return (
                "created",
                review.pk,
                review.rating,
                review.comment
            )

        except ValidationError as error:
            return (
                "rejected",
                error.messages
            )

        finally:
            connections.close_all()

    def run_concurrent_reviews(self, first, second):

        barrier = Barrier(2)

        with ThreadPoolExecutor(max_workers=2) as executor:

            future1 = executor.submit(
                self.review_worker,
                barrier,
                *first
            )

            future2 = executor.submit(
                self.review_worker,
                barrier,
                *second
            )

            return [
                future1.result(timeout=60),
                future2.result(timeout=60)
            ]

    def test_same_booking_only_one_review_created(self):

        results = self.run_concurrent_reviews(
            (
                self.student.pk,
                self.booking.pk,
                5,
                "First review"
            ),
            (
                self.student.pk,
                self.booking.pk,
                4,
                "Second review"
            )
        )

        statuses = [result[0] for result in results]

        self.assertCountEqual(
            statuses,
            ["created", "rejected"]
        )

        self.assertEqual(
            Review.objects.filter(
                booking=self.booking
            ).count(),
            1
        )

        rejected = next(
            result for result in results
            if result[0] == "rejected"
        )

        self.assertIn(
            "This booking has already been reviewed.",
            rejected[1]
        )

    def test_concurrent_review_preserves_winner_data(self):

        results = self.run_concurrent_reviews(
            (
                self.student.pk,
                self.booking.pk,
                5,
                "Excellent session"
            ),
            (
                self.student.pk,
                self.booking.pk,
                1,
                "Poor session"
            )
        )

        self.assertCountEqual(
            [result[0] for result in results],
            ["created", "rejected"]
        )

        winner = next(
            result for result in results
            if result[0] == "created"
        )

        review = Review.objects.get(
            booking=self.booking
        )

        self.assertEqual(review.pk, winner[1])
        self.assertEqual(review.rating, winner[2])
        self.assertEqual(review.comment, winner[3])

        self.assertEqual(Review.objects.count(), 1)

    def test_different_bookings_can_be_reviewed_concurrently(self):

        results = self.run_concurrent_reviews(
            (
                self.student.pk,
                self.booking.pk,
                5,
                "Excellent session"
            ),
            (
                self.other_student.pk,
                self.second_booking.pk,
                4,
                "Very good session"
            )
        )

        self.assertCountEqual(
            [result[0] for result in results],
            ["created", "created"]
        )

        self.assertEqual(Review.objects.count(), 2)

        self.assertEqual(
            Review.objects.get(
                booking=self.booking
            ).rating,
            5
        )

        self.assertEqual(
            Review.objects.get(
                booking=self.second_booking
            ).rating,
            4
        )

        tutor = approved_tutors().get(
            pk=self.tutor.pk
        )

        self.assertAlmostEqual(
            tutor.average_rating,
            4.5
        )

        self.assertEqual(tutor.review_count, 2)
