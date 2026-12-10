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
    user_id        TEXT PRIMARY KEY,
    level          TEXT,                         -- included CEFR levels as JSON array, NULL = no limit
    sentence_level TEXT,                         -- sentence difficulty ceiling (A/B/C), NULL = A
    daily_goal     INTEGER,                      -- goals measured in answers
    weekly_goal    INTEGER,
    monthly_goal   INTEGER,
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Spaced-repetition state for the vocab deck: one row per word a
-- user has actually studied, across all three parts of speech.
-- The ABSENCE of a row is the "new" state — no pre-seeding, the
-- deck fills as words are learned. Scheduling is SM-2 with day
-- granularity and binary grading (typed the form right, or
-- didn't), identical for every kind.
CREATE TABLE IF NOT EXISTS vocab_cards (
    user_id   TEXT NOT NULL,
    kind      TEXT NOT NULL DEFAULT 'noun',    -- noun | verb | adjective
    word_id   INTEGER NOT NULL,
    due       TEXT NOT NULL,                    -- 'YYYY-MM-DD', next review date
    interval  INTEGER NOT NULL DEFAULT 0,       -- days (SM-2 ladder: 1, 3, then x ease)
    ease      REAL NOT NULL DEFAULT 2.5,        -- SM-2 ease factor (floor 1.3)
    reps      INTEGER NOT NULL DEFAULT 0,       -- successful reviews in a row
    lapses    INTEGER NOT NULL DEFAULT 0,       -- times failed
    last_seen TEXT,
    PRIMARY KEY (user_id, kind, word_id)
);
