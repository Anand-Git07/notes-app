from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


OPENAPI_SCHEMA = {
    "openapi": "3.0.0",
    "info": {
        "title": "Notes App API",
        "version": "1.0.0",
        "description": "A multi-user notes service with JWT authentication, note sharing, collaborative editing for shared users, pinning, search, attachment metadata, and soft-delete with trash/restore."
    },
    "servers": [{"url": "/"}],
    "components": {
        "securitySchemes": {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT"
            }
        },
        "schemas": {
            "Note": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                    "is_pinned": {"type": "boolean"},
                    "is_shared": {"type": "boolean"},
                    "owner_email": {"type": "string"},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"}
                }
            },
            "NoteAttachment": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "note_id": {"type": "string"},
                    "filename": {"type": "string"},
                    "size": {"type": "integer", "minimum": 0},
                    "url": {"type": "string", "format": "uri"},
                    "created_at": {"type": "string", "format": "date-time"}
                }
            },
            "Error": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"}
                }
            }
        }
    },
    "paths": {
        "/register": {
            "post": {
                "summary": "Register a new user",
                "tags": ["Auth"],
                "security": [],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["email", "password"],
                                "properties": {
                                    "email": {"type": "string", "format": "email"},
                                    "password": {"type": "string", "minLength": 8}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "201": {"description": "User created successfully"},
                    "400": {"description": "Validation error", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}}
                }
            }
        },
        "/login": {
            "post": {
                "summary": "Authenticate user and get JWT token",
                "tags": ["Auth"],
                "security": [],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["email", "password"],
                                "properties": {
                                    "email": {"type": "string"},
                                    "password": {"type": "string"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Login successful",
                        "content": {"application/json": {"schema": {"type": "object", "properties": {"access_token": {"type": "string"}}}}}
                    },
                    "401": {"description": "Invalid credentials"}
                }
            }
        },
        "/notes": {
            "get": {
                "summary": "Get all notes for authenticated user (owned + shared)",
                "description": "Returns a plain array by default. When page or page_size is provided, returns a paginated object with count, next, previous, and results.",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {"name": "page", "in": "query", "schema": {"type": "integer"}, "description": "Page number"},
                    {"name": "page_size", "in": "query", "schema": {"type": "integer"}, "description": "Results per page (max 100)"},
                    {"name": "pinned", "in": "query", "schema": {"type": "boolean"}, "description": "Filter by pinned status"}
                ],
                "responses": {
                    "200": {
                        "description": "List of notes",
                        "content": {"application/json": {"schema": {"type": "array", "items": {"$ref": "#/components/schemas/Note"}}}}
                    }
                }
            },
            "post": {
                "summary": "Create a new note",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["title", "content"],
                                "properties": {
                                    "title": {"type": "string"},
                                    "content": {"type": "string"},
                                    "is_pinned": {"type": "boolean", "default": False}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "201": {"description": "Note created", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Note"}}}}
                }
            }
        },
        "/notes/{id}": {
            "get": {
                "summary": "Get a specific note by ID",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {
                    "200": {"description": "Note data", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Note"}}}},
                    "403": {"description": "Access denied"},
                    "404": {"description": "Note not found"}
                }
            },
            "put": {
                "summary": "Update a note — owner or collaborators (shared users)",
                "description": "Beyond base spec: shared users can also edit, enabling async collaboration.",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "title": {"type": "string"},
                                    "content": {"type": "string"},
                                    "is_pinned": {"type": "boolean"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {"description": "Note updated by owner or shared collaborator", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Note"}}}},
                    "400": {"description": "Validation error", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    "403": {"description": "Access denied"},
                    "404": {"description": "Note not found or not shared with this user"}
                }
            },
            "delete": {
                "summary": "Soft-delete a note (moves to trash)",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {
                    "204": {"description": "Note moved to trash"},
                    "403": {"description": "Only the owner can delete"},
                    "404": {"description": "Note not found"}
                }
            }
        },
        "/notes/{id}/attachments": {
            "get": {
                "summary": "List attachment metadata for a note",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {
                    "200": {
                        "description": "List of attachment metadata",
                        "content": {"application/json": {"schema": {"type": "array", "items": {"$ref": "#/components/schemas/NoteAttachment"}}}}
                    },
                    "404": {"description": "Note not found"}
                }
            },
            "post": {
                "summary": "Create attachment metadata for a note",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["filename", "size", "url"],
                                "properties": {
                                    "filename": {"type": "string"},
                                    "size": {"type": "integer", "minimum": 0},
                                    "url": {"type": "string", "format": "uri"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "201": {"description": "Attachment metadata created", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/NoteAttachment"}}}},
                    "400": {"description": "Validation error"},
                    "403": {"description": "Only owner can add attachments"},
                    "404": {"description": "Note not found"}
                }
            }
        },
        "/notes/{id}/share": {
            "post": {
                "summary": "Share a note with another user",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["share_with_email"],
                                "properties": {"share_with_email": {"type": "string", "format": "email"}}
                            }
                        }
                    }
                },
                "responses": {
                    "200": {"description": "Note shared successfully"},
                    "400": {"description": "Cannot share with yourself or already shared"},
                    "403": {"description": "Only owner can share"},
                    "404": {"description": "Note or user not found"}
                }
            }
        },
        "/notes/{id}/pin": {
            "post": {
                "summary": "Toggle pin status of a note",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {
                    "200": {"description": "Pin toggled"},
                    "403": {"description": "Only owner can pin"}
                }
            }
        },
        "/notes/{id}/restore": {
            "post": {
                "summary": "Restore a soft-deleted note from trash",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                "responses": {
                    "200": {"description": "Note restored"},
                    "404": {"description": "Note not found in trash"}
                }
            }
        },
        "/trash": {
            "get": {
                "summary": "Get all soft-deleted notes for authenticated user",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {"description": "List of trashed notes"}
                }
            }
        },
        "/search": {
            "get": {
                "summary": "Full-text search across note title and content",
                "tags": ["Notes"],
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {"name": "q", "in": "query", "required": True, "schema": {"type": "string"}, "description": "Search keyword"}
                ],
                "responses": {
                    "200": {"description": "Matching notes"},
                    "400": {"description": "Missing query parameter"}
                }
            }
        },
        "/about": {
            "get": {
                "summary": "About the developer and features",
                "tags": ["Meta"],
                "security": [],
                "responses": {
                    "200": {"description": "Developer info and feature descriptions"}
                }
            }
        },
        "/openapi.json": {
            "get": {
                "summary": "OpenAPI schema",
                "tags": ["Meta"],
                "security": [],
                "responses": {
                    "200": {"description": "This schema"}
                }
            }
        }
    }
}


@api_view(['GET'])
@permission_classes([AllowAny])
def openapi_schema(request):
    return Response(OPENAPI_SCHEMA)
