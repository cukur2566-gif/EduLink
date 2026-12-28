from django.urls import path

from . import views


app_name = 'chat'


urlpatterns = [
    path('', views.chat_inbox, name='inbox'),
    path(
        'bookings/<int:booking_id>/',
        views.chat_thread,
        name='thread'
    ),
]
