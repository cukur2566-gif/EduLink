from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'role',
        'is_approved',
        'specialization',
        'hourly_rate',
        'last_activity',
        'created_at',
    )

    list_filter = (
        'role',
        'is_approved',
        'created_at',
    )

    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'specialization',
    )

    readonly_fields = (
        'created_at',
        'last_activity',
    )

    list_select_related = ('user',)

    list_per_page = 20

    actions = [
        'approve_tutors',
        'unapprove_tutors',
    ]

    @admin.action(description='Approve selected tutors')
    def approve_tutors(self, request, queryset):

        updated = queryset.filter(
            role=Profile.Role.TUTOR,
            is_approved=False
        ).update(is_approved=True)

        self.message_user(
            request,
            f'{updated} tutor(s) approved successfully.'
        )

    @admin.action(description='Unapprove selected tutors')
    def unapprove_tutors(self, request, queryset):

        updated = queryset.filter(
            role=Profile.Role.TUTOR,
            is_approved=True
        ).update(is_approved=False)

        self.message_user(
            request,
            f'{updated} tutor(s) unapproved successfully.'
        )


admin.site.site_header = 'EduLink Administration'
admin.site.site_title = 'EduLink Admin'
admin.site.index_title = 'EduLink Management Dashboard'