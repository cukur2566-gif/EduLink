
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

]
