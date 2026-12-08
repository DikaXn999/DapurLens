
# DapurLens API Documentation

Dokumentasi endpoint backend DapurLens.

## Architecture

Backend menggunakan modular architecture dengan pembagian:

| Module | Responsibility |
|---|---|
| `users` | Registration, login, dan informasi pengguna |
| `recipes` | Pengelolaan data makanan |
| `media` | Validasi metadata dan pembacaan file gambar |
| `vision` | Pengenalan makanan menggunakan gambar |
| `gateway` | CORS, error handling, authentication, dan authorization |

Gateway menyediakan dependency autentikasi dan otorisasi yang digunakan oleh router setiap modul.

## Authentication

Semua endpoint autentikasi menggunakan prefix `/api/auth`.

### POST /api/auth/register

Mendaftarkan pengguna baru.

**Request body:**
```json
{
  "email": "user@example.com",
  "name": "Example User",
  "password": "your-password"
}
```

**Response:** `201 Created`

Mengembalikan access token dan informasi pengguna.

Pengguna baru mendapatkan role `PENGGUNA` dan status aktif (`is_active: true`).

### POST /api/auth/login

Melakukan autentikasi pengguna.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response:** `200 OK`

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

Akun yang ditangguhkan ditolak dengan HTTP `401 Unauthorized`.

### GET /api/auth/me

Mengambil informasi pengguna yang sedang login.

**Authentication:** Bearer token required.

**Response:** `200 OK`

```json
{
  "id": 1,
  "email": "user@example.com",
  "name": "Example User",
  "role": "PENGGUNA",
  "is_active": true
}
```

Token milik akun yang tidak aktif ditolak dengan HTTP `401 Unauthorized`.

### Bearer Token

Kirim access token melalui HTTP header:

```http
Authorization: Bearer <jwt-token>
```

## User Roles and Permissions

DapurLens menggunakan tiga role pengguna:

| Role | Permissions |
|---|---|
| `PENGGUNA` | Mengakses fitur pengguna dan pengenalan makanan |
| `KREATOR` | Membuat, memperbarui, dan menghapus data makanan |
| `ADMIN` | Membuat, memperbarui, dan menghapus data makanan |

Operasi pengelolaan makanan memerlukan autentikasi dan role `KREATOR` atau `ADMIN`. Pembaruan dan penghapusan resep hanya dapat dilakukan oleh pemilik resep atau `ADMIN`.

- `401 Unauthorized`: Token tidak tersedia, tidak valid, kedaluwarsa, atau akun ditangguhkan.
- `403 Forbidden`: Pengguna tidak memiliki role yang diperlukan, atau bukan pemilik resep (dan bukan `ADMIN`).

## Recipes / Food Endpoints

### GET /api/foods

Mengambil daftar resep makanan.

**Query parameters:**

| Parameter | Type | Description |
|---|---|---|
| `tag` | string, optional | Filter resep berdasarkan tag. Nilai `all` berarti tanpa filter. |
| `q` | string, optional | Mencari resep berdasarkan nama makanan atau daerah. Pencarian menggunakan pencocokan sebagian teks tanpa membedakan huruf besar dan kecil. |

Kedua parameter dapat digunakan secara bersamaan. Jika keduanya diberikan, resep harus memenuhi filter tag dan kata kunci pencarian.

**Examples:**

```http
GET /api/foods
GET /api/foods?tag=daerah
GET /api/foods?q=ayam
GET /api/foods?tag=daerah&q=ayam
```

### Food Endpoints

#### GET /api/foods

Get all food recipes.

**Optional query parameters:**
- `tag`: Filter recipes by tag.
- `q`: Search recipes by name or region.

All recipe responses include `ownerId` (integer, or `null` for recipes without an owner such as seed data).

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

**Ownership:**

- The recipe owner is taken from the authenticated user's token.
- Any `owner_id` or `ownerId` in the request body is ignored.

**Slug generation:**

