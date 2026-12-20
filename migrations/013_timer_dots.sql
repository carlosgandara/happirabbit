CREATE TABLE IF NOT EXISTS timer_dots(
 event INTEGER UNIQUE REFERENCES events(id) ON DELETE CASCADE,
 pending INTEGER UNIQUE REFERENCES dot_checklists(dot) ON DELETE CASCADE,
 stopwatch INTEGER REFERENCES timer_sessions(id) ON DELETE CASCADE,
 countdown INTEGER REFERENCES countdowns(id) ON DELETE CASCADE,
 log_id INTEGER REFERENCES logs(id) ON DELETE CASCADE,
 CHECK (num_nonnulls(event,pending)=1),
 CHECK (num_nonnulls(stopwatch,countdown,log_id)=1));
CREATE INDEX IF NOT EXISTS timer_dots_log ON timer_dots(log_id);
CREATE INDEX IF NOT EXISTS timer_dots_watch ON timer_dots(stopwatch) WHERE stopwatch IS NOT NULL;
CREATE INDEX IF NOT EXISTS timer_dots_count ON timer_dots(countdown) WHERE countdown IS NOT NULL;
