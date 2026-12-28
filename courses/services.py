
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404

from accounts.models import Profile
from .models import Course, Enrollment, Lesson

class EnrollmentService:

    @staticmethod
    @transaction.atomic
    def enroll(student, course_id):

        # Validate student permissions
        if not student.is_authenticated or student.is_superuser:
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


class LessonProgressService:

    @staticmethod
    def _validate_student(student):

        if not student.is_authenticated or student.is_superuser:
            raise PermissionDenied(
                'Authentication is required.'
            )

        profile = getattr(student, 'profile', None)

        if not profile or profile.role != Profile.Role.STUDENT:
            raise PermissionDenied(
                'Only students can access course lessons.'
            )

    @staticmethod
    def _get_course(course_id, lock=False):

        courses = Course.objects.all()

        if lock:
            courses = courses.select_for_update()

        try:
            course = courses.get(pk=course_id)

        except Course.DoesNotExist:
            raise Http404('Course not found.')

        tutor_profile = getattr(
            course.tutor,
            'profile',
            None
        )

        if (
            not course.is_published
            or not tutor_profile
            or tutor_profile.role != Profile.Role.TUTOR
            or not tutor_profile.is_approved
        ):
            raise Http404('Course not found.')

        return course

    @staticmethod
    def _get_enrollment(student, course, lock=False):

        enrollments = Enrollment.objects.filter(
            student=student,
            course=course
        )

        if lock:
            enrollments = enrollments.select_for_update()

        enrollment = enrollments.first()

        if enrollment is None:
            raise PermissionDenied(
                'You must enroll in this course first.'
            )

        return enrollment

    @staticmethod
    def _get_lesson(course, lesson_id, lock=False):

        lessons = Lesson.objects.filter(
            course=course
        )

        if lock:
            lessons = lessons.select_for_update()

        try:
            return lessons.get(pk=lesson_id)

        except Lesson.DoesNotExist:
            raise Http404('Lesson not found.')

    @classmethod
    def get_lesson(cls, student, course_id, lesson_id):

        cls._validate_student(student)

        course = cls._get_course(course_id)

        enrollment = cls._get_enrollment(
            student,
            course
        )

        lesson = cls._get_lesson(
            course,
            lesson_id
        )

        return enrollment, lesson

    @classmethod
    @transaction.atomic
    def set_completion(
        cls,
        student,
        course_id,
        lesson_id,
        completed
    ):

        cls._validate_student(student)

        if not isinstance(completed, bool):
            raise ValidationError(
                'Completion status must be a boolean.'
            )

        course = cls._get_course(
            course_id,
            lock=True
        )

        enrollment = cls._get_enrollment(
            student,
            course,
            lock=True
        )

        lesson = cls._get_lesson(
            course,
            lesson_id,
            lock=True
        )

        if completed:
            enrollment.completed_lessons.add(lesson)

        else:
            enrollment.completed_lessons.remove(lesson)

        return enrollment

