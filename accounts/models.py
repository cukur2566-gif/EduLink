from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator


class Profile(models.Model):

    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        TUTOR = 'tutor', 'Tutor'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.STUDENT
    )

    is_approved = models.BooleanField(default=False)

    specialization = models.CharField(
        max_length=150,
        blank=True
    )

    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    bio = models.TextField(blank=True)

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    image = models.ImageField(
        upload_to='profiles/',
        blank=True
    )

    last_activity = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} - {self.role}'

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_tutor(self):
        return self.role == self.Role.TUTOR