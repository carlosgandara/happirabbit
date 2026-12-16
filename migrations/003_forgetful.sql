CREATE TABLE IF NOT EXISTS saved_items(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 receipt TEXT NOT NULL, name TEXT NOT NULL, content TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('link','phone','address','note','prompt')),
 favorite INTEGER NOT NULL DEFAULT 0 CHECK(favorite IN (0,1)),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)),
 used_at BIGINT NOT NULL DEFAULT 0, UNIQUE(owner,receipt));
CREATE INDEX IF NOT EXISTS saved_by_owner ON saved_items(owner,archived,favorite,used_at,id);
