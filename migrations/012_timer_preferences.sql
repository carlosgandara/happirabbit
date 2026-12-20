CREATE TABLE IF NOT EXISTS timer_preferences(
 owner INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 finish_with_dot INTEGER NOT NULL DEFAULT 0 CHECK (finish_with_dot IN (0,1)));
