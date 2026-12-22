from django.contrib import admin

from .models import AvailabilitySlot, Booking, Review


class ReadOnlyAdmin(admin.ModelAdmin):

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(ReadOnlyAdmin):

    list_display = (
        'tutor',
        'date',
        'start_time',
        'end_time',
        'available',
    )

    list_filter = ('date',)

    search_fields = ('tutor__username',)

    list_select_related = ('tutor',)

    date_hierarchy = 'date'

    @admin.display(
        boolean=True,
        description='Available'
    )
    def available(self, obj):
        return obj.is_available


@admin.register(Booking)
class BookingAdmin(ReadOnlyAdmin):

    list_display = (
        'id',
        'student',
        'get_tutor',
        'slot',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'student__username',
        'slot__tutor__username',
    )

    list_select_related = (
        'student',
        'slot',
        'slot__tutor',
    )

    list_per_page = 20

    @admin.display(description='Tutor')
    def get_tutor(self, obj):
        return obj.slot.tutor.username


@admin.register(Review)
class ReviewAdmin(ReadOnlyAdmin):

    list_display = (
        'booking',
        'get_student',
        'get_tutor',
        'rating',
        'created_at',
    )

    list_filter = (
        'rating',
        'created_at',
    )

    search_fields = (
        'booking__student__username',
        'booking__slot__tutor__username',
        'comment',
    )

    list_select_related = (
        'booking',
        'booking__student',
        'booking__slot__tutor',
    )

    @admin.display(description='Student')
    def get_student(self, obj):
        return obj.booking.student.username

    @admin.display(description='Tutor')
    def get_tutor(self, obj):
        return obj.booking.slot.tutor.username