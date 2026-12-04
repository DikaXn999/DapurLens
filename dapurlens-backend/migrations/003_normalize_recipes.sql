BEGIN;

ALTER TABLE foods RENAME TO recipes;

ALTER TABLE recipes
    ADD COLUMN IF NOT EXISTS is_viral BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS is_regional BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS view_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

UPDATE recipes
SET
    is_viral = COALESCE(tags @> ARRAY['viral']::VARCHAR[], FALSE),
    is_regional = COALESCE(tags @> ARRAY['daerah']::VARCHAR[], FALSE);

CREATE TABLE ingredients (
    id SERIAL PRIMARY KEY,
    recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    item_text TEXT NOT NULL,
    sort_order INTEGER NOT NULL
);

CREATE TABLE recipe_steps (
    id SERIAL PRIMARY KEY,
    recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    instruction TEXT NOT NULL
);

INSERT INTO ingredients (recipe_id, item_text, sort_order)
SELECT r.id, item.item_text, item.position
FROM recipes r
CROSS JOIN LATERAL
    UNNEST(COALESCE(r.ingredients, ARRAY[]::VARCHAR[]))
    WITH ORDINALITY AS item(item_text, position);

INSERT INTO recipe_steps (recipe_id, step_number, instruction)
SELECT r.id, step.position, step.instruction
FROM recipes r
CROSS JOIN LATERAL
    UNNEST(COALESCE(r.steps, ARRAY[]::VARCHAR[]))
    WITH ORDINALITY AS step(instruction, position);

COMMIT;

