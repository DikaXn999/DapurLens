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

**Response:** Returns an access token and user information when authentication succeeds.

Accounts with `is_active: false` are not allowed to log in.

**Error responses:**
- `401 Unauthorized`: Invalid credentials or suspended account.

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

### Food Management Endpoints

The following endpoints require authentication and the `KREATOR` or `ADMIN` role:

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/foods` | Create food data |
| `PATCH` | `/api/foods/{slug}` | Update food data |
| `DELETE` | `/api/foods/{slug}` | Delete food data |

Users with the `PENGGUNA` role cannot access these management operations.

**Authorization error responses:**
- `401 Unauthorized`: Missing, invalid, expired, or suspended-account token.
- `403 Forbidden`: Authenticated user does not have the required role.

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
