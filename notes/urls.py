from django.urls import path
from .views import (
    NotesListCreateView,
    NoteDetailView,
    NoteAttachmentsView,
    ShareNoteView,
    PinNoteView,
    TrashView,
    RestoreNoteView,
    SearchNotesView,
)

urlpatterns = [
    path('notes', NotesListCreateView.as_view()),
    path('notes/<uuid:pk>', NoteDetailView.as_view()),
    path('notes/<uuid:pk>/attachments', NoteAttachmentsView.as_view()),
    path('notes/<uuid:pk>/share', ShareNoteView.as_view()),
    path('notes/<uuid:pk>/pin', PinNoteView.as_view()),
    path('notes/<uuid:pk>/restore', RestoreNoteView.as_view()),
    path('trash', TrashView.as_view()),
    path('search', SearchNotesView.as_view()),
]
