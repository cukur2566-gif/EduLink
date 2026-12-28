from .forms import ReviewForm
from .services import ReviewService
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from accounts.decorators import student_required
from .forms import BookingForm
from .services import BookingService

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
        booking_count=Count('bookings'),

        active_booking_count=Count(
            'bookings',
            filter=~Q(
                bookings__status=Booking.Status.CANCELLED
            )
        )
    ).order_by(
        'date',
        'start_time'
    )

    now = timezone.now()

    for slot in slots:

        is_future = slot.start_datetime > now

        slot.can_modify = (
            slot.booking_count == 0
            and is_future
        )

        slot.is_available_display = (
            slot.active_booking_count == 0
            and is_future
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


# ==========================================
# Student Booking Views
# ==========================================


@student_required
@require_http_methods(['GET', 'POST'])
def student_booking_create(request, slot_id):

    slot = get_object_or_404(
        AvailabilitySlot.objects.select_related(
            'tutor',
            'tutor__profile'
        ),
        pk=slot_id,
        tutor__profile__role='tutor',
        tutor__profile__is_approved=True
    )

    if not slot.is_available:
        messages.error(
            request,
            'This session is no longer available.'
        )

        return redirect(
            'tutoring:tutor_detail',
            pk=slot.tutor_id
        )

    if request.method == 'POST':

        form = BookingForm(request.POST)

        if form.is_valid():

            try:
                booking = BookingService.create_booking(
                    student=request.user,
                    slot_id=slot.pk,
                    note=form.cleaned_data['note']
                )

            except ValidationError as error:

                form.add_error(None, error.messages)

            else:

                messages.success(
                    request,
                    'Booking submitted successfully. '
                    'Waiting for tutor confirmation.'
                )

                return redirect(
                    'tutoring:student_booking_detail',
                    pk=booking.pk
                )

    else:

        form = BookingForm()

    return render(
        request,
        'tutoring/student/booking_form.html',
        {
            'form': form,
            'slot': slot
        }
    )


@student_required
@require_GET
def student_booking_list(request):

    bookings = Booking.objects.filter(
        student=request.user
    ).select_related(
        'slot',
        'slot__tutor',
        'slot__tutor__profile'
    ).order_by('-created_at', '-pk')

    status = request.GET.get('status', '')

    if status in Booking.Status.values:

        bookings = bookings.filter(status=status)

    else:

        status = ''

    paginator = Paginator(bookings, 10)

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    return render(
        request,
        'tutoring/student/booking_list.html',
        {
            'bookings': page_obj.object_list,
            'page_obj': page_obj,
            'selected_status': status,
            'status_choices': Booking.Status.choices
        }
    )



@student_required
@require_GET
def student_booking_detail(request, pk):

    booking = get_object_or_404(
        Booking.objects.select_related(
            "slot",
            "slot__tutor",
            "slot__tutor__profile",
            "review",
        ),
        pk=pk,
        student=request.user,
    )

    can_cancel = _can_cancel_booking(booking)

    review = getattr(booking, "review", None)

    can_review = (
        booking.status == Booking.Status.DONE
        and review is None
    )

    return render(
        request,
        "tutoring/student/booking_detail.html",
        {
            "booking": booking,
            "can_cancel": can_cancel,
            "can_review": can_review,
            "review": review,
        },
    )


def _can_cancel_booking(booking):
    return (
        booking.status == Booking.Status.PENDING
        or (
            booking.status == Booking.Status.CONFIRMED
            and booking.slot.start_datetime > timezone.now()
        )
    )



@student_required
@require_http_methods(['GET', 'POST'])
def student_booking_cancel(request, pk):

    booking = get_object_or_404(
        Booking.objects.select_related(
            'slot',
            'slot__tutor'
        ),
        pk=pk,
        student=request.user
    )

    can_cancel = _can_cancel_booking(booking)

    if not can_cancel:

        messages.error(
            request,
            'This booking cannot be cancelled.'
        )

        return redirect(
            'tutoring:student_booking_detail',
            pk=booking.pk
        )

    if request.method == 'POST':

        try:

            BookingService.change_status(
                actor=request.user,
                booking_id=booking.pk,
                new_status=Booking.Status.CANCELLED
            )

        except ValidationError as error:

            messages.error(
                request,
                ' '.join(error.messages)
            )

        else:

            messages.success(
                request,
                'Booking cancelled successfully.'
            )

        return redirect(
            'tutoring:student_booking_detail',
            pk=booking.pk
        )

    return render(
        request,
        'tutoring/student/booking_confirm_cancel.html',
        {
            'booking': booking
        }
    )


# ==========================================
# Tutor Booking Management
# ==========================================


@approved_tutor_required
@require_GET
def tutor_booking_list(request):

    bookings = Booking.objects.filter(
        slot__tutor=request.user
    ).select_related(
        'student',
        'student__profile',
        'slot'
    ).order_by('-created_at', '-pk')

    status = request.GET.get('status', '')

    if status in Booking.Status.values:
        bookings = bookings.filter(status=status)
    else:
        status = ''

    paginator = Paginator(bookings, 10)

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    return render(
        request,
        'tutoring/tutor/booking_list.html',
        {
            'bookings': page_obj.object_list,
            'page_obj': page_obj,
            'selected_status': status,
            'status_choices': Booking.Status.choices
        }
    )


@approved_tutor_required
@require_GET
def tutor_booking_detail(request, pk):

    booking = get_object_or_404(
        Booking.objects.select_related(
            'student',
            'student__profile',
            'slot'
        ),
        pk=pk,
        slot__tutor=request.user
    )

    now = timezone.now()

    can_confirm = (
        booking.status == Booking.Status.PENDING
        and booking.slot.start_datetime > now
    )

    can_cancel = _can_cancel_booking(booking)

    can_complete = (
        booking.status == Booking.Status.CONFIRMED
        and booking.slot.end_datetime <= now
    )

    return render(
        request,
        'tutoring/tutor/booking_detail.html',
        {
            'booking': booking,
            'can_confirm': can_confirm,
            'can_cancel': can_cancel,
            'can_complete': can_complete
        }
    )


def _tutor_booking_transition(
    request,
    pk,
    new_status,
    success_message
):

    booking = get_object_or_404(
        Booking,
        pk=pk,
        slot__tutor=request.user
    )

    try:

        BookingService.change_status(
            actor=request.user,
            booking_id=booking.pk,
            new_status=new_status
        )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    else:

        messages.success(
            request,
            success_message
        )

    return redirect(
        'tutoring:tutor_booking_detail',
        pk=booking.pk
    )


@approved_tutor_required
@require_POST
def tutor_booking_confirm(request, pk):

    return _tutor_booking_transition(
        request,
        pk,
        Booking.Status.CONFIRMED,
        'Booking confirmed successfully.'
    )


@approved_tutor_required
@require_POST
def tutor_booking_cancel(request, pk):

    return _tutor_booking_transition(
        request,
        pk,
        Booking.Status.CANCELLED,
        'Booking cancelled successfully.'
    )


@approved_tutor_required
@require_POST
def tutor_booking_complete(request, pk):

    return _tutor_booking_transition(
        request,
        pk,
        Booking.Status.DONE,
        'Session completed successfully.'
    )


@student_required
@require_http_methods(["GET", "POST"])
def student_review_create(request, pk):

    booking = get_object_or_404(
        Booking.objects.select_related(
            "slot",
            "slot__tutor",
            "slot__tutor__profile",
        ),
        pk=pk,
        student=request.user,
    )

    # Only completed bookings can be reviewed
    if booking.status != Booking.Status.DONE:

        messages.error(
            request,
            "Only completed bookings can be reviewed.",
        )

        return redirect(
            "tutoring:student_booking_detail",
            pk=booking.pk,
        )

    # Prevent duplicate reviews
    if Review.objects.filter(booking=booking).exists():

        messages.error(
            request,
            "This booking has already been reviewed.",
        )

        return redirect(
            "tutoring:student_booking_detail",
            pk=booking.pk,
        )

    if request.method == "POST":

        form = ReviewForm(request.POST)

        if form.is_valid():

            try:
                ReviewService.create_review(
                    student=request.user,
                    booking_id=booking.pk,
                    rating=form.cleaned_data["rating"],
                    comment=form.cleaned_data["comment"],
                )

            except ValidationError as error:
                form.add_error(None, error.messages)

            else:
                messages.success(
                    request,
                    "Your review has been submitted successfully.",
                )

                return redirect(
                    "tutoring:student_booking_detail",
                    pk=booking.pk,
                )

    else:
        form = ReviewForm()

    return render(
        request,
        "tutoring/student/review_form.html",
        {
            "form": form,
            "booking": booking,
        },
    )
