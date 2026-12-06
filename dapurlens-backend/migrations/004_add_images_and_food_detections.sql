BEGIN;

-- Tabel penyimpanan metadata foto.
CREATE TABLE images (
    id SERIAL PRIMARY KEY,
    uploader_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    storage_key VARCHAR NOT NULL UNIQUE,
    original_filename VARCHAR,
    content_type VARCHAR NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_images_uploader_id
    ON images(uploader_id);

-- Tabel riwayat pengenalan makanan.
CREATE TABLE food_detections (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    image_id INTEGER NOT NULL
        REFERENCES images(id) ON DELETE CASCADE,
    best_recipe_id INTEGER
        REFERENCES recipes(id) ON DELETE SET NULL,
    status VARCHAR NOT NULL,
    confidence_score FLOAT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_food_detections_status
        CHECK (status IN (
            'MATCHED',
            'UNCERTAIN',
            'NOT_RECOGNIZED'
        ))
);

CREATE INDEX ix_food_detections_user_id
    ON food_detections(user_id);

CREATE INDEX ix_food_detections_image_id
    ON food_detections(image_id);

CREATE INDEX ix_food_detections_best_recipe_id
    ON food_detections(best_recipe_id);

-- Tabel kandidat hasil pengenalan.
CREATE TABLE detection_candidates (
    id SERIAL PRIMARY KEY,
    detection_id INTEGER NOT NULL
        REFERENCES food_detections(id) ON DELETE CASCADE,
    recipe_id INTEGER NOT NULL
        REFERENCES recipes(id) ON DELETE CASCADE,
    confidence_score FLOAT NOT NULL
);

CREATE INDEX ix_detection_candidates_detection_id
    ON detection_candidates(detection_id);

CREATE INDEX ix_detection_candidates_recipe_id
    ON detection_candidates(recipe_id);

-- Tabel lama sudah kosong dan digantikan struktur baru.
DROP TABLE recognition_candidates;
DROP TABLE recognition_results;

COMMIT;