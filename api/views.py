from tutoring.models import Booking

from .permissions import IsStudent

from .serializers import (
    BookingListSerializer,
    BookingCreateSerializer,
)

from django.db.models import Count

from rest_framework import generics
from rest_framework.permissions import AllowAny

from courses.models import Course

from .serializers import (
    CourseListSerializer,
    CourseDetailSerializer,
)


def public_courses_queryset():

    return (
        Course.objects.filter(
            is_published=True,
            tutor__profile__role='tutor',
            tutor__profile__is_approved=True
        )
        .select_related(
            'category',
            'tutor'
        )
        .annotate(
            lesson_count=Count('lessons')
        )
        .order_by(
            '-created_at',
            '-id'
        )
    )


class CourseListAPIView(generics.ListAPIView):

    serializer_class = CourseListSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):

        return public_courses_queryset()


class CourseDetailAPIView(generics.RetrieveAPIView):

    serializer_class = CourseDetailSerializer

    permission_classes = [AllowAny]

    lookup_field = 'pk'

    def get_queryset(self):

        return (
            public_courses_queryset()
            .prefetch_related('lessons')
        )


# ==========================================
# Student Booking API
# ==========================================


class StudentBookingAPIView(generics.ListCreateAPIView):

    permission_classes = [IsStudent]

    def get_queryset(self):

        return (
            Booking.objects.filter(
                student=self.request.user
            )
            .select_related(
                'slot',
                'slot__tutor'
            )
            .order_by(
                '-created_at',
                '-id'
            )
        )

    def get_serializer_class(self):

        if self.request.method == 'POST':

            return BookingCreateSerializer

        return BookingListSerializer
