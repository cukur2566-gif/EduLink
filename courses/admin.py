from django.contrib import admin

from .models import Category, Course, Lesson, Enrollment


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = ('id', 'name')

    search_fields = ('name', 'description')

    ordering = ('name',)


class LessonInline(admin.TabularInline):

    model = Lesson

    extra = 0

    fields = (
        'title',
        'content',
        'video_url',
        'order',
    )

    ordering = ('order',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'tutor',
        'category',
        'level',
        'price',
        'is_published',
        'created_at',
    )

    list_filter = (
        'category',
        'level',
        'is_published',
        'created_at',
    )

    search_fields = (
        'title',
        'description',
        'tutor__username',
    )

    list_select_related = ('tutor', 'category')

    readonly_fields = ('created_at', 'updated_at')

    inlines = [LessonInline]

    list_per_page = 20


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'course',
        'order',
        'created_at',
    )

    list_filter = ('course',)

    search_fields = (
        'title',
        'course__title',
    )

    list_select_related = ('course',)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'progress_percentage',
        'enrolled_at',
    )

    list_filter = (
        'course',
        'enrolled_at',
    )

    search_fields = (
        'student__username',
        'course__title',
    )

    list_select_related = ('student', 'course')

    readonly_fields = (
        'student',
        'course',
        'completed_lessons',
        'enrolled_at',
        'progress_percentage',
    )

    @admin.display(description='Progress')
    def progress_percentage(self, obj):
        return f'{obj.progress}%'

    def has_add_permission(self, request):
        return False