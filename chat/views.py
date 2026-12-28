from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render

from tutoring.models import Booking

from .forms import ChatMessageForm
from .services import ChatService
from .models import ChatMessage


@login_required
def chat_inbox(request):

    if request.user.is_superuser:
        raise PermissionDenied(
            'Administrators cannot access student-tutor chat.'
        )

    profile = getattr(request.user, 'profile', None)

    if profile is None:
        raise PermissionDenied('User profile is required.')

    if profile.is_student:
        bookings = Booking.objects.filter(
            student=request.user
        )
    elif profile.is_tutor and profile.is_approved:
        bookings = Booking.objects.filter(
            slot__tutor=request.user
        )
    else:
        raise PermissionDenied(
            'Your tutor account is awaiting approval.'
        )

    bookings = bookings.select_related(
        'student',
        'slot',
        'slot__tutor'
    ).prefetch_related('messages').order_by('-created_at')[:50]

    return render(
        request,
        'chat/inbox.html',
        {'bookings': bookings}
    )


@login_required
def chat_thread(request, booking_id):

    booking, role = ChatService.get_booking_for_user(
        request.user,
        booking_id
    )

    if request.method == 'POST':
        try:
            form, message = ChatService.send_message(
                user=request.user,
                booking=booking,
                role=role,
                data=request.POST,
            )

            if message is not None:
                messages.success(request, 'Message sent.')
                return redirect('chat:thread', booking_id=booking.pk)

        except ValidationError as error:
            messages.error(
                request,
                ' '.join(error.messages)
            )
            form = ChatMessageForm()

    else:
        form = ChatMessageForm()
        ChatService.mark_incoming_as_read(
            booking,
            request.user
        )

    chat_messages = ChatMessage.objects.filter(
        booking=booking
    ).select_related('sender').order_by('created_at', 'id')

    other_party = (
        booking.slot.tutor
        if role == 'student'
        else booking.student
    )

    return render(
        request,
        'chat/thread.html',
        {
            'booking': booking,
            'role': role,
            'other_party': other_party,
            'chat_messages': chat_messages,
            'form': form,
            'chat_closed': booking.status == Booking.Status.CANCELLED,
        }
    )
