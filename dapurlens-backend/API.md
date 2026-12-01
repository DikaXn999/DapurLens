
# DapurLens API Documentation

## Authentication

All authentication endpoints use the `/api/auth` prefix.

### POST /api/auth/register

Register a new user.

**Request body:**
```json
{
  "email": "user@example.com",
  "name": "Example User",
  "password": "your-password"
}
```

**Response:** Returns an access token and user information.

New users receive the default role `PENGGUNA` and are active (`is_active: true`).

### POST /api/auth/login

Authenticate an existing user.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response:**
```json
{
  "access_token": "<jwt-token>",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "Example User",
    "role": "PENGGUNA",
    "is_active": true
  }
}
```

### GET /api/auth/me

Get the currently authenticated user's information.

**Authentication:** Bearer token required.

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "name": "Example User",
  "role": "PENGGUNA",
  "is_active": true
}
```

A token belonging to a suspended account is rejected with `401 Unauthorized`, even if the token has not expired.

## User Roles and Permissions

DapurLens uses three user roles:

| Role | Permissions |
|---|---|
| `PENGGUNA` | Access user features and food recognition |
| `KREATOR` | Create, update, and delete food data |
| `ADMIN` | Create, update, and delete food data |


### Food Endpoints

#### GET /api/foods

Get all food recipes.

**Optional query parameters:**
- `tag`: Filter recipes by tag.
- `q`: Search recipes by name or region.

#### GET /api/foods/{slug}

Get a recipe by its unique slug.

**Example:**
```http
GET /api/foods/nasi-goreng
```

Returns `404 Not Found` if the recipe does not exist.

### Food Management Endpoints

The following endpoints require authentication and the `KREATOR` or `ADMIN` role.

#### POST /api/foods

Create a new food recipe.

**Request body:**
```json
{
  "name": "Nasi Goreng",
  "region": "Indonesia",
  "tags": ["daerah"],
  "emoji": "🍚",
  "description": "Nasi goreng khas Indonesia",
  "gradientFrom": "#ffffff",
  "gradientTo": "#eeeeee",
  "ingredients": ["Nasi", "Telur"],
  "steps": ["Siapkan bahan", "Masak nasi goreng"]
}
```

**Slug generation:**

- The client does not need to provide a slug.
- The backend automatically generates a slug from the recipe name.
- Slugs are converted to lowercase and use hyphens.
- If a slug already exists, the backend adds a numeric suffix to ensure uniqueness.

**Example response:**
```json
{
  "slug": "nasi-goreng",
  "name": "Nasi Goreng",
  "region": "Indonesia",
  "tags": ["daerah"],
  "emoji": "🍚",
  "description": "Nasi goreng khas Indonesia",
  "gradientFrom": "#ffffff",
  "gradientTo": "#eeeeee",
  "ingredients": ["Nasi", "Telur"],
  "steps": ["Siapkan bahan", "Masak nasi goreng"]
}
```

**Status:** `201 Created`

#### PATCH /api/foods/{slug}

Update an existing recipe using its slug.

Only the fields included in the request body are updated.

#### DELETE /api/foods/{slug}

Delete an existing recipe using its slug.

**Status:** `204 No Content`

### Authorization

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/foods` | List recipes |
| `GET` | `/api/foods/{slug}` | Get recipe by slug |
| `POST` | `/api/foods` | Create recipe |
| `PATCH` | `/api/foods/{slug}` | Update recipe |
| `DELETE` | `/api/foods/{slug}` | Delete recipe |

Only `KREATOR` and `ADMIN` can create, update, and delete recipes.

**Authorization error responses:**
- `401 Unauthorized`: Missing, invalid, expired, or suspended-account token.
- `403 Forbidden`: Authenticated user does not have the required role.
- `404 Not Found`: Recipe with the specified slug does not exist.


### Bearer Token

Send the access token in the HTTP request header:

```http
Authorization: Bearer <jwt-token>
```

## User Fields

| Field | Type | Description |
|---|---|---|
| `id` | integer | Unique user ID |
| `email` | string | User email |
| `name` | string | User display name |
| `role` | string | User role: `PENGGUNA`, `KREATOR`, or `ADMIN` |
| `is_active` | boolean | Indicates whether the account is active |

**Default values:**
- `role`: `PENGGUNA`
- `is_active`: `true`

Passwords and hashed passwords are never included in user response objects.
