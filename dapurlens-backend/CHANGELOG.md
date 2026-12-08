# Changelog

Semua perubahan penting pada DapurLens Backend dicatat di sini.

## [Unreleased]

### Added
- Added `GET /api/creators/me/stats` for KREATOR users to retrieve their own recipe count and total recipe views (#27).
- Added tests for creator statistics and recipe view count behavior (#27).
- Added modular backend architecture with separate users, recipes, media, and vision modules.
- Added dedicated router, service, and schema files for each backend module.
- Added centralized Gateway for CORS configuration and error handling.
- Added centralized JWT authentication and role-based authorization dependencies.
- Added image upload metadata schema and image validation service.
- Added API documentation for modular architecture, authentication, recipes, vision, guest quota, and health check.
- Added pytest as a development dependency.
- Added unit tests for environment configuration, user roles, account status, and authentication.
- Added nullable `owner_id` column to `foods` with migration `002_add_food_owner_id.sql`.
- Added `ownerId` field to the recipe response.
- Added `POST /api/food-detections` to detect food from a previously uploaded image (`image_id`), requiring login, and to store the result in `food_detections` and `detection_candidates` (#23).
- Added `image_id` field to the `POST /api/images` response.
- Added unit tests for the image upload and food detection endpoints.
- Added unit tests validating the regional recipe Excel data (at least 30 valid recipes, complete ingredients and steps, unique slugs) (#24).
- Added GitHub Actions workflow to automatically run the existing backend test suite on every Pull Request and push to `main` (#30).
- Documented existing backend unit and integration test coverage for authentication, recipe ownership, and food recognition classification (#30).
- Added GitHub Actions workflow to automatically run backend tests on every Pull Request and push to `main` (#30).
- Added `GET /api/food-detections` to list the authenticated user's detection history, newest first, with `limit` and `offset` (#25).
- Added `GET /api/food-detections/{detection_id}` to view one detection, restricted to its owner (#25).
- Added unit tests for the detection history endpoints (#25).
- Added scan history pages (`/riwayat` and `/riwayat/[id]`) in the frontend, with authenticated photo loading (#25).
- Added unit tests for configurable Vision confidence thresholds and alternative candidate prompt requirements (#31).

### Changed
- Recipe detail requests now increment the recipe `view_count` and return the updated `viewCount` field (#27).
- Refactored authentication and authorization logic into the Gateway.
- Refactored user registration and login into the Users module.
- Refactored food management operations into the Recipes module.
- Refactored image recognition into the Vision module.
- Moved image upload validation and reading into the Media service.
- Centralized CORS and HTTP validation error handling.
- Updated existing authentication tests to target the Users service.
- Login now rejects suspended accounts with HTTP 401.
- Token authentication rejects tokens belonging to suspended accounts with HTTP 401.
- Restricted food creation, update, and deletion to `KREATOR` and `ADMIN` roles.
- Preserved existing API endpoint paths and response contracts.
- Recipe creation now sets `owner_id` from the authenticated user's token; any `owner_id` in the request body is ignored.
- Recipe update and deletion now require the recipe owner or an `ADMIN`; other users receive HTTP 403.
- Recipes without an owner (seed data) can only be updated or deleted by `ADMIN`.
- Made `slug` optional in the recipe creation payload because it is generated from the name.
- Split the recognition flow in the Vision service into `analyze_image` (analysis only) and history saving, so upload and detection can run as separate steps.
- Kept `POST /api/vision/recognize` unchanged for guest and logged-in users.
- Moved the default recipe emoji in the import script to an escaped constant to prevent encoding corruption (#24).
- Updated Gemini vision recognition to retry timeout and temporary API errors once before returning HTTP 502 (#17).
- Made Vision confidence thresholds configurable through `VISION_MATCH_THRESHOLD` and `VISION_UNCERTAIN_THRESHOLD` environment variables, with defaults of 0.6 and 0.3 (#31).
- Updated Gemini Vision prompt to request up to three alternative food candidates across all confidence levels (#31).
- Updated uncertain recognition results to include the best match and up to three alternative candidates (#31).

### Fixed
- Recipe detail page now shows a single Edit button, and Edit/Delete are visible only to the recipe owner and `ADMIN`; guests and other users no longer see them (#12).
- Added explicit HTTP 429 handling with a quota-exhausted message for Gemini vision recognition (#17).
- Treated empty, blocked, invalid JSON, and non-object Gemini responses as `NOT_RECOGNIZED` (#17).
- Updated image upload validation to enforce a maximum file size of 5 MB for JPEG, PNG, and WebP images (#18).

### Fixed
- Recipe detail page now shows a single Edit button, and Edit/Delete are visible only to the recipe owner and `ADMIN`; guests and other users no longer see them (#12).
- Fixed image upload and food recognition endpoints accepting files larger than the allowed size.
- Fixed image upload validation to reject empty files and unsupported image formats with HTTP 400 (#18).

### Security
- Documented the use of environment variables for `DATABASE_URL` and `SECRET_KEY`.
- Documented application behavior when required configuration is missing.
- Documented `.env` and `.env.example` usage and exclusion of `.env` from Git.
- Enforced database default and NOT NULL constraint on the existing `is_active` column.

### Testing
- Added tests for recipe view count increments, creator-owned recipe statistics, and creator-only access (#27).
- Added unit tests for missing environment configuration.
- Added API tests for user roles, account status, and authentication responses.
- Added tests for role-based access control and suspended-account authentication.
- Added tests for recipe ownership on create, update, and delete.
- Added tests for Gemini retry behavior, timeout handling, HTTP 429, blocked responses, invalid JSON, and vision service error mapping (#17).
- Added unit tests for supported image formats, unsupported formats, maximum file size, oversized files, and empty files (#18).
- Verified existing backend test coverage for authentication, suspended accounts, recipe ownership, and Gemini-mocked food recognition classification thresholds (#30).
- Verified the complete backend test suite with 88 passing tests.
- Benchmarked `GET /api/foods` across 30 recipes: baseline 45.12 ms, search 12.01 ms, filter 41.55 ms, and combined search/filter 13.60 ms on average; all scenarios met the NFR-03 target of under 3 seconds (#32).

### Documentation
- Documented recipe view count and creator statistics endpoints in API.md (#27).
- Added installation, environment configuration, API execution, and testing guides.
- Updated API documentation with authentication and role-based access rules.
- Updated API documentation to describe the modular backend architecture.
- Documented recipe ownership rules and the `owner_id` migration.
- Updated API documentation with Gemini retry behavior, HTTP 429 quota errors, and recognition fallback handling (#17).
- Updated `GET /api/foods` API documentation with search (`q`), tag filtering (`tag`), and combined query examples (#32).