- The client does not need to provide a slug. A slug sent in the request body is ignored.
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
  "steps": ["Siapkan bahan", "Masak nasi goreng"],
  "ownerId": 1
}
```

**Status:** `201 Created`

#### PATCH /api/foods/{slug}

Update an existing recipe using its slug.

Only the fields included in the request body are updated.

Only the recipe owner or an `ADMIN` can update the recipe. Recipes without an owner (seed data) can only be updated by an `ADMIN`.

Returns `403 Forbidden` if the user is neither the owner nor an `ADMIN`, and `404 Not Found` if the recipe does not exist.

#### DELETE /api/foods/{slug}

Delete an existing recipe using its slug.

Only the recipe owner or an `ADMIN` can delete the recipe. Recipes without an owner (seed data) can only be deleted by an `ADMIN`.

**Status:** `204 No Content`

Returns `403 Forbidden` if the user is neither the owner nor an `ADMIN`, and `404 Not Found` if the recipe does not exist.

### Authorization

**Query parameters:**

| Parameter | Type | Description |
|---|---|---|
| `tag` | string, optional | Filter berdasarkan tag. Nilai `all` tidak menerapkan filter |
| `q` | string, optional | Pencarian berdasarkan nama makanan atau daerah |

**Response:** `200 OK`

Mengembalikan array objek makanan.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/foods` | List recipes |
| `GET` | `/api/foods/{slug}` | Get recipe by slug |
| `POST` | `/api/foods` | Create recipe |
| `PATCH` | `/api/foods/{slug}` | Update recipe |
| `DELETE` | `/api/foods/{slug}` | Delete recipe |

Only `KREATOR` and `ADMIN` can create, update, and delete recipes. In addition, update and delete are limited to the recipe owner or an `ADMIN`.

**Authorization error responses:**
- `401 Unauthorized`: Missing, invalid, expired, or suspended-account token.
- `403 Forbidden`: Authenticated user does not have the required role, or is not the owner of the recipe (and is not an `ADMIN`).
- `404 Not Found`: Recipe with the specified slug does not exist.

### GET /api/foods/{slug}

Mengambil detail makanan berdasarkan slug.

**Response:** `200 OK`

Mengembalikan objek makanan.

**Error:** `404 Not Found` jika makanan tidak ditemukan.

### POST /api/foods

Membuat data makanan baru.

**Authentication:** Bearer token dengan role `KREATOR` atau `ADMIN`.

**Request body:**

```json
{
  "name": "Rendang",
  "region": "Sumatera Barat",
  "tags": ["daerah"],
  "emoji": "🍛",
  "description": "Masakan khas Sumatera Barat",
  "gradientFrom": "#7C2D12",
  "gradientTo": "#EA580C",
  "ingredients": ["Daging sapi", "Santan"],
  "steps": ["Siapkan bahan", "Masak hingga matang"]
}
```

**Response:** `201 Created`

Mengembalikan objek makanan yang berhasil dibuat.

Slug dibuat otomatis dari nama dan dibuat unik oleh service jika terjadi konflik. Field `slug` pada request body diabaikan.

Pemilik resep (`ownerId`) diambil dari token pengguna yang login. Nilai `owner_id` atau `ownerId` pada request body diabaikan.

### PATCH /api/foods/{slug}

Memperbarui data makanan berdasarkan slug.

**Authentication:** Bearer token dengan role `KREATOR` atau `ADMIN`.

**Request body:** Field yang ingin diperbarui dapat dikirim secara parsial.

**Response:** `200 OK`

Mengembalikan objek makanan setelah diperbarui.

Hanya pemilik resep atau `ADMIN` yang dapat memperbarui. Resep tanpa pemilik (data seed) hanya dapat diperbarui oleh `ADMIN`.

**Error:**

- `403 Forbidden`: Pengguna bukan pemilik resep dan bukan `ADMIN`.
- `404 Not Found`: Makanan tidak ditemukan.

