from django.urls import path

from . import views

app_name = 'courses'

urlpatterns = [
    path(
        'tutor/',
        views.tutor_course_list,
        name='tutor_course_list'
    ),
    path(
        'tutor/create/',
        views.tutor_course_create,
        name='tutor_course_create'
    ),
    path(
        'tutor/<int:pk>/edit/',
        views.tutor_course_update,
        name='tutor_course_update'
    ),
    path(
        'tutor/<int:pk>/delete/',
        views.tutor_course_delete,
        name='tutor_course_delete'
    ),
]