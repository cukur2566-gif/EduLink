
from django.shortcuts import get_object_or_404

from courses.models import Course


class FavoritesService:

    SESSION_KEY = 'favorite_courses'

    @classmethod
    def get_ids(cls, request):

        return list(
            request.session.get(cls.SESSION_KEY, [])
        )

    @classmethod
    def get_available_courses(cls):

        return Course.objects.filter(
            is_published=True,
            tutor__profile__role='tutor',
            tutor__profile__is_approved=True
        )

    @classmethod
    def add(cls, request, course_id):

        course = get_object_or_404(
            cls.get_available_courses(),
            pk=course_id
        )

        favorites = cls.get_ids(request)

        if course.pk in favorites:
            return False

        favorites.append(course.pk)

        request.session[cls.SESSION_KEY] = favorites

        return True

    @classmethod
    def remove(cls, request, course_id):

        favorites = cls.get_ids(request)

        if course_id not in favorites:
            return False

        favorites.remove(course_id)

        request.session[cls.SESSION_KEY] = favorites

        return True

    @classmethod
    def contains(cls, request, course_id):

        return course_id in cls.get_ids(request)

    @classmethod
    def get_courses(cls, request):

        favorites = cls.get_ids(request)

        courses = (
            cls.get_available_courses()
            .filter(pk__in=favorites)
            .select_related(
                'category',
                'tutor',
                'tutor__profile'
            )
            .order_by('-created_at', '-id')
        )

        return courses

    @classmethod
    def count(cls, request):

        return cls.get_courses(request).count()
