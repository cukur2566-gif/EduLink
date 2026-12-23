
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404

from accounts.models import Profile
from .models import Course, Enrollment


class EnrollmentService:

    @staticmethod
    @transaction.atomic
    def enroll(student, course_id):

        # Validate student permissions
        if not student.is_authenticated:
            raise PermissionDenied(
                'Authentication is required.'
            )

        profile = getattr(student, 'profile', None)

        if not profile or profile.role != Profile.Role.STUDENT:
            raise PermissionDenied(
                'Only students can enroll in courses.'
            )

        # Lock the course during enrollment
        try:
            course = Course.objects.select_for_update().get(
                pk=course_id
            )
        except Course.DoesNotExist:
            raise Http404('Course not found.')

        # Validate course publication
        if not course.is_published:
            raise Http404('Course not found.')

        # Validate tutor approval
        tutor_profile = getattr(course.tutor, 'profile', None)

        if (
            not tutor_profile
            or tutor_profile.role != Profile.Role.TUTOR
            or not tutor_profile.is_approved
        ):
            raise Http404('Course not found.')

        # Prevent duplicate enrollment
        enrollment, created = Enrollment.objects.get_or_create(
            student=student,
            course=course
        )

        if not created:
            raise ValidationError(
                'You are already enrolled in this course.'
            )

        return enrollment
