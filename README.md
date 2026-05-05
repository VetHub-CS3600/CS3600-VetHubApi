# VetHubApi
This is the API for the project VetHub and will house the Python backend


## To run

### Create a virtual environment
python -m venv venv

### Activate the virtual environment
source venv/bin/activate

### Install dependencies
pip install -r requirements.txt

### To run the server
uvicorn main:app --reload

### When done
deactivate

---

## API Reference

**Base URL:** `http://localhost:8000`
**CORS Origin:** `http://localhost:5173`

### Authentication

Tokens are returned on login/register and must be sent in the `Authorization` header for protected endpoints:

```
Authorization: Bearer <token>
```

Tokens expire after **60 minutes**.

---

### Auth Endpoints

#### `POST /register`
Create a new account.

**Body (JSON):**
| Field | Type | Description |
|-------|------|-------------|
| `username` | string | Desired username |
| `password` | string | Password (will be hashed) |
| `first_name` | string | First name |
| `last_name` | string | Last name |
| `email` | string | Email address |

**Response:**
```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

---

#### `POST /login`
Log in to an existing account.

**Body (JSON):**
| Field | Type | Description |
|-------|------|-------------|
| `username` | string | Username |
| `password` | string | Password |

**Response:**
```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

**Errors:** `401` invalid credentials, `404` user not found

---

### Veteran Profile Endpoints

#### `GET /veteran` 🔒
Get the authenticated veteran's profile.

**Response:**
```json
{
  "id": 1,
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "username": "string"
}
```

---

#### `GET /services` 🔒
Get all military service records for the authenticated veteran.

**Response:**
```json
[
  {
    "id": 1,
    "branch": "string",
    "year_start": 2000,
    "year_end": 2004
  }
]
```

---

#### `POST /services` 🔒
Add a military service record.

**Body (JSON):**
| Field | Type | Description |
|-------|------|-------------|
| `branch` | string | Military branch (e.g. "Army", "Navy") |
| `year_start` | integer | Year service started |
| `year_end` | integer | Year service ended |

**Response:**
```json
{ "message": "Service created successfully" }
```

---

#### `DELETE /services/{id}` 🔒
Delete a military service record by ID.

**Path Params:** `id` — integer ID of the service record

**Response:**
```json
{ "message": "Service deleted successfully" }
```

**Errors:** `404` service not found

---

### Events Endpoints

#### `GET /feed` 🔒
Get a feed of all recent events (up to 30, ordered by event date descending).

**Response:**
```json
{
  "data": [
    {
      "Id": 1,
      "Branch": "string",
      "Title": "string",
      "CreatedDate": "string",
      "EventDate": "string"
    }
  ],
  "user": { "id": 1 }
}
```

---

#### `GET /events` 🔒
Get events the authenticated veteran has joined or organized.

**Response:**
```json
{
  "data": [
    {
      "VeteranId": 1,
      "EventId": 1,
      "IsOrganizer": true,
      "Branch": "string",
      "Title": "string",
      "EventDate": "string"
    }
  ],
  "user": { "id": 1 }
}
```

---

#### `POST /events` 🔒
Create a new event (veteran becomes the organizer).

**Body (JSON):**
| Field | Type | Description |
|-------|------|-------------|
| `branch` | string | Military branch associated with the event |
| `title` | string | Event title |
| `created_date` | string | Date created |
| `event_date` | string | Date the event occurs |

**Response:**
```json
{
  "data": "Event created",
  "event": { "message": "Event created successfully" },
  "user": { "id": 1 }
}
```

---

#### `POST /events/{id}` 🔒
Join an existing event.

**Path Params:** `id` — integer ID of the event

**Response:**
```json
{
  "data": { "message": "Joined event successfully" },
  "user": { "id": 1 }
}
```

**Errors:** `404` event not found

---

#### `DELETE /events/{id}` 🔒
Delete an event (must be the organizer).

**Path Params:** `id` — integer ID of the event

**Response:**
```json
{
  "data": { "message": "Event deleted successfully" },
  "user": { "id": 1 }
}
```

---

#### `DELETE /events/{id}/leave` 🔒
Leave an event the veteran has joined.

**Path Params:** `id` — integer ID of the event

**Response:**
```json
{
  "data": { "message": "Left event successfully" },
  "user": { "id": 1 }
}
```

**Errors:** `404` veteran not found in event

---

### Account Endpoints

#### `POST /accounts` 🔒
Deactivate the authenticated veteran's account.

**Response:**
```json
{
  "data": { "message": "Account deactivated successfully" },
  "user": { "id": 1 }
}
```

---

> 🔒 = Requires `Authorization: Bearer <token>` header# CS3600-VetHubApi
