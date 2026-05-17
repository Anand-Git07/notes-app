# Notes App — Backend API

A production-ready multi-user notes service built with Django + Django REST Framework + PostgreSQL.

## Features

| Feature | Description |
|---|---|
| **JWT Auth** | Stateless authentication with 24h access tokens |
| **Full CRUD** | Create, read, update, delete notes |
| **Note Sharing** | Share any note with any registered user by email |
| **Note Pinning** ⭐ | Pin important notes — they always sort to the top |
| **Soft Delete / Trash** ⭐ | Deleted notes go to trash and can be restored within 30 days |
| **Full-Text Search** ⭐ | Search across title + content with `GET /search?q=keyword` |
| **Attachment Metadata** ⭐ | Store and list filename, size, and URL metadata for note attachments |
| **Pagination** | `GET /notes` supports `?page=` and `?page_size=` |
| **OpenAPI Docs** | Machine-readable schema at `GET /openapi.json` |
| **Dockerized** | `docker-compose up` for instant local dev environment |

---

## Tech Stack

- **Python 3.11** + **Django 4.2**
- **Django REST Framework 3.15**
- **djangorestframework-simplejwt** — JWT tokens
- **PostgreSQL** (via psycopg2) — production database
- **Gunicorn** — WSGI server
- **WhiteNoise** — static file serving
- **docker-compose** — local development

---

## Local Setup

### Option A — Docker (recommended)

```bash
git clone <your-repo-url>
cd notes_app
docker-compose up --build
```

API available at `http://localhost:8000`

---

### Option B — Manual

**1. Clone and create virtualenv**
```bash
git clone <your-repo-url>
cd notes_app
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure environment**
```bash
cp .env.example .env
# Edit .env with your values
```

**4. Run migrations**
```bash
python manage.py migrate
```

**5. Start the server**
```bash
python manage.py runserver
```

API available at `http://localhost:8000`

---

## Deployment on Render.com (Free Tier)

1. Push your code to GitHub.

