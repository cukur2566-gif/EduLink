from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from tutoring.models import AvailabilitySlot, Booking
from tutoring.services import BookingService



from rest_framework import serializers

from courses.models import Category, Course, Lesson


class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = (
            'id',
            'name',
        )
        read_only_fields = fields


class LessonSummarySerializer(serializers.ModelSerializer):

    class Meta:
        model = Lesson
        fields = (
            'id',
            'title',
            'order',
        )
        read_only_fields = fields


class CourseListSerializer(serializers.ModelSerializer):

    category = CategorySerializer(read_only=True)

    tutor_id = serializers.IntegerField(
        read_only=True
    )

    tutor_name = serializers.SerializerMethodField()

    lesson_count = serializers.IntegerField(
        read_only=True
    )

    class Meta:
        model = Course

        fields = (
            'id',
            'title',
            'description',
            'category',
            'tutor_id',
            'tutor_name',
            'level',
            'price',
            'image',
            'lesson_count',
            'created_at',
        )

        read_only_fields = fields

    def get_tutor_name(self, obj):

        return (
            obj.tutor.get_full_name()
            or obj.tutor.username
        )


class CourseDetailSerializer(CourseListSerializer):

    lessons = LessonSummarySerializer(
        many=True,
        read_only=True
    )

    class Meta(CourseListSerializer.Meta):

        fields = CourseListSerializer.Meta.fields + (
            'lessons',
            'updated_at',
        )

        read_only_fields = fields


# ==========================================
# Booking Serializers
# ==========================================


class AvailabilitySlotSerializer(serializers.ModelSerializer):

    tutor_id = serializers.IntegerField(
        read_only=True
    )

    tutor_name = serializers.SerializerMethodField()

    class Meta:

        model = AvailabilitySlot

        fields = (
            'id',
            'tutor_id',
            'tutor_name',
            'date',
            'start_time',
            'end_time',
        )

        read_only_fields = fields

    def get_tutor_name(self, obj):

        return (
            obj.tutor.get_full_name()
            or obj.tutor.username
        )


class BookingListSerializer(serializers.ModelSerializer):

    slot = AvailabilitySlotSerializer(
        read_only=True
    )

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta:

        model = Booking

        fields = (
            'id',
            'slot',
            'status',
            'status_display',
            'note',
            'created_at',
            'updated_at',
        )

        read_only_fields = fields


class BookingCreateSerializer(serializers.Serializer):

    slot_id = serializers.IntegerField(
        min_value=1
    )

    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=BookingService.MAX_NOTE_LENGTH,
        default='',
        trim_whitespace=True
    )

    def create(self, validated_data):

        request = self.context['request']

        try:

            return BookingService.create_booking(
                student=request.user,
                slot_id=validated_data['slot_id'],
                note=validated_data.get('note', '')
            )

        except DjangoValidationError as error:

            if hasattr(error, 'message_dict'):

                raise serializers.ValidationError(
                    error.message_dict
                ) from error

            raise serializers.ValidationError(
                error.messages
            ) from error

    def to_representation(self, instance):

        return BookingListSerializer(
            instance,
            context=self.context
        ).data
