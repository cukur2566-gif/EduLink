
from django.urls import path

from . import views

app_name = 'tutoring'

urlpatterns = [

    # Public Tutor Directory
    path(
        '',
        views.tutor_list,
        name='tutor_list'
    ),

    path(
        '<int:pk>/',
        views.tutor_detail,
        name='tutor_detail'
    ),

    # Tutor Availability Management
    path(
        'availability/',
        views.tutor_availability_list,
        name='tutor_availability_list'
    ),

    path(
        'availability/create/',
        views.tutor_availability_create,
        name='tutor_availability_create'
    ),

    path(
        'availability/<int:pk>/edit/',
        views.tutor_availability_update,
        name='tutor_availability_update'
    ),

    path(
        'availability/<int:pk>/delete/',
        views.tutor_availability_delete,
        name='tutor_availability_delete'
    ),

    # Student Booking Management
    path(
        'slots/<int:slot_id>/book/',
        views.student_booking_create,
        name='student_booking_create'
    ),

    path(
        'student/bookings/',
        views.student_booking_list,
        name='student_booking_list'
    ),

    path(
        'student/bookings/<int:pk>/',
        views.student_booking_detail,
        name='student_booking_detail'
    ),

    path(
        'student/bookings/<int:pk>/cancel/',
        views.student_booking_cancel,
        name='student_booking_cancel'
    ),

    path(
         'student/bookings/<int:pk>/review/',
          views.student_review_create,
          name='student_review_create',
    ),

    # Tutor Booking Management
    path(
        'bookings/',
        views.tutor_booking_list,
        name='tutor_booking_list'
    ),

    path(
        'bookings/<int:pk>/',
        views.tutor_booking_detail,
        name='tutor_booking_detail'
    ),

    path(
        'bookings/<int:pk>/confirm/',
        views.tutor_booking_confirm,
        name='tutor_booking_confirm'
    ),

    path(
        'bookings/<int:pk>/cancel/',
        views.tutor_booking_cancel,
        name='tutor_booking_cancel'
    ),

    path(
        'bookings/<int:pk>/complete/',
        views.tutor_booking_complete,
        name='tutor_booking_complete'
    ),
]
