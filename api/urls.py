
from django.urls import path

from .views import (
    CourseListAPIView,
    CourseDetailAPIView,
    StudentBookingAPIView,
)


app_name = 'api'


urlpatterns = [

    path(
        'courses/',
        CourseListAPIView.as_view(),
        name='course_list'
    ),

    path(
        'courses/<int:pk>/',
        CourseDetailAPIView.as_view(),
        name='course_detail'
    ),

    path(
        'bookings/',
        StudentBookingAPIView.as_view(),
        name='booking_list_create'
    ),

]