### DELETE /api/foods/{slug}

Menghapus data makanan berdasarkan slug.

**Authentication:** Bearer token dengan role `KREATOR` atau `ADMIN`.

Hanya pemilik resep atau `ADMIN` yang dapat menghapus. Resep tanpa pemilik (data seed) hanya dapat dihapus oleh `ADMIN`.

**Response:** `204 No Content`

**Error:**

- `403 Forbidden`: Pengguna bukan pemilik resep dan bukan `ADMIN`.
- `404 Not Found`: Makanan tidak ditemukan.

### Food Object

| Field | Type |
|---|---|
| `slug` | string |
| `name` | string |
| `region` | string |
| `tags` | array of string |
| `emoji` | string |
| `description` | string |
| `gradientFrom` | string |
| `gradientTo` | string |
| `ingredients` | array of string |
| `steps` | array of string |
| `ownerId` | integer atau null |

Tag yang didukung: `viral`, `daerah`, dan `western`.


## Media / Image Storage

Foto disimpan melalui `StorageAdapter` dengan implementasi penyimpanan lokal.

**Format gambar yang didukung:**

- JPEG (`image/jpeg`)
- PNG (`image/png`)
- WebP (`image/webp`)

**Aturan validasi berkas:**

| Validation | Rule |
|---|---|
| Format file | Hanya JPEG, PNG, dan WebP |
| Ukuran maksimal | 5 MB (5 MiB / 5.242.880 bytes) |
| File kosong | Tidak diperbolehkan |

File dengan format yang tidak didukung, ukuran melebihi batas, atau file kosong akan ditolak dengan HTTP `400 Bad Request`.

### POST /api/images

Mengunggah foto untuk pengguna yang sudah login.

**Authentication:** Bearer Token

**Content-Type:** `multipart/form-data`

| Field | Type | Description |
|---|---|---|
| `image` | file | Foto yang akan diunggah |

**Validasi request:**

- Format file harus JPEG, PNG, atau WebP.
- Ukuran file maksimal 5 MB.
- File tidak boleh kosong.

**Response:** `201 Created`

| Field | Type | Description |
|---|---|---|
| `id` | integer | ID foto |
| `image_id` | integer | Sama dengan `id`; dipakai sebagai input `POST /api/food-detections` |
| `uploader_id` | integer | ID pemilik foto |
| `original_filename` | string atau null | Nama file asli |
| `content_type` | string | MIME type gambar |
| `created_at` | datetime | Waktu unggah |

`storage_key` tidak ditampilkan dalam response.

**Possible errors:**

- `400 Bad Request`: Format gambar tidak didukung, ukuran melebihi 5 MB, atau file kosong.
- `401 Unauthorized`: Pengguna belum login atau token tidak valid.
- `404 Not Found`: Foto tidak ditemukan atau bukan milik pengguna.

### GET /api/images/{image_id}

Mengambil file foto berdasarkan ID.

**Authentication:** Bearer Token

Foto hanya dapat diakses oleh pengguna yang mengunggahnya.

**Response:** `200 OK`

Mengembalikan data gambar sesuai MIME type aslinya.

**Possible errors:**

- `401 Unauthorized`: Pengguna belum login atau token tidak valid.
- `404 Not Found`: Foto tidak ditemukan atau bukan milik pengguna.

## Vision / Food Recognition

### POST /api/vision/recognize

Mengenali makanan berdasarkan gambar yang diunggah.

**Content-Type:** `multipart/form-data`

**Request field:**

| Field | Type | Description |
|---|---|---|
| `image` | file | Gambar makanan yang akan dikenali |

Endpoint dapat digunakan oleh pengguna yang login maupun guest.


**Validasi berkas:**

Endpoint ini menggunakan aturan validasi gambar yang sama dengan `/api/images`:

- Format yang didukung: JPEG, PNG, dan WebP.
- Ukuran maksimal: 5 MB (5 MiB / 5.242.880 bytes).
- File kosong tidak diperbolehkan.

