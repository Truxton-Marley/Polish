"""Derived progress numbers: computed at read time, never stored."""
from datetime import date, timedelta


def mastery(seen, correct, streak):
    """0-100 judgment: how well does this user know a word right now?

    Two factors, both derived from facts:
      accuracy — correct/seen, the long-run track record
      momentum — the current streak, saturated at 3 (the same
                 threshold that promotes a word to 'known')
    A word you keep missing has accuracy but no momentum; a lucky
    first-try guess has momentum but no track record. Mastery
    wants both, so accuracy counts for half and momentum refines
    the other half.
    """
    if seen == 0:
        return 0
    accuracy = correct / seen
    momentum = min(streak, 3) / 3
    return round(100 * accuracy * (0.5 + 0.5 * momentum))


def day_streak(conn, user_id):
    """Consecutive active days ending today (Duolingo-style:
    no answers yet today means the streak shows 0 until you do)."""
    days = [r["day"] for r in conn.execute(
        "SELECT day FROM daily_activity"
        " WHERE user_id = ? AND answered > 0 ORDER BY day DESC",
        (user_id,))]
    streak, expected = 0, date.today()
    for day in days:
        if day == expected.isoformat():
            streak += 1
            expected -= timedelta(days=1)
        else:
            break
    return streak


def get_progress(conn, user_id, total_words):
    """Everything the scoreboard shows, in one dict."""
    today = date.today().isoformat()
    week_start = (date.today() - timedelta(days=6)).isoformat()

    row = conn.execute(
        "SELECT answered, correct FROM daily_activity"
        " WHERE user_id = ? AND day = ?", (user_id, today)).fetchone()

    # Per-word progress lives in vocab_cards (the SRS): a card with
    # reps >= 3 counts as known, any other studied card as learning,
    # and the absence of a row is "new". Drill answers never write
    # here — they only earn points via daily_activity.
    words = {"learning": 0, "known": 0}
    rows = conn.execute(
        "SELECT reps, lapses FROM vocab_cards"
        " WHERE user_id = ?", (user_id,)).fetchall()
    for r in rows:
        words["known" if r["reps"] >= 3 else "learning"] += 1
    seen_words = len(rows)
    words["new"] = total_words - seen_words

    return {
        "today": {
            "answered": row["answered"] if row else 0,
            "correct": row["correct"] if row else 0,
        },
        "streak": day_streak(conn, user_id),
        "words": words,
        "avg_mastery": round(sum(
            mastery(r["reps"] + r["lapses"], r["reps"], r["reps"]) for r in rows
        ) / seen_words) if seen_words else 0,
        "week": dict(conn.execute(
            "SELECT COALESCE(SUM(answered), 0) AS answered,"
            "       COALESCE(SUM(correct), 0) AS correct"
            " FROM daily_activity WHERE user_id = ? AND day >= ?",
            (user_id, week_start)).fetchone()),
        "points": conn.execute(
            "SELECT COALESCE(SUM(correct), 0) * 10 AS points"
            " FROM daily_activity WHERE user_id = ?",
            (user_id,)).fetchone()["points"],
    }