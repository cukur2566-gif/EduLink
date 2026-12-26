
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Q
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_GET
from django.utils import timezone

from .models import AvailabilitySlot, Booking, Review


User = get_user_model()


def approved_tutors():
    return User.objects.filter(
        profile__role='tutor',
        profile__is_approved=True
    ).select_related('profile').annotate(
        average_rating=Avg(
            'availability_slots__bookings__review__rating',
            filter=Q(
                availability_slots__bookings__status=
                Booking.Status.DONE
            )
        ),
        review_count=Count(
            'availability_slots__bookings__review',
            filter=Q(
                availability_slots__bookings__status=
                Booking.Status.DONE
            ),
            distinct=True
        )
    )


@require_GET
def tutor_list(request):

    tutors = approved_tutors().order_by(
        'first_name',
        'last_name',
        'username'
    )

    return render(
        request,
        'tutoring/tutor_list.html',
        {
            'tutors': tutors
        }
    )


@require_GET
def tutor_detail(request, pk):

    tutor = get_object_or_404(
        approved_tutors(),
        pk=pk
    )

    now = timezone.localtime()

    slots = AvailabilitySlot.objects.filter(
        tutor=tutor
    ).filter(
        Q(date__gt=now.date()) |
        Q(
            date=now.date(),
            start_time__gt=now.time()
        )
    ).exclude(
        bookings__status__in=[
            Booking.Status.PENDING,
            Booking.Status.CONFIRMED,
            Booking.Status.DONE
        ]
    ).order_by(
        'date',
        'start_time'
    )

    reviews = Review.objects.filter(
        booking__slot__tutor=tutor,
        booking__status=Booking.Status.DONE
    ).select_related(
        'booking__student'
    ).order_by('-created_at')

    courses = tutor.courses.filter(
        is_published=True
    ).select_related('category')

    return render(
        request,
        'tutoring/tutor_detail.html',
        {
            'tutor': tutor,
            'slots': slots,
            'reviews': reviews,
            'courses': courses
        }
    )
