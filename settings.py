"""Stored user settings: the included CEFR levels and the answer goals.

Unlike progress.py nothing here is derived: these are stored facts
about the user's own choices, written once when the settings form
is saved and read on every quiz fetch and scoreboard render.
"""
import json
from datetime import datetime

# The level setting is the SET of included CEFR levels, stored as a
# JSON array ('["A1","A2","B1"]'); NULL/empty means no limit. In the
# settings dict it is exposed as "level" (comma-joined) + "level_list".
CEFR_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Sentence difficulty ceiling: A serves only A sentences, B serves
# A+B, C serves A+B+C.
DIFFICULTY_LEVELS = ["A", "B", "C"]

# A brand-new user gets these until they save the settings form.
DEFAULTS = {
    "level": None,        # no level filter until chosen
    "level_list": [],
    "sentence_level": "A",
    "daily_goal": 30,     # goals are measured in ANSWERS, not points
    "weekly_goal": 150,
    "monthly_goal": 600,
}


def expand_level(level):
    """Normalize a stored level value to a comma-separated list of the
    included levels. New saves store a JSON array ('["B1"]' means
    exactly B1); a bare single level ("B1") is a legacy row and keeps
    the old ceiling meaning (A1..B1). Anything else (old integer
    frequency ranks, junk) is no limit."""
    if not level:
        return None
    if level.startswith("["):
        try:
            picked = [l for l in json.loads(level) if l in CEFR_LEVELS]
        except (ValueError, TypeError):
            return None
        return ",".join(picked) if picked else None
    if level in CEFR_LEVELS:
        return ",".join(CEFR_LEVELS[:CEFR_LEVELS.index(level) + 1])
    return None


def get_settings(conn, user_id):
    row = conn.execute(
        "SELECT level, sentence_level, daily_goal, weekly_goal, monthly_goal"
        " FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return dict(DEFAULTS)       # the absence of a row IS the default
    level = expand_level(row["level"])
    sentence_level = row["sentence_level"]
    if sentence_level not in DIFFICULTY_LEVELS:
        sentence_level = DEFAULTS["sentence_level"]
    return {
        "level": level,
        "level_list": level.split(",") if level else [],
        "sentence_level": sentence_level,
        "daily_goal": row["daily_goal"],
        "weekly_goal": row["weekly_goal"],
        "monthly_goal": row["monthly_goal"],
    }


def save_settings(conn, user_id, level, sentence_level,
                  daily_goal, weekly_goal, monthly_goal):
    """One UPSERT: settings are facts, so a save replaces them whole."""
    conn.execute(
        "INSERT INTO user_settings"
        " (user_id, level, sentence_level, daily_goal, weekly_goal,"
        "  monthly_goal, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET"
        "  level=excluded.level, sentence_level=excluded.sentence_level,"
        "  daily_goal=excluded.daily_goal,"
        "  weekly_goal=excluded.weekly_goal, monthly_goal=excluded.monthly_goal,"
        "  updated_at=excluded.updated_at",
        (user_id, level, sentence_level, daily_goal, weekly_goal,
         monthly_goal, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
