from django.contrib import admin

from .models import ChatMessage


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):

    list_display = (
        'booking',
        'sender',
        'body',
        'is_read',
        'created_at',
    )

    list_filter = ('is_read', 'created_at')

    search_fields = (
        'sender__username',
        'body',
        'booking__student__username',
        'booking__slot__tutor__username',
    )

    list_select_related = (
        'booking',
        'sender',
        'booking__student',
        'booking__slot',
        'booking__slot__tutor',
    )

    readonly_fields = ('created_at',)

    list_per_page = 25
