BEGIN;

-- Tambahkan pemilik resep. Nullable karena resep seed tidak punya pemilik
-- (hanya ADMIN yang dapat mengelolanya).
ALTER TABLE foods
ADD COLUMN IF NOT EXISTS owner_id INTEGER
REFERENCES users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_foods_owner_id ON foods (owner_id);

COMMIT;