CREATE INDEX IF NOT EXISTS gym_best ON gym_sets(owner, exercise, COALESCE(weight,0) DESC, amount DESC, occurred, id);
CREATE INDEX IF NOT EXISTS timer_owner ON timer_sessions(owner_id);
CREATE INDEX IF NOT EXISTS countdown_owner ON countdowns(owner_id);
CREATE INDEX IF NOT EXISTS reminder_deadline ON reminders(state, (CASE WHEN retry>due THEN retry ELSE due END), owner);
