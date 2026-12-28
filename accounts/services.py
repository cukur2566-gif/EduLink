
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, Q
from django.utils import timezone

from accounts.models import Profile
from courses.models import Course, Enrollment
from courses.favorites import FavoritesService
from tutoring.models import AvailabilitySlot, Booking, Review

class DashboardService:


    @staticmethod
    def student_statistics(request):

        student = request.user

        profile = getattr(student, "profile", None)

        if (
            not student.is_authenticated
            or student.is_superuser
            or not profile
            or profile.role != Profile.Role.STUDENT
        ):
            raise PermissionDenied(
                "Only students can access student statistics."
            )


        enrolled_courses_count = Enrollment.objects.filter(
            student=student
        ).count()

        favorites_count = FavoritesService.count(request)

        booking_statistics = Booking.objects.filter(
            student=student
        ).aggregate(

            total_bookings_count=Count("id"),

            pending_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.PENDING)
            ),

            confirmed_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.CONFIRMED)
            ),

            cancelled_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.CANCELLED)
            ),

            completed_sessions_count=Count(
                "id",
                filter=Q(status=Booking.Status.DONE)
            ),

            submitted_reviews_count=Count(
                "id",
                filter=Q(
                    status=Booking.Status.DONE,
                    review__isnull=False
                )
            ),

            reviewable_bookings_count=Count(
                "id",
                filter=Q(
                    status=Booking.Status.DONE,
                    review__isnull=True
                )
            )
        )

        return {
            "enrolled_courses_count": enrolled_courses_count,
            "favorites_count": favorites_count,
            **booking_statistics
        }


    @staticmethod
    def tutor_statistics(tutor):

        profile = getattr(tutor, "profile", None)

        if (
            not tutor.is_authenticated
            or not profile
            or profile.role != Profile.Role.TUTOR
            or not profile.is_approved
        ):
            raise PermissionDenied(
                "Only approved tutors can access tutor statistics."
            )

        course_statistics = Course.objects.filter(
            tutor=tutor
        ).aggregate(

            total_courses_count=Count("id"),

            published_courses_count=Count(
                "id",
                filter=Q(is_published=True)
            ),

            draft_courses_count=Count(
                "id",
                filter=Q(is_published=False)
            )
        )

        enrollment_statistics = Enrollment.objects.filter(
            course__tutor=tutor
        ).aggregate(

            total_enrollments_count=Count("id"),

            unique_students_count=Count(
                "student_id",
                distinct=True
            )
        )

        booking_statistics = Booking.objects.filter(
            slot__tutor=tutor
        ).aggregate(

            total_bookings_count=Count("id"),

            pending_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.PENDING)
            ),

            confirmed_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.CONFIRMED)
            ),

            cancelled_bookings_count=Count(
                "id",
                filter=Q(status=Booking.Status.CANCELLED)
            ),

            completed_sessions_count=Count(
                "id",
                filter=Q(status=Booking.Status.DONE)
            )
        )

        review_statistics = Review.objects.filter(
            booking__slot__tutor=tutor,
            booking__status=Booking.Status.DONE
        ).aggregate(

            average_rating=Avg("rating"),

            reviews_count=Count("id")
        )

        if review_statistics["average_rating"] is not None:
            review_statistics["average_rating"] = round(
                review_statistics["average_rating"],
                2
            )

        now = timezone.localtime()

        slots = AvailabilitySlot.objects.filter(
            tutor=tutor
        )

        available_slots_count = slots.filter(
            Q(date__gt=now.date())
            | Q(
                date=now.date(),
                start_time__gt=now.time()
            )
        ).exclude(
            bookings__status__in=[
                Booking.Status.PENDING,
                Booking.Status.CONFIRMED,
                Booking.Status.DONE
            ]
        ).count()

        return {
            **course_statistics,
            **enrollment_statistics,
            **booking_statistics,
            **review_statistics,
            "available_slots_count": available_slots_count
        }