2. Go to [render.com](https://render.com) → **New Web Service** → connect your repo.

3. Set the following:
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput`
   - **Start Command:** `gunicorn notes_app.wsgi:application --bind 0.0.0.0:$PORT`

4. Add a **PostgreSQL** database on Render (free tier). Copy the **Internal Database URL**.

5. Set environment variables in Render:
   ```
   SECRET_KEY       = <generate a strong random key>
   DEBUG            = False
   DATABASE_URL     = <your Render postgres internal URL>
   ALLOWED_HOSTS    = your-app-name.onrender.com
   ```

6. Deploy. The `Procfile`'s `release` step runs migrations automatically on every deploy.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Django secret key |
| `DEBUG` | No | `True` for local dev, `False` in prod |
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `ALLOWED_HOSTS` | Yes | Comma-separated list of allowed hostnames |

---

## API Reference

All authenticated endpoints require:
```
Authorization: Bearer <access_token>
```

### Auth

#### `POST /register`
Register a new user.
```json
// Request
{ "email": "alice@example.com", "password": "MyPassword1!" }

// Response 201
{ "message": "User registered successfully." }

// Response 400
{ "message": "A user with this email already exists." }
```

#### `POST /login`
Authenticate and receive a JWT token.
```json
// Request
{ "email": "alice@example.com", "password": "MyPassword1!" }

// Response 200
{ "access_token": "eyJ..." }

// Response 401
{ "message": "Invalid email or password" }
```

---

### Notes

#### `GET /notes`
Get all notes (owned + shared with you). Pinned notes appear first.

Query params:
- `?page=1&page_size=20` — return a paginated object instead of the default list
- `?pinned=true` — filter pinned only

```json
// Response 200
[
  {
    "id": "uuid",
    "title": "Shopping List",
    "content": "Milk, eggs, bread",
    "is_pinned": true,
    "is_shared": false,
    "owner_email": "alice@example.com",
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-01T10:00:00Z"
  }
]
```

#### `POST /notes`
Create a new note.
```json
// Request
{ "title": "My Note", "content": "Some content", "is_pinned": false }

// Response 201 — full note object
```

#### `GET /notes/{id}`
Get a specific note. Accessible by owner OR anyone the note is shared with.

#### `PUT /notes/{id}`
Update a note. Accessible by the owner and users the note is shared with. All fields are optional (partial update supported).
```json
// Request
{ "title": "Updated title", "content": "Updated content" }
```

#### `DELETE /notes/{id}`
Soft-delete a note (moves to trash). **Owner only.** Returns `204 No Content`.

---

### Attachments

Attachment metadata can be stored against any note via `POST /notes/{id}/attachments`. This stores filename, size in bytes, and a URL — designed to be extensible for real file upload workflows without requiring upload infrastructure at this stage.

#### `POST /notes/{id}/attachments`
Store attachment metadata for a note. **Owner only.** This does not upload a file; it stores metadata for a file hosted elsewhere.
```json
// Request
{ "filename": "brief.pdf", "size": 2048, "url": "https://example.com/files/brief.pdf" }

// Response 201
{
  "id": 1,
  "note_id": "uuid",
  "filename": "brief.pdf",
  "size": 2048,
  "url": "https://example.com/files/brief.pdf",
  "created_at": "2024-01-01T10:00:00Z"
}
```

#### `GET /notes/{id}/attachments`
List attachment metadata for a note. Accessible by the owner and users the note is shared with.
```json
// Response 200
[
  {
    "id": 1,
    "note_id": "uuid",
    "filename": "brief.pdf",
    "size": 2048,
    "url": "https://example.com/files/brief.pdf",
    "created_at": "2024-01-01T10:00:00Z"
  }
]
```

---

### Sharing

#### `POST /notes/{id}/share`
Share a note with another registered user. **Owner only.**
```json
// Request
{ "share_with_email": "bob@example.com" }

// Response 200
{ "message": "Note successfully shared with bob@example.com." }

// Errors handled:
// - 400 if sharing with yourself
// - 400 if already shared with this user
// - 404 if target user doesn't exist
// - 403 if you're not the owner
```

---

### Custom Features

#### `POST /notes/{id}/pin`
Toggle pin on a note. **Owner only.** Pinned notes sort to the top of `GET /notes`.
```json
// Response 200
{ "message": "Note pinned successfully.", "is_pinned": true }
```

#### `GET /trash`
List all your soft-deleted notes.

#### `POST /notes/{id}/restore`
Restore a note from trash. **Owner only.**
```json
// Response 200
{ "message": "Note restored successfully.", "note": { ...note object } }
```

#### `GET /search?q=keyword`
Full-text search across title and content of your accessible notes.
```json
// Response 200
{
  "query": "shopping",
  "count": 1,
  "results": [ ...note objects ]
}
```

---

### Meta

#### `GET /openapi.json`
Returns the full OpenAPI 3.0 schema for all endpoints.

#### `GET /about`
Returns developer info and custom feature descriptions.

---

## Design Decisions

**Why soft delete instead of hard delete?**
Accidental deletion is one of the most frustrating things that can happen in a notes app. Soft delete (trash + restore) is how every real notes app (Google Keep, Apple Notes, Notion) handles this. It dramatically improves user trust with minimal implementation cost.

**Why note pinning?**
Pinning is the most common "power user" feature in notes apps. Without it, users have no way to surface important notes other than searching. It's a tiny model change (`is_pinned BooleanField`) but a significant UX improvement.

**Why full-text search?**
Notes apps become unusable as they grow without search. This is the single most used feature in any notes app after creation. Implemented with `icontains` across title and content — works on both SQLite and PostgreSQL without additional setup.

**Why UUID primary keys?**
Sequential integer IDs expose enumeration vulnerabilities — any user can try `GET /notes/1`, `GET /notes/2`, etc. UUIDs prevent that entirely and are better for distributed systems.

**Why custom User model from the start?**
Django's docs explicitly recommend this. Switching from the default User model mid-project requires destructive migrations. Starting with a custom model (email as username) avoids that pain entirely.

**Why the NoteShare junction table instead of a simple M2M?**
A plain M2M gives you no metadata. The junction table records *who* shared the note and *when*, which is useful for audit trails, future "unshare" features, and debugging access issues.
