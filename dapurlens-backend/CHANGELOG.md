# Changelog

Semua perubahan penting pada DapurLens Backend dicatat di sini.

## [Unreleased]

### Security
- Mendokumentasikan penggunaan environment variable untuk DATABASE_URL dan SECRET_KEY.
- Mendokumentasikan perilaku aplikasi ketika konfigurasi wajib belum tersedia.
- Mendokumentasikan penggunaan .env dan .env.example serta pengecualian file .env dari Git.

### Testing
- Menambahkan unit test untuk memverifikasi penanganan konfigurasi environment yang hilang.
- Menambahkan pytest sebagai dependensi pengembangan.

### Documentation
- Menambahkan panduan instalasi, konfigurasi environment, menjalankan API, dan pengujian.
# Changelog

All notable changes to DapurLens are documented in this file.

## [Unreleased]

### Added
- Added `role` column to the users table with default value `PENGGUNA`.
- Added SQL migration `001_add_user_role_and_active.sql`.
- Included `role` and `is_active` in the `UserOut` response schema.
- Added user role and account status to login and current-user API responses.
- Added backend API authentication documentation.
- Enforced database default and NOT NULL constraint on the existing `is_active` column.
- Added unit and API tests for user role, account status, and authentication responses.
- Added reusable `require_role()` dependency for role-based authorization.
- Restricted food creation, update, and deletion to `KREATOR` and `ADMIN` roles.
- Added tests for role-based access control and suspended-account authentication.

### Changed
- Login now rejects suspended accounts with HTTP 401.
- Token authentication now rejects tokens belonging to suspended accounts with HTTP 401.
- Updated API documentation with authentication and role-based access rules.
