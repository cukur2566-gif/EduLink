from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from rest_framework.authtoken.views import obtain_auth_token


urlpatterns = [
   path('', RedirectView.as_view(
    pattern_name='courses:course_list',
    permanent=False
), name='home'),


    path('admin/', admin.site.urls),

    path('accounts/', include('accounts.urls')),
    
    path('courses/', include('courses.urls')),

    path('tutors/', include('tutoring.urls')),

    path('api/', include('api.urls')),
    path(
        'api/auth/token/',
        obtain_auth_token,
        name='api_token_auth'
    ),

    path('notifications/', include('notifications.urls')),
    path('chat/', include('chat.urls')),

]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )