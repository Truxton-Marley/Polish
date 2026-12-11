"""Database layer: one SQLite connection per request."""
import sqlite3
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row   # rows behave like dicts
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))
    _migrate_vocab_cards(db)
    _migrate_user_settings(db)
    _migrate_drop_word_progress(db)


def _migrate_drop_word_progress(db):
    """word_progress (the old streak table) was retired when all
    per-word progress unified onto vocab_cards; drill answers now only
    feed daily_activity."""
    db.execute("DROP TABLE IF EXISTS word_progress")
    db.commit()


def _migrate_user_settings(db):
    """user_settings grew sentence_level (the sentence difficulty
    ceiling) after the table already existed: a plain ADD COLUMN is
    enough here. Existing rows read as NULL, which settings.py treats
    as "A"."""
    cols = [r["name"] for r in db.execute("PRAGMA table_info(user_settings)")]
    if "sentence_level" not in cols:
        db.execute("ALTER TABLE user_settings ADD COLUMN sentence_level TEXT")
        db.commit()


def _migrate_vocab_cards(db):
    """vocab_cards grew a kind column when verbs and adjectives
    joined the deck: SQLite cannot change a PRIMARY KEY in place,
    so an old (user_id, noun_id) table is rebuilt as
    (user_id, kind, word_id) and its rows carried over as nouns —
    SRS progress is data the user earned, not something a schema
    change is allowed to lose. A table that already has the new
    shape (fresh installs) is left alone."""
    cols = [r["name"] for r in db.execute("PRAGMA table_info(vocab_cards)")]
    if "kind" in cols:
        return
    db.executescript("""
        BEGIN;
        CREATE TABLE vocab_cards_new (
            user_id   TEXT NOT NULL,
            kind      TEXT NOT NULL DEFAULT 'noun',
            word_id   INTEGER NOT NULL,
            due       TEXT NOT NULL,
            interval  INTEGER NOT NULL DEFAULT 0,
            ease      REAL NOT NULL DEFAULT 2.5,
            reps      INTEGER NOT NULL DEFAULT 0,
            lapses    INTEGER NOT NULL DEFAULT 0,
            last_seen TEXT,
            PRIMARY KEY (user_id, kind, word_id)
        );
        INSERT INTO vocab_cards_new
            (user_id, kind, word_id, due, interval, ease, reps,
             lapses, last_seen)
            SELECT user_id, 'noun', noun_id, due, interval, ease,
                   reps, lapses, last_seen
            FROM vocab_cards;
        DROP TABLE vocab_cards;
        ALTER TABLE vocab_cards_new RENAME TO vocab_cards;
        COMMIT;
    """)