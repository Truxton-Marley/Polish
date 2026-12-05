"""Stored user settings: the level ceiling and the answer goals.

Unlike progress.py nothing here is derived: these are stored facts
about the user's own choices, written once when the settings form
is saved and read on every quiz fetch and scoreboard render.
"""
from datetime import datetime

# The level setting is a CEFR ceiling: while one is set, quizzes
# serve only words whose cefr label sits at or below it.
CEFR_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# A brand-new user gets these until they save the settings form.
DEFAULTS = {
    "level": None,        # no CEFR ceiling until chosen
    "daily_goal": 30,     # goals are measured in ANSWERS, not points
    "weekly_goal": 150,
    "monthly_goal": 600,
}


def get_settings(conn, user_id):
    row = conn.execute(
        "SELECT level, daily_goal, weekly_goal, monthly_goal"
        " FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return dict(DEFAULTS)       # the absence of a row IS the default
    # Rows written by the old frequency-rank ceiling hold integers
    # (1000, 3000...); those can't be CEFR levels, so they read as
    # no limit until the user picks a new one.
    return {
        "level": row["level"] if row["level"] in CEFR_LEVELS else None,
        "daily_goal": row["daily_goal"],
        "weekly_goal": row["weekly_goal"],
        "monthly_goal": row["monthly_goal"],
    }


def save_settings(conn, user_id, level, daily_goal, weekly_goal, monthly_goal):
    """One UPSERT: settings are facts, so a save replaces them whole."""
    conn.execute(
        "INSERT INTO user_settings"
        " (user_id, level, daily_goal, weekly_goal, monthly_goal, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET"
        "  level=excluded.level, daily_goal=excluded.daily_goal,"
        "  weekly_goal=excluded.weekly_goal, monthly_goal=excluded.monthly_goal,"
        "  updated_at=excluded.updated_at",
        (user_id, level, daily_goal, weekly_goal, monthly_goal,
         datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
