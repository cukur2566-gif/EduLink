
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import TestCase, RequestFactory
from django.utils import timezone

from accounts.models import Profile
from accounts.decorators import (
    student_required,
    tutor_required,
    approved_tutor_required,
)
from courses.services import (
    EnrollmentService,
    LessonProgressService,
)
from tutoring.services import (
    AvailabilityService,
    BookingService,
    ReviewService,
)

User = get_user_model()


class RoleSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin_student = User.objects.create_superuser(
            username="admin_student",
            password="TestPassword123!",
        )

        Profile.objects.create(
            user=cls.admin_student,
            role=Profile.Role.STUDENT,
        )

        cls.admin_tutor = User.objects.create_superuser(
            username="admin_tutor",
            password="TestPassword123!",
        )

        Profile.objects.create(
            user=cls.admin_tutor,
            role=Profile.Role.TUTOR,
            is_approved=True,
        )

    def setUp(self):
        self.factory = RequestFactory()

    def check_decorator(self, decorator, user):
        request = self.factory.get("/")
        request.user = user

        @decorator
        def protected_view(request):
            return HttpResponse("Allowed")

        with self.assertRaises(PermissionDenied):
            protected_view(request)

    def test_student_decorator_rejects_superuser(self):
        self.check_decorator(
            student_required,
            self.admin_student,
        )

    def test_tutor_decorator_rejects_superuser(self):
        self.check_decorator(
            tutor_required,
            self.admin_tutor,
        )

    def test_approved_tutor_decorator_rejects_superuser(self):
        self.check_decorator(
            approved_tutor_required,
            self.admin_tutor,
        )

    def test_enrollment_service_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            EnrollmentService.enroll(
                student=self.admin_student,
                course_id=1,
            )

    def test_lesson_access_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            LessonProgressService.get_lesson(
                student=self.admin_student,
                course_id=1,
                lesson_id=1,
            )

    def test_lesson_completion_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            LessonProgressService.set_completion(
                student=self.admin_student,
                course_id=1,
                lesson_id=1,
                completed=True,
            )

    def test_availability_service_rejects_superuser(self):
        date = timezone.localdate() + timedelta(days=1)

        with self.assertRaises(PermissionDenied):
            AvailabilityService.create_slot(
                tutor=self.admin_tutor,
                date=date,
                start_time=timezone.datetime.strptime(
                    "10:00", "%H:%M"
                ).time(),
                end_time=timezone.datetime.strptime(
                    "11:00", "%H:%M"
                ).time(),
            )

    def test_booking_service_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            BookingService.create_booking(
                student=self.admin_student,
                slot_id=1,
            )

    def test_booking_status_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            BookingService.change_status(
                actor=self.admin_tutor,
                booking_id=1,
                new_status="confirmed",
            )

    def test_review_service_rejects_superuser(self):
        with self.assertRaises(PermissionDenied):
            ReviewService.create_review(
                student=self.admin_student,
                booking_id=1,
                rating=5,
            )
