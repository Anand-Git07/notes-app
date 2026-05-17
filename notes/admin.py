from django.contrib import admin
from .models import Note, NoteShare, NoteAttachment


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'is_pinned', 'is_deleted', 'created_at', 'updated_at')
    list_filter = ('is_pinned', 'is_deleted')
    search_fields = ('title', 'content', 'owner__email')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(NoteShare)
class NoteShareAdmin(admin.ModelAdmin):
    list_display = ('note', 'shared_with', 'shared_by', 'shared_at')
    search_fields = ('note__title', 'shared_with__email')


@admin.register(NoteAttachment)
class NoteAttachmentAdmin(admin.ModelAdmin):
    list_display = ('filename', 'note', 'size', 'url', 'created_at')
    search_fields = ('filename', 'url', 'note__title')
    readonly_fields = ('created_at',)
