from datetime import timedelta

from django.utils import timezone

from .models import Profile


class LastActivityMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if request.user.is_authenticated:

            now = timezone.now()

            profile = getattr(
                request.user, 'profile', None
            )

            if profile is not None:

                if (
                    profile.last_activity is None
                    or profile.last_activity
                    <= now - timedelta(minutes=5)
                ):

                    Profile.objects.filter(
                        pk=profile.pk
                    ).update(last_activity=now)

        response = self.get_response(request)

        return response