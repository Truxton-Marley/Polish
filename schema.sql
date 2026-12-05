CREATE TABLE IF NOT EXISTS word_progress (
    user_id   TEXT NOT NULL,
    noun_id   INTEGER NOT NULL,
    status    TEXT NOT NULL DEFAULT 'new',      -- new | learning | known
    seen      INTEGER NOT NULL DEFAULT 0,
    correct   INTEGER NOT NULL DEFAULT 0,
    streak    INTEGER NOT NULL DEFAULT 0,
    last_seen TEXT,                             -- full ISO timestamp, Python-side
    PRIMARY KEY (user_id, noun_id)
);

CREATE TABLE IF NOT EXISTS daily_activity (
    user_id  TEXT NOT NULL,
    day     TEXT NOT NULL,                      -- 'YYYY-MM-DD', computed in Python
    answered INTEGER NOT NULL DEFAULT 0,
    correct  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

CREATE TABLE IF NOT EXISTS user_settings (
    user_id      TEXT PRIMARY KEY,
    level        TEXT,                           -- CEFR ceiling (A1..C2), NULL = no limit
    daily_goal   INTEGER,                       -- goals measured in answers
    weekly_goal  INTEGER,
    monthly_goal INTEGER,
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);