from django.utils import timezone
from django.db.models import Q
from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .models import Note, NoteShare
from .serializers import (
    NoteSerializer,
    NoteCreateSerializer,
    NoteUpdateSerializer,
    ShareNoteSerializer,
    NoteAttachmentSerializer,
)
from .pagination import NotesPagination

User = get_user_model()


def get_accessible_note(note_id, user, owner_only=False):
    """
    Returns a note if the user can access it.
    If owner_only=True, only the owner gets access (for delete/share/pin).
    Returns (note, error_response) tuple.
    """
    try:
        note = Note.objects.get(pk=note_id, is_deleted=False)
    except Note.DoesNotExist:
        return None, Response({'message': 'Note not found.'}, status=status.HTTP_404_NOT_FOUND)

    if owner_only:
        if note.owner != user:
            return None, Response(
                {'message': 'You do not have permission to perform this action. Only the note owner can do this.'},
                status=status.HTTP_403_FORBIDDEN
            )
    else:
        # Owner OR shared-with user
        is_owner = note.owner == user
        is_shared_with = note.shared_with.filter(pk=user.pk).exists()
        if not is_owner and not is_shared_with:
            return None, Response({'message': 'Note not found.'}, status=status.HTTP_404_NOT_FOUND)

    return note, None


class NotesListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Returns all notes owned by or shared with the authenticated user.
        Pinned notes always appear first.
        Supports optional pagination with ?page= or ?page_size= and optional ?pinned=true/false filter.
        """
        owned = Note.objects.filter(owner=request.user, is_deleted=False)
        shared = Note.objects.filter(shared_with=request.user, is_deleted=False)
        notes = (owned | shared).distinct()

        # Filter by pinned if requested
        pinned_filter = request.query_params.get('pinned')
        if pinned_filter is not None:
            if pinned_filter.lower() == 'true':
                notes = notes.filter(is_pinned=True)
            elif pinned_filter.lower() == 'false':
                notes = notes.filter(is_pinned=False)

        notes = notes.order_by('-is_pinned', '-updated_at')

        # Keep the assignment's default response shape as a plain list.
        # Use paginated shape only when pagination is explicitly requested.
        if 'page' in request.query_params or 'page_size' in request.query_params:
            paginator = NotesPagination()
            page = paginator.paginate_queryset(notes, request)
            if page is not None:
                serializer = NoteSerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)

        serializer = NoteSerializer(notes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        """Create a new note."""
        serializer = NoteCreateSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            errors = serializer.errors
            first_key = next(iter(errors))
            first_msg = errors[first_key][0] if isinstance(errors[first_key], list) else errors[first_key]
            return Response({'message': str(first_msg)}, status=status.HTTP_400_BAD_REQUEST)

        note = serializer.save()
        return Response(NoteSerializer(note).data, status=status.HTTP_201_CREATED)


class NoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """Get a specific note. Accessible by owner OR anyone the note is shared with."""
        note, error = get_accessible_note(pk, request.user, owner_only=False)
        if error:
            return error
        return Response(NoteSerializer(note).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        """Update a note. Accessible by owner OR anyone the note is shared with."""
        note, error = get_accessible_note(pk, request.user, owner_only=False)
        if error:
            return error

        serializer = NoteUpdateSerializer(note, data=request.data, partial=True)
        if not serializer.is_valid():
            errors = serializer.errors
            first_key = next(iter(errors))
            first_msg = errors[first_key][0] if isinstance(errors[first_key], list) else errors[first_key]
            return Response({'message': str(first_msg)}, status=status.HTTP_400_BAD_REQUEST)

        note = serializer.save()
        return Response(NoteSerializer(note).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        """
        Soft-delete a note (moves to trash). Only the owner can delete.
        The note can be restored within 30 days via POST /notes/{id}/restore.
        """
        note, error = get_accessible_note(pk, request.user, owner_only=True)
        if error:
            return error

        note.is_deleted = True
        note.deleted_at = timezone.now()
        note.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ShareNoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        """Share a note with another registered user. Only the owner can share."""
        note, error = get_accessible_note(pk, request.user, owner_only=True)
        if error:
            return error

        serializer = ShareNoteSerializer(data=request.data)
        if not serializer.is_valid():
            errors = serializer.errors
            first_key = next(iter(errors))
            first_msg = errors[first_key][0] if isinstance(errors[first_key], list) else errors[first_key]
            return Response({'message': str(first_msg)}, status=status.HTTP_400_BAD_REQUEST)

        share_email = serializer.validated_data['share_with_email']

        # Cannot share with yourself
        if share_email == request.user.email:
            return Response(
                {'message': 'You cannot share a note with yourself.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Target user must exist
        try:
            target_user = User.objects.get(email=share_email)
        except User.DoesNotExist:
            return Response(
                {'message': f'No user found with email {share_email}.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if already shared
        if NoteShare.objects.filter(note=note, shared_with=target_user).exists():
            return Response(
                {'message': f'Note is already shared with {share_email}.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        NoteShare.objects.create(
            note=note,
            shared_with=target_user,
            shared_by=request.user
        )

        return Response(
            {'message': f'Note successfully shared with {share_email}.'},
            status=status.HTTP_200_OK
        )


class NoteAttachmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        """List attachment metadata for a note. Accessible by owner OR anyone the note is shared with."""
        note, error = get_accessible_note(pk, request.user, owner_only=False)
        if error:
            return error

        serializer = NoteAttachmentSerializer(note.attachments.all(), many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, pk):
        """Create attachment metadata for a note. Only the owner can add attachments."""
        note, error = get_accessible_note(pk, request.user, owner_only=True)
        if error:
            return error

        serializer = NoteAttachmentSerializer(data=request.data, context={'note': note})
        if not serializer.is_valid():
            errors = serializer.errors
            first_key = next(iter(errors))
            first_msg = errors[first_key][0] if isinstance(errors[first_key], list) else errors[first_key]
            return Response({'message': str(first_msg)}, status=status.HTTP_400_BAD_REQUEST)

        attachment = serializer.save()
        return Response(NoteAttachmentSerializer(attachment).data, status=status.HTTP_201_CREATED)


class PinNoteView(APIView):
    """
    Toggle pin on a note. Pinned notes appear at the top of GET /notes.
    Only the owner can pin/unpin.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        note, error = get_accessible_note(pk, request.user, owner_only=True)
        if error:
            return error

        note.is_pinned = not note.is_pinned
        note.save()

        action = 'pinned' if note.is_pinned else 'unpinned'
        return Response(
            {'message': f'Note {action} successfully.', 'is_pinned': note.is_pinned},
            status=status.HTTP_200_OK
        )


