CREATE TABLE IF NOT EXISTS gym_exercises(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('weight','reps','minutes','miles')),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)));
CREATE INDEX IF NOT EXISTS gym_catalog ON gym_exercises(owner,archived,id);
CREATE TABLE IF NOT EXISTS gym_sets(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 exercise INTEGER NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL,
 occurred BIGINT NOT NULL, batch TEXT NOT NULL, position INTEGER NOT NULL,
 amount INTEGER NOT NULL CHECK(amount>0), weight INTEGER CHECK(weight>=0),
 UNIQUE(owner,batch,position));
CREATE INDEX IF NOT EXISTS gym_history ON gym_sets(owner,occurred,id);
CREATE INDEX IF NOT EXISTS gym_last ON gym_sets(owner,exercise,occurred,id);
