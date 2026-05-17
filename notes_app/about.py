from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def about_view(request):
    features = {
        "Full-Text Search": (
            "GET /search?q=keyword searches across note title and content for the "
            "authenticated user. Chosen because notes apps become useless without search "
            "once you have more than a handful of notes — it's table-stakes functionality."
        ),
        "Soft Delete with Trash": (
            "Deleted notes are moved to a trash state and can be recovered via "
            "POST /notes/{id}/restore within 30 days before permanent deletion. "
            "Chosen because accidental deletion is a real pain point and recovery "
            "dramatically improves user trust in the product."
        ),
        "Attachment Metadata": (
            "POST /notes/{id}/attachments stores filename, size, and URL metadata, "
            "while GET /notes/{id}/attachments lists attachment metadata for accessible notes. "
            "Chosen because it makes the API extensible for real file workflows without "
            "requiring upload infrastructure yet."
        ),
        "Collaborative Editing": (
            "Shared users can view AND edit notes, not just read them. "
            "The base spec only requires shared users to view via GET /notes/{id}. "
            "I extended this intentionally — real collaboration means being able to contribute, "
            "not just consume. Owner always controls access via the share endpoint."
        ),
    }

    return Response({
        "name": "Anand Raj",
        "email": "anandrajsingh1432@gmail.com",
        "my_features": features,
    })
