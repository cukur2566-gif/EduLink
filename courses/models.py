
from django.conf import settings
from django.db import models
from django.db.models import Count, Q, F
from django.core.validators import MinValueValidator


class Category(models.Model):

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Course(models.Model):

    class Level(models.TextChoices):
        BEGINNER = 'beginner', 'Beginner'
        INTERMEDIATE = 'intermediate', 'Intermediate'
        ADVANCED = 'advanced', 'Advanced'

    tutor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='courses',
        limit_choices_to={'profile__role': 'tutor'}
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='courses'
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    level = models.CharField(
        max_length=20,
        choices=Level.choices,
        default=Level.BEGINNER
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    image = models.ImageField(
        upload_to='courses/',
        blank=True
    )

    is_published = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Lesson(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons'
    )

    title = models.CharField(max_length=200)

    content = models.TextField()

    video_url = models.URLField(blank=True)

    order = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']

        constraints = [
            models.UniqueConstraint(
                fields=['course', 'order'],
                name='unique_lesson_order_per_course'
            )
        ]

    def __str__(self):
        return f'{self.course.title} - {self.title}'


class EnrollmentQuerySet(models.QuerySet):

    def with_progress(self):

        return self.annotate(
            total_lessons_count=Count(
                'course__lessons',
                distinct=True
            ),
            completed_lessons_count=Count(
                'completed_lessons',
                filter=Q(
                    completed_lessons__course_id=F('course_id')
                ),
                distinct=True
            )
        )


class Enrollment(models.Model):

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'profile__role': 'student'}
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )

    completed_lessons = models.ManyToManyField(
        Lesson,
        blank=True,
        related_name='completed_by'
    )

    enrolled_at = models.DateTimeField(auto_now_add=True)

    objects = EnrollmentQuerySet.as_manager()

    class Meta:
        ordering = ['-enrolled_at']

        constraints = [
            models.UniqueConstraint(
                fields=['student', 'course'],
                name='unique_student_course_enrollment'
            )
        ]

    @property
    def progress(self):

        if (
            hasattr(self, 'total_lessons_count')
            and hasattr(self, 'completed_lessons_count')
        ):
            total_lessons = self.total_lessons_count
            completed_lessons = self.completed_lessons_count

        else:
            total_lessons = self.course.lessons.count()

            completed_lessons = (
                self.completed_lessons
                .filter(course_id=self.course_id)
                .count()
            )

        if total_lessons == 0:
            return 0.0

        return round(
            completed_lessons / total_lessons * 100,
            2
        )

    def __str__(self):
        return f'{self.student.username} - {self.course.title}'
