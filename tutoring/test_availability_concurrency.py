
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta, time
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import Profile

from .models import AvailabilitySlot
from .services import AvailabilityService


User = get_user_model()



@skipUnless(
    connection.vendor in ('mysql', 'sqlite'),
    'Concurrency tests require MySQL or SQLite.'
)
class AvailabilityConcurrencyTests(TransactionTestCase):

    def setUp(self):

        self.tutor = User.objects.create_user(
            username='concurrency_tutor'
        )

        Profile.objects.create(
            user=self.tutor,
            role='tutor',
            is_approved=True
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=7)
        )

    def run_concurrent_requests(self, first, second):

        barrier = Barrier(2)

        tutor_id = self.tutor.pk
        future_date = self.future_date

        def worker(start, end):

            try:

                tutor = User.objects.get(pk=tutor_id)

                barrier.wait(timeout=10)

                AvailabilityService.create_slot(
                    tutor=tutor,
                    date=future_date,
                    start_time=start,
                    end_time=end
                )

                return 'created'

            except ValidationError:

                return 'rejected'

            finally:

                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:

            first_future = executor.submit(
                worker, *first
            )

            second_future = executor.submit(
                worker, *second
            )

            return [
                first_future.result(timeout=30),
                second_future.result(timeout=30)
            ]

    def test_concurrent_duplicate_slots(self):

        results = self.run_concurrent_requests(
            (time(10), time(12)),
            (time(10), time(12))
        )

        self.assertCountEqual(
            results,
            ['created', 'rejected']
        )

        self.assertEqual(
            AvailabilitySlot.objects.filter(
                tutor=self.tutor
            ).count(),
            1
        )

    def test_concurrent_overlapping_slots(self):

        results = self.run_concurrent_requests(
            (time(10), time(12)),
            (time(11), time(13))
        )

        self.assertCountEqual(
            results,
            ['created', 'rejected']
        )

        self.assertEqual(
            AvailabilitySlot.objects.filter(
                tutor=self.tutor
            ).count(),
            1
        )

    def test_concurrent_non_overlapping_slots(self):

        results = self.run_concurrent_requests(
            (time(10), time(12)),
            (time(12), time(14))
        )

        self.assertCountEqual(
            results,
            ['created', 'created']
        )

        self.assertEqual(
            AvailabilitySlot.objects.filter(
                tutor=self.tutor
            ).count(),
            2
        )