Berkas yang tidak memenuhi ketentuan ditolak dengan HTTP `400 Bad Request`.

**Possible errors:**

- `400 Bad Request`: Format gambar tidak didukung, ukuran melebihi 5 MB, atau file kosong.
- `401 Unauthorized`: Token yang dikirim tidak valid.
- `429 Too Many Requests`: Kuota guest habis.
- `502 Bad Gateway`: Gagal memproses gambar melalui layanan recognition.
- `503 Service Unavailable`: Belum ada data resep untuk dicocokkan.

**Guest authentication:**

Guest harus mengirim header `X-Guest-Id` yang valid. Guest scan quota akan diperiksa sebelum proses recognition.

Pengguna yang sudah login tidak menggunakan kuota guest.

**Penyimpanan riwayat deteksi:**

- Pengguna yang login: foto disimpan ke tabel `images`, hasil pengenalan disimpan ke `food_detections`, dan kandidat resep disimpan ke `detection_candidates`.
- Guest: hasil pengenalan tidak disimpan sebagai riwayat karena tidak memiliki akun pengguna.
- Status deteksi: `MATCHED`, `UNCERTAIN`, atau `NOT_RECOGNIZED`.
- Foto hanya dapat diakses oleh pemiliknya melalui endpoint `/api/images/{image_id}`.

**Response:** `200 OK`

Contoh hasil pengenalan:

```json
{
  "matched": true,
  "food": {
    "slug": "rendang",
    "name": "Rendang",
    "region": "Sumatera Barat",
    "tags": ["daerah"],
    "emoji": "🍛",
    "description": "Masakan khas Sumatera Barat",
    "gradientFrom": "#7C2D12",
    "gradientTo": "#EA580C",
    "ingredients": ["Daging sapi", "Santan"],
    "steps": ["Siapkan bahan", "Masak hingga matang"]
  },
  "confidence": 0.95,
  "candidates": [],
  "message": "",
  "guestRemaining": 4
}
```

Nilai `guestRemaining` dapat bernilai `null` untuk pengguna yang login.

Jika makanan tidak berhasil dikenali, `matched` bernilai `false` dan `candidates` dapat berisi alternatif hasil pengenalan.

**Possible errors:**

- `400 Bad Request`: File bukan gambar.
- `401 Unauthorized`: Token yang dikirim tidak valid.
- `429 Too Many Requests`: Kuota pemindaian AI sedang habis. Silakan coba lagi nanti.
- `503 Service Unavailable`: Belum ada data resep untuk dicocokkan.
- `502 Bad Gateway`: Gagal memproses gambar setelah retry atau karena error lainnya.

**Retry dan fallback recognition:**

- Timeout dan error sementara (`408`, `500`, `502`, `503`, `504`) dicoba ulang maksimal satu kali dengan jeda satu detik.
- Error `429` tidak dicoba ulang dan diteruskan sebagai HTTP `429`.
- Respons kosong, terblokir, JSON tidak valid, atau JSON yang bukan object diperlakukan sebagai `NOT_RECOGNIZED`.

Jika proses recognition gagal setelah kuota guest direservasi, kuota akan dikembalikan.

### POST /api/food-detections

Mendeteksi makanan dari foto yang sudah diunggah lewat `POST /api/images`, lalu menyimpan riwayatnya. Berbeda dari `/api/vision/recognize`, endpoint ini tidak menerima file, hanya `image_id`, sehingga foto tidak diunggah dua kali.

**Authentication:** Bearer Token (wajib login, guest tidak didukung)

**Content-Type:** `application/json`

**Request body:**

| Field | Type | Description |
|---|---|---|
| `image_id` | integer | ID foto milik pengguna dari `POST /api/images` |

Contoh alur:

1. `POST /api/images` menghasilkan `image_id`.
2. `POST /api/food-detections` dengan `{"image_id": <image_id>}`.

