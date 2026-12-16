CREATE TABLE IF NOT EXISTS foods(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, icon TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
 calories INTEGER, protein INTEGER, carbs INTEGER, fat INTEGER, price INTEGER, fluid_ml INTEGER CHECK(fluid_ml >= 0));
CREATE INDEX IF NOT EXISTS food_owner ON foods(owner,archived,id);
CREATE TABLE IF NOT EXISTS food_entries(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 food_id INTEGER REFERENCES foods(id) ON DELETE SET NULL,
 name TEXT NOT NULL, icon TEXT NOT NULL, occurred BIGINT NOT NULL,
 quantity INTEGER NOT NULL CHECK(quantity>0),
 calories INTEGER, protein INTEGER, carbs INTEGER, fat INTEGER, price INTEGER, fluid_ml INTEGER CHECK(fluid_ml >= 0),
 receipt TEXT NOT NULL UNIQUE);
CREATE INDEX IF NOT EXISTS food_time ON food_entries(owner,occurred,id);
