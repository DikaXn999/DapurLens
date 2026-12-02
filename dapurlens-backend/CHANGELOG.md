# Changelog

Semua perubahan penting pada DapurLens Backend dicatat di sini.

## [Unreleased]

### Added
- Added modular backend architecture with separate users, recipes, media, and vision modules.
- Added dedicated router, service, and schema files for each backend module.
- Added centralized Gateway for CORS configuration and error handling.
- Added centralized JWT authentication and role-based authorization dependencies.
- Added image upload metadata schema and image validation service.
- Added API documentation for modular architecture, authentication, recipes, vision, guest quota, and health check.
- Added pytest as a development dependency.
- Added unit tests for environment configuration, user roles, account status, and authentication.

### Changed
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

### Security
- Documented the use of environment variables for `DATABASE_URL` and `SECRET_KEY`.
- Documented application behavior when required configuration is missing.
- Documented `.env` and `.env.example` usage and exclusion of `.env` from Git.
- Enforced database default and NOT NULL constraint on the existing `is_active` column.

### Testing
- Added unit tests for missing environment configuration.
- Added API tests for user roles, account status, and authentication responses.
- Added tests for role-based access control and suspended-account authentication.

### Documentation
- Added installation, environment configuration, API execution, and testing guides.
- Updated API documentation with authentication and role-based access rules.
- Updated API documentation to describe the modular backend architecture.