**Penyimpanan riwayat:**

- Setiap pemanggilan membuat satu baris baru di `food_detections`.
- Kandidat resep disimpan ke `detection_candidates`: satu kandidat untuk `MATCHED`, semua kandidat untuk `UNCERTAIN`, dan tidak ada untuk `NOT_RECOGNIZED`.
- Foto tidak disimpan ulang dan tidak dihapus jika penyimpanan deteksi gagal.

**Response:** `201 Created`

| Field | Type | Description |
|---|---|---|
| `id` | integer | ID riwayat deteksi |
| `image_id` | integer | ID foto yang dianalisis |
| `status` | string | `MATCHED`, `UNCERTAIN`, atau `NOT_RECOGNIZED` |
| `confidence` | float | Tingkat keyakinan, 0.0 sampai 1.0 |
| `best_recipe` | object atau null | Resep terbaik (format Food Object); `null` jika `NOT_RECOGNIZED` |
| `candidates` | array | Daftar kandidat (`slug`, `name`, `confidence`) |
| `message` | string | Pesan untuk pengguna |

Contoh respons `MATCHED`:

```json
{
  "id": 12,
  "image_id": 5,
  "status": "MATCHED",
  "confidence": 0.95,
  "best_recipe": {
    "slug": "rendang",
    "name": "Rendang",
    "region": "Sumatera Barat",
    "tags": ["daerah"],
    "emoji": "🍛",
    "description": "Masakan khas Sumatera Barat",
    "gradientFrom": "#7C2D12",
    "gradientTo": "#EA580C",
    "ingredients": ["Daging sapi", "Santan"],
    "steps": ["Siapkan bahan", "Masak hingga matang"]
  },
  "candidates": [
    { "slug": "rendang", "name": "Rendang", "confidence": 0.95 }
  ],
  "message": "Makanan berhasil dikenali!"
}
```

Aturan status:

- `MATCHED`: confidence >= nilai `VISION_MATCH_THRESHOLD`. Makanan berhasil dikenali.
- `UNCERTAIN`: confidence >= nilai `VISION_UNCERTAIN_THRESHOLD` dan di bawah `VISION_MATCH_THRESHOLD`. `candidates` berisi maksimal 4 kandidat, yaitu satu hasil terbaik dan hingga tiga alternatif.
- `NOT_RECOGNIZED`: confidence di bawah nilai `VISION_UNCERTAIN_THRESHOLD` atau tidak ada resep yang cocok. `best_recipe` bernilai `null` dan `candidates` kosong.

**Konfigurasi confidence threshold:**

| Environment Variable | Default | Description |
|---|---:|---|
| `VISION_MATCH_THRESHOLD` | `0.6` | Batas minimum confidence untuk status `MATCHED` |
| `VISION_UNCERTAIN_THRESHOLD` | `0.3` | Batas minimum confidence untuk status `UNCERTAIN` |

Kedua nilai dapat diubah melalui environment variable. Konfigurasi harus memenuhi:
`0 <= VISION_UNCERTAIN_THRESHOLD < VISION_MATCH_THRESHOLD <= 1`.

**Possible errors:**
- `401 Unauthorized`: Pengguna belum login atau token tidak valid.
- `429 Too Many Requests`: Kuota pemindaian AI sedang habis. Silakan coba lagi nanti.
- `404 Not Found`: Foto tidak ditemukan atau bukan milik pengguna.
- `422 Unprocessable Entity`: `image_id` tidak ada atau bukan integer.
- `502 Bad Gateway`: Gagal memproses gambar, coba lagi.
- `503 Service Unavailable`: Belum ada data resep di database untuk dicocokkan.

### GET /api/food-detections

Daftar riwayat deteksi milik pengguna yang login, terbaru dulu.

**Authentication:** Bearer Token

**Query parameters:**

