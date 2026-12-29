"""Create idempotent demo accounts and sample content for EduLink."""

import os
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Profile
from courses.models import Category, Course, Enrollment, Lesson
from notifications.models import Notification
from tutoring.models import AvailabilitySlot, Booking, Review

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed demo accounts, categories, a course, lessons and slots.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--password',
            default=os.getenv('DEMO_PASSWORD', 'EduLink@2027'),
            help='Password assigned to the demo tutor/student accounts '
                 'and to a newly created admin account.',
        )
        parser.add_argument(
            '--admin-password',
            default=os.getenv('ADMIN_PASSWORD'),
            help='Private password for the admin account. An existing '
                 'admin password is preserved unless this is provided.',
        )

    def handle(self, *args, **options):
        password = options['password']
        admin_password = options['admin_password']

        admin, admin_created = User.objects.get_or_create(
            username='Abdullah',
            defaults={
                'first_name': 'Abdullah',
                'last_name': 'Elkurd',
                'email': 'admin@edulink.local',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        admin.is_staff = True
        admin.is_superuser = True
        if admin_password:
            admin.set_password(admin_password)
        elif admin_created:
            admin.set_unusable_password()
        admin.save()

        tutor, _ = User.objects.get_or_create(
            username='tutor_demo',
            defaults={
                'first_name': 'Mohammed',
                'last_name': 'Hassan',
                'email': 'tutor@edulink.local',
            },
        )
        tutor.set_password(password)
        tutor.save()

        Profile.objects.update_or_create(
            user=tutor,
            defaults={
                'role': Profile.Role.TUTOR,
                'is_approved': True,
                'specialization': 'Web Development & Django',
                'hourly_rate': 45,
                'bio': 'Experienced Django instructor offering '
                       'recorded courses and private sessions.',
            },
        )

        student, _ = User.objects.get_or_create(
            username='student_demo',
            defaults={
                'first_name': 'Lina',
                'last_name': 'Ahmad',
                'email': 'student@edulink.local',
            },
        )
        student.set_password(password)
        student.save()

        Profile.objects.update_or_create(
            user=student,
            defaults={'role': Profile.Role.STUDENT},
        )

        category, _ = Category.objects.get_or_create(
            name='Web Development',
            defaults={
                'description': 'Modern web development with Python, '
                               'Django and databases.',
            },
        )

        for name in (
            'Python Programming',
            'Database Systems',
            'Data Science',
            'Mobile Applications',
        ):
            Category.objects.get_or_create(name=name)

        course, _ = Course.objects.get_or_create(
            tutor=tutor,
            title='Django Web Development Masterclass',
            defaults={
                'category': category,
                'description': 'Build complete web applications with '
                               'Django, MySQL, templates and REST APIs.',
                'level': Course.Level.INTERMEDIATE,
                'price': 75,
                'is_published': True,
            },
        )

        lesson_titles = (
            'Introduction to Django and Project Structure',
            'Django Models, ORM and MySQL',
            'Views, Templates and Django REST Framework',
        )

        lessons = []
        for order, title in enumerate(lesson_titles, start=1):
            lesson, _ = Lesson.objects.get_or_create(
                course=course,
                order=order,
                defaults={
                    'title': title,
                    'content': (
                        f'Lesson {order}: {title}. '
                        'Study the concepts, then practice them in '
                        'your own project.'
                    ),
                },
            )
            lessons.append(lesson)

        enrollment, _ = Enrollment.objects.get_or_create(
            student=student,
            course=course,
        )
        if lessons:
            enrollment.completed_lessons.add(lessons[0])

        today = timezone.localdate()
        slot_definitions = [
            (today + timedelta(days=offset), time(hour, 0),
             time(hour + 1, 0))
            for offset, hour in [(d, 10) for d in range(2, 61, 2)]
        ]

        slots = []
        for date, start_time, end_time in slot_definitions:
            slot, _ = AvailabilitySlot.objects.get_or_create(
                tutor=tutor,
                date=date,
                start_time=start_time,
                defaults={'end_time': end_time},
            )
            slots.append(slot)

        if slots:
            booking, booking_created = Booking.objects.get_or_create(
                student=student,
                slot=slots[0],
                defaults={
                    'status': Booking.Status.PENDING,
                    'note': 'I would like help with Django models.',
                },
            )
            if booking_created:
                Notification.objects.create(
                    user=tutor,
                    kind=Notification.Kind.MESSAGE_RECEIVED,
                    message=(
                        f'New booking #{booking.pk} from '
                        f'{student.username}.'
                    ),
                    booking=booking,
                )

        past_slot, _ = AvailabilitySlot.objects.get_or_create(
            tutor=tutor,
            date=today - timedelta(days=3),
            start_time=time(10, 0),
            defaults={'end_time': time(11, 0)},
        )

        past_booking, _ = Booking.objects.get_or_create(
            student=student,
            slot=past_slot,
            defaults={'status': Booking.Status.DONE},
        )

        Review.objects.get_or_create(
            booking=past_booking,
            defaults={
                'rating': 5,
                'comment': 'Very clear explanation and helpful examples.',
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                'Demo data ready. Accounts: Abdullah (admin), '
                'tutor_demo (approved tutor), student_demo (student). '
                'Future availability slots span the next 60 days.'
            )
        )
