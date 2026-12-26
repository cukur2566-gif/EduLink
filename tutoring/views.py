from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.views.decorators.http import require_http_methods

from accounts.decorators import approved_tutor_required

from .forms import AvailabilitySlotForm
from .services import AvailabilityService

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


# ==========================================
# Tutor Availability Management
# ==========================================


@approved_tutor_required
@require_GET
def tutor_availability_list(request):

    slots = AvailabilitySlot.objects.filter(
        tutor=request.user
    ).annotate(
        booking_count=Count('bookings')
    ).order_by(
        'date',
        'start_time'
    )

    now = timezone.now()

    for slot in slots:
        slot.can_modify = (
            slot.booking_count == 0
            and slot.start_datetime > now
        )

    return render(
        request,
        'tutoring/tutor/availability_list.html',
        {
            'slots': slots
        }
    )


@approved_tutor_required
@require_http_methods(['GET', 'POST'])
def tutor_availability_create(request):

    if request.method == 'POST':

        form = AvailabilitySlotForm(
            request.POST,
            tutor=request.user
        )

        if form.is_valid():

            try:
                AvailabilityService.create_slot(
                    tutor=request.user,
                    date=form.cleaned_data['date'],
                    start_time=form.cleaned_data['start_time'],
                    end_time=form.cleaned_data['end_time']
                )

            except ValidationError as error:
                form.add_error(None, error.messages)

            else:
                messages.success(
                    request,
                    'Availability created successfully.'
                )

                return redirect(
                    'tutoring:tutor_availability_list'
                )

    else:
        form = AvailabilitySlotForm(
            tutor=request.user
        )

    return render(
        request,
        'tutoring/tutor/availability_form.html',
        {
            'form': form,
            'page_title': 'Create Availability'
        }
    )


@approved_tutor_required
@require_http_methods(['GET', 'POST'])
def tutor_availability_update(request, pk):

    slot = get_object_or_404(
        AvailabilitySlot,
        pk=pk,
        tutor=request.user
    )

    try:
        AvailabilityService._validate_modification(slot)

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

        return redirect(
            'tutoring:tutor_availability_list'
        )

    if request.method == 'POST':

        form = AvailabilitySlotForm(
            request.POST,
            instance=slot,
            tutor=request.user
        )

        if form.is_valid():

            try:
                AvailabilityService.update_slot(
                    tutor=request.user,
                    slot_id=pk,
                    date=form.cleaned_data['date'],
                    start_time=form.cleaned_data['start_time'],
                    end_time=form.cleaned_data['end_time']
                )

            except ValidationError as error:
                form.add_error(None, error.messages)

            else:
                messages.success(
                    request,
                    'Availability updated successfully.'
                )

                return redirect(
                    'tutoring:tutor_availability_list'
                )

    else:
        form = AvailabilitySlotForm(
            instance=slot,
            tutor=request.user
        )

    return render(
        request,
        'tutoring/tutor/availability_form.html',
        {
            'form': form,
            'slot': slot,
            'page_title': 'Edit Availability'
        }
    )


@approved_tutor_required
@require_http_methods(['GET', 'POST'])
def tutor_availability_delete(request, pk):

    slot = get_object_or_404(
        AvailabilitySlot,
        pk=pk,
        tutor=request.user
    )

    try:
        AvailabilityService._validate_modification(slot)

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

        return redirect(
            'tutoring:tutor_availability_list'
        )

    if request.method == 'POST':

        try:
            AvailabilityService.delete_slot(
                tutor=request.user,
                slot_id=pk
            )

        except ValidationError as error:

            messages.error(
                request,
                ' '.join(error.messages)
            )

        else:
            messages.success(
                request,
                'Availability deleted successfully.'
            )

        return redirect(
            'tutoring:tutor_availability_list'
        )

    return render(
        request,
        'tutoring/tutor/availability_confirm_delete.html',
        {
            'slot': slot
        }
    )