class TrashView(APIView):
    """
    List all soft-deleted notes owned by the authenticated user.
    Notes can be restored via POST /notes/{id}/restore.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notes = Note.objects.filter(owner=request.user, is_deleted=True).order_by('-deleted_at')
        serializer = NoteSerializer(notes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class RestoreNoteView(APIView):
    """
    Restore a soft-deleted note from trash. Only the owner can restore.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            note = Note.objects.get(pk=pk, owner=request.user, is_deleted=True)
        except Note.DoesNotExist:
            return Response(
                {'message': 'Note not found in trash.'},
                status=status.HTTP_404_NOT_FOUND
            )

        note.is_deleted = False
        note.deleted_at = None
        note.save()

        return Response(
            {'message': 'Note restored successfully.', 'note': NoteSerializer(note).data},
            status=status.HTTP_200_OK
        )


class SearchNotesView(APIView):
    """
    Full-text search across title and content for notes owned by or shared with the user.
    Usage: GET /search?q=keyword
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response(
                {'message': 'Search query parameter "q" is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(query) < 2:
            return Response(
                {'message': 'Search query must be at least 2 characters.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        owned = Note.objects.filter(owner=request.user, is_deleted=False)
        shared = Note.objects.filter(shared_with=request.user, is_deleted=False)
        all_notes = (owned | shared).distinct()

        results = all_notes.filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        ).order_by('-is_pinned', '-updated_at')

        serializer = NoteSerializer(results, many=True)
        return Response({
            'query': query,
            'count': results.count(),
            'results': serializer.data
        }, status=status.HTTP_200_OK)