| Param | Type | Default | Description |
|---|---|---|---|
| `limit` | integer | 20 | Jumlah data (1 sampai 100) |
| `offset` | integer | 0 | Jumlah data yang dilewati |

**Response:** `200 OK`, array berisi `id`, `image_id`, `status`, `confidence`, `best_recipe_slug`, `best_recipe_name`, `created_at`.

**Possible errors:** `401 Unauthorized`, `422 Unprocessable Entity`.

### GET /api/food-detections/{detection_id}

Detail satu riwayat deteksi. Hanya dapat diakses oleh pemiliknya.

**Authentication:** Bearer Token

**Response:** `200 OK`, format sama dengan respons `POST /api/food-detections` (`best_recipe`, `candidates`, `message`).

**Possible errors:** `401 Unauthorized`, `404 Not Found` (tidak ada atau bukan milik pengguna).

## Guest Scan Quota

### GET /api/guest/scan-quota

Mengambil informasi sisa kuota scan untuk guest.

**Header:**

```http
X-Guest-Id: <guest-id>
```

**Response:** `200 OK`

```json
{
  "limit": 5,
  "remaining": 4
}
```

Nilai limit mengikuti konfigurasi `GUEST_SCAN_LIMIT`.

## Health Check

### GET /api/health

Memeriksa status backend.

**Response:** `200 OK`

```json
{
  "status": "ok"
}
```

## Gateway and Error Handling

Gateway menangani:

- CORS configuration.
- HTTP exception responses.
- Request validation errors.
- JWT token authentication.
- Role-based authorization.

Format error response:

```json
{
  "detail": "Error description"
}
```

Request validation errors menggunakan HTTP `422 Unprocessable Entity` dengan detail kesalahan validasi.

## User Fields

| Field | Type | Description |
|---|---|---|
| `id` | integer | Unique user ID |
| `email` | string | User email |
| `name` | string | User display name |
| `role` | string | User role |
| `is_active` | boolean | Account active status |

Default values:

- `role`: `PENGGUNA`
- `is_active`: `true`

Password dan hashed password tidak pernah disertakan dalam response pengguna.


## Testing Coverage

Backend API memiliki unit dan integration tests untuk memvalidasi perilaku endpoint dan business logic.

Cakupan pengujian meliputi:

- **Authentication:** login, validasi token, role-based authorization, akun yang ditangguhkan, dan request tanpa token.
- **Recipe Ownership:** pembatasan pembuatan, perubahan, dan penghapusan resep berdasarkan kepemilikan pengguna atau role `ADMIN`.
- **Vision Classification:** klasifikasi status `MATCHED`, `UNCERTAIN`, dan `NOT_RECOGNIZED` berdasarkan confidence threshold yang telah didokumentasikan.
- **Vision Mocking:** pengujian klasifikasi menggunakan mock Gemini agar tidak memerlukan pemanggilan API eksternal.
- **API Integration:** validasi response dan HTTP status pada endpoint backend.

Pengujian dijalankan menggunakan `pytest` dan diotomatisasi melalui GitHub Actions pada setiap Pull Request dan push ke branch `main`.

Lihat [README.md](README.md) untuk instruksi menjalankan pengujian secara lokal.


## Recipe View Count

Setiap kali detail resep dibuka, nilai `view_count` bertambah satu.

### GET /api/foods/{slug}

Response resep mencakup field tambahan:

| Field | Type | Description |
|---|---|---|
| `viewCount` | integer | Jumlah kunjungan detail resep |

## Creator Statistics

### GET /api/creators/me/stats

Mengambil statistik resep milik kreator yang sedang login.

**Authentication:** Bearer Token

**Authorization:** Role `KREATOR` saja.

**Response:** `200 OK`

```json
{
  "total_recipes": 2,
  "total_views": 35
}
```

`total_recipes` adalah jumlah resep milik kreator. `total_views` adalah jumlah seluruh kunjungan pada resep miliknya.

**Possible errors:** `401 Unauthorized`, `403 Forbidden`.
