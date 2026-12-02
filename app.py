from datetime import date, datetime
from flask import Flask, render_template, jsonify, redirect, request, session
import os
import json
import random
import unicodedata
import uuid

import db
import progress
import settings
from frames import FRAMES

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret")
app.config["DATABASE"] = os.path.join(app.instance_path, "polish.sqlite3")
app.teardown_appcontext(db.close_db)

with open("data/nouns_mvp_sample.json", encoding="utf-8") as f:
    NOUNS = json.load(f)

# Verbs are the second content type: imperfective/perfective pairs,
# with the present tense of the imperfective member. The perfective
# half has no present tense of its own — its "present" forms are
# the future of the pair — so only the imperfective conjugates here.
with open("data/verbs_mvp_sample.json", encoding="utf-8") as f:
    VERBS = json.load(f)

# Present-tense persons, in canonical order. The prompt shows the
# plain label (on covers on/ona/ono, oni covers oni/one: the forms
# never differ in the present tense).
PERSONS = ["ja", "ty", "on", "my", "wy", "oni"]

GENDER_TAGS = {
    "feminine":             {"feminine"},
    "masculine":            {"masculine_animate", "masculine_inanimate"},
    "masculine_animate":    {"masculine_animate"},
    "masculine_inanimate":  {"masculine_inanimate"},
    "neuter":               {"neuter"},
}

QUIZ_SIZE = 10
QUIZZES = {}


def normalize(s):
    """Canonical form for comparing answers.

    NFD decomposition splits accented letters into base + combining
    mark, so dropping marks strips ALL Polish diacritics in one pass.
    """
    s = unicodedata.normalize("NFD", s.strip().lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return unicodedata.normalize("NFC", s)


def forms_for(noun, case, number="singular"):
    # number is "singular" (the default) or "plural": which half of
    # the declension table the frame drills
    return noun["declensions"][number].get(case) or []


def sentence_for(frame, answer):
    s = frame["before"] + " " + answer
    if frame["after"]:
        # punctuation attaches directly, anything else gets a space
        sep = "" if frame["after"][0] in ".,!?;:" else " "
        s += sep + frame["after"]
    return s


def frame_accepts(frame, noun):
    """Does this noun make sense in this frame?

    exclude_ids: never use (clashes with the frame's own sentence).
    noun_ids: hand-curated allowlist for when tags are too coarse.
    locative_prep: for w/na frames, the noun's own locative_prep
    field (in the data) must match -- which preposition a place takes
    is a property of the noun (w mieście, na wsi), not of the frame.
    noun_tags: coarse semantic classes. Accepted if tags match OR
    the noun is explicitly allowed.
    """
    if noun["id"] in frame.get("exclude_ids", []):
        return False
    if noun["id"] in frame.get("noun_ids", []):
        return True
    if frame.get("noun_ids"):
        return False            # curated-only frame: the list IS the rule
    want = frame.get("locative_prep")
    if want and noun.get("locative_prep") != want:
        return False
    required = frame.get("noun_tags")
    if not required:
        return True             # unconstrained frame accepts any noun
    return any(t in noun.get("tags", []) for t in required)


def build_question(noun, frame, qtype):
    case = frame["case"]
    number = frame.get("number", "singular")
    forms = forms_for(noun, case, number)
    if not forms:
        return None
    answer = forms[0]

    q = {
        "id": uuid.uuid4().hex,
        "type": qtype,
        "noun": noun["noun"],
        "english": noun["english"],
        "before": frame["before"],
        "after": frame["after"],
        "label": frame["label"],
    }
    if qtype == "choice":
        # Distractors: any noun that fits this frame, not just this
        # quiz's nouns — so even a thin quiz gets plausible options.
        pool = [n for n in NOUNS
                if n["id"] != noun["id"] and frame_accepts(frame, n)]
        if len(pool) < 3:
            pool = [n for n in NOUNS if n["id"] != noun["id"]]
        others = random.sample(pool, min(3, len(pool)))
        wrong = [forms_for(n, case, number)[0] for n in others if forms_for(n, case, number)]
        q["options"] = random.sample([answer] + wrong, len([answer] + wrong))
    return q, {
        "noun_id": noun["id"],
        "accepted": forms,
        "answer": answer,
        "sentence": sentence_for(frame, answer),
    }


def build_verb_question(verb, person, qtype):
    """One present-tense conjugation question: (ja) ___ for robić.

    Reuses the noun question's shape (before/after/noun/english/
    label) so drill.html needs no separate rendering path. The hint
    shows the aspect pair — robić / zrobić — because the pairing is
    the lesson; the answer is always the imperfective's present.
    """
    answer = verb["present"][person]
    shown = verb["verb"]
    if verb.get("perfective"):
        shown += " / " + verb["perfective"]
    q = {
        "id": uuid.uuid4().hex,
        "type": qtype,
        "noun": shown,
        "english": verb["english"],
        "before": "(" + person + ")",
        "after": "",
        "label": "present tense",
    }
    if qtype == "choice":
        # Distractors are the SAME verb's other persons: telling
        # robimy from robisz is the skill, not telling robić from
        # czytać.
        pool = [f for p, f in verb["present"].items() if p != person]
        others = random.sample(pool, min(3, len(pool)))
        q["options"] = random.sample([answer] + others,
                                     len([answer] + others))
    sentence = person[0].upper() + person[1:] + " " + answer + "."
    return q, {
        "noun_id": None,           # verbs don't map onto word_progress
        "accepted": [answer],
        "answer": answer,
        "sentence": sentence,
    }


@app.before_request
def ensure_user():
    """Give every browser a stable anonymous id."""
    if "user_id" not in session:
        session["user_id"] = uuid.uuid4().hex

@app.get("/api/quiz")
def api_quiz():
    """GET /api/quiz?tags=genitive,feminine,prepositions

    Tag rules:
      - a case name selects the case
      - "present" selects the verb-conjugation quiz instead of the
        noun/case quiz; "regular" / "irregular" then filter verbs
      - "plural" selects the plural frames (and plural answer forms);
        without it only singular frames are served
      - a gender tag filters nouns
      - anything else filters frames (verbs, prepositions, negation)
    A noun is only ever paired with a frame it makes sense in.
    """
    tags = [t.strip() for t in request.args.get("tags", "").split(",") if t.strip()]

    # The verb quiz is a different question shape (conjugation, not
    # case), so it branches off before any of the noun machinery.
    # Verbs have no frequency rank yet, so the level ceiling simply
    # doesn't apply here.
    if "present" in tags:
        verbs = VERBS
        for t in tags:
            if t in ("regular", "irregular"):
                verbs = [v for v in verbs if v.get("class") == t]
        if not verbs:
            return jsonify({"error": "no verbs match those tags"}), 400

        picked = random.sample(verbs, min(QUIZ_SIZE, len(verbs)))
        questions, key = [], {}
        for i, verb in enumerate(picked):
            person = random.choice(PERSONS)
            qtype = "choice" if i % 2 == 0 else "type"
            question, answer_key = build_verb_question(verb, person, qtype)
            questions.append(question)
            key[question["id"]] = answer_key

        quiz_id = uuid.uuid4().hex
        QUIZZES[quiz_id] = key
        return jsonify({"quiz_id": quiz_id, "questions": questions})

    case = next((t for t in tags if t in
                 ("nominative", "genitive", "dative", "accusative",
                  "instrumental", "locative", "vocative")), "genitive")
    plural = "plural" in tags
    gender_tags = [t for t in tags if t in GENDER_TAGS]
    frame_tags = [t for t in tags if t not in GENDER_TAGS
                  and t != case and t != "plural"]

    frames = [f for f in FRAMES
              if f["case"] == case
              and f.get("number", "singular") == ("plural" if plural else "singular")
              and all(t in f["tags"] for t in frame_tags)]
    if not frames:
        return jsonify({"error": "no frames match those tags"}), 400

    nouns = NOUNS
    if gender_tags:
        allowed = set().union(*(GENDER_TAGS[t] for t in gender_tags))
        nouns = [n for n in NOUNS if n["gender"] in allowed]

    # The user's level is a frequency-rank ceiling: only words at
    # least this common may appear. A word with no rank can't prove
    # it qualifies, so it's out while any level is set.
    level = settings.get_settings(db.get_db(), session["user_id"])["level"]
    if level:
        nouns = [n for n in nouns
                 if n.get("frequency_rank") is not None
                 and n["frequency_rank"] <= level]

    usable = [n for n in nouns if any(frame_accepts(f, n) for f in frames)]
    if not usable:
        return jsonify({"error": "no noun fits these frames"}), 400

    picked = random.sample(usable, min(QUIZ_SIZE, len(usable)))
    questions, key = [], {}
    for i, noun in enumerate(picked):
        fitting = [f for f in frames if frame_accepts(f, noun)]
        frame = random.choice(fitting)
        qtype = "choice" if i % 2 == 0 else "type"
        built = build_question(noun, frame, qtype)
        if not built:
            continue
        question, answer_key = built
        questions.append(question)
        key[question["id"]] = answer_key

    quiz_id = uuid.uuid4().hex
    QUIZZES[quiz_id] = key
    return jsonify({"quiz_id": quiz_id, "questions": questions})


@app.post("/api/answer")
def api_answer():
    """POST /api/answer {quiz_id, question_id, response}"""
    data = request.get_json(silent=True) or {}
    quiz_id, question_id = data.get("quiz_id"), data.get("question_id")
    quiz = QUIZZES.get(quiz_id)
    if not quiz or question_id not in quiz:
        return jsonify({"error": "unknown quiz or question"}), 404

    entry = quiz[question_id]
    response = data.get("response", "")
    correct = normalize(response) in (normalize(f) for f in entry["accepted"])
    user_id = session["user_id"]
    conn = db.get_db()
    now = datetime.now().isoformat(timespec="seconds")
    today = date.today().isoformat()

    # Fact 1: this word was answered. Verb questions carry no
    # noun_id (None), so they count toward the day below but not
    # the per-word table — verbs need their own progress shape
    # before they can join word_progress.
    if entry["noun_id"] is not None:
        row = conn.execute(
            "SELECT seen, correct, streak, status FROM word_progress"
            " WHERE user_id = ? AND noun_id = ?",
            (user_id, entry["noun_id"]),
        ).fetchone()

        if row is None:
            seen, correct_count, streak = 1, int(correct), int(correct)
            status = "learning"                    # first answer: new -> learning
        else:
            seen = row["seen"] + 1
            correct_count = row["correct"] + int(correct)
            streak = row["streak"] + 1 if correct else 0
            status = row["status"]
            if correct and status == "learning" and streak >= 3:
                status = "known"                    # streak of 3: learned
            elif not correct and status == "known":
                status = "learning"                 # a miss undoes mastery

        conn.execute(
            "INSERT INTO word_progress"
            " (user_id, noun_id, status, seen, correct, streak, last_seen)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, noun_id) DO UPDATE SET"
            "  status=excluded.status, seen=excluded.seen,"
            "  correct=excluded.correct, streak=excluded.streak,"
            "  last_seen=excluded.last_seen",
            (user_id, entry["noun_id"], status, seen, correct_count, streak, now),
        )

    # Fact 2: something was answered today.
    conn.execute(
        "INSERT INTO daily_activity (user_id, day, answered, correct)"
        " VALUES (?, ?, 1, ?)"
        " ON CONFLICT(user_id, day) DO UPDATE SET"
        "  answered = answered + 1, correct = correct + excluded.correct",
        (user_id, today, int(correct)),
    )

    conn.commit()   # both facts become visible together, or not at all
    return jsonify({
        "correct": correct,
        "answer": entry["answer"],
        "sentence": entry["sentence"],
    })


@app.get("/api/progress")
def api_progress():
    return jsonify(progress.get_progress(
        db.get_db(), session["user_id"], len(NOUNS)))

# Reference material for the drill page, matched on the same ?tags=
# that selects the quiz, so a drill and its cheat sheet can never
# drift apart. Each entry points at a template under
# templates/references/. Drills without a written reference fall
# back to the TODO placeholder.
REFERENCE_TEMPLATES = {
    "genitive":              "references/genitive_all.html",
    "genitive,feminine":     "references/genitive_feminine.html",
    "genitive,masculine":    "references/genitive_masculine.html",
    "genitive,neuter":       "references/genitive_neuter.html",
    "genitive,verbs":        "references/genitive_verbs.html",
    "genitive,prepositions": "references/genitive_prepositions.html",
    "genitive,plural":       "references/genitive_plural.html",
    "locative":              "references/locative_all.html",
    "locative,feminine":     "references/locative_feminine.html",
    "locative,masculine":    "references/locative_masculine.html",
    "locative,neuter":       "references/locative_neuter.html",
    "locative,verbs":        "references/locative_verbs.html",
    "locative,prepositions": "references/locative_prepositions.html",
    "locative,plural":       "references/locative_plural.html",
    "dative":                "references/dative_all.html",
    "dative,feminine":       "references/dative_feminine.html",
    "dative,masculine":      "references/dative_masculine.html",
    "dative,neuter":         "references/dative_neuter.html",
    "dative,verbs":          "references/dative_verbs.html",
    "dative,prepositions":   "references/dative_prepositions.html",
    "dative,plural":         "references/dative_plural.html",
    "instrumental":           "references/instrumental_all.html",
    "instrumental,feminine":  "references/instrumental_feminine.html",
    "instrumental,masculine": "references/instrumental_masculine.html",
    "instrumental,neuter":    "references/instrumental_neuter.html",
    "instrumental,verbs":    "references/instrumental_verbs.html",
    "instrumental,prepositions": "references/instrumental_prepositions.html",
    "instrumental,plural":    "references/instrumental_plural.html",
    "accusative":             "references/accusative_all.html",
    "accusative,feminine":    "references/accusative_feminine.html",
    "accusative,masculine":   "references/accusative_masculine.html",
    "accusative,neuter":      "references/accusative_neuter.html",
    "accusative,verbs":       "references/accusative_verbs.html",
    "accusative,prepositions": "references/accusative_prepositions.html",
    "accusative,plural":      "references/accusative_plural.html",
    "present":               "references/present_all.html",
    "present,regular":       "references/present_all.html",
    "present,irregular":     "references/present_all.html",
}

# English and Polish names for every case the drill page might be
# asked to drill. The /drill route passes the matching pair into the
# template so one page serves every case.
CASE_META = {
    "nominative":   ("Nominative",   "mianownik"),
    "genitive":     ("Genitive",     "dopełniacz"),
    "dative":       ("Dative",       "celownik"),
    "accusative":   ("Accusative",   "biernik"),
    "instrumental": ("Instrumental", "narzędnik"),
    "locative":     ("Locative",     "miejscownik"),
    "vocative":     ("Vocative",     "wołacz"),
}

# The verb drills aren't a case, but they ride the same metadata
# route into drill.html (title, Polish tag, subtitle word).
PRESENT_META = ("Present tense", "czas teraźniejszy")


@app.get("/drill")
def drill():
    # No quiz data in the page: the template fetches from /api/quiz.
    # The reference panel and the case labels, though, are picked
    # here so the page always matches the ?tags= in the URL.
    raw_tags = [t.strip() for t in
                request.args.get("tags", "genitive").split(",") if t.strip()]
    tags = ",".join(raw_tags)
    if "present" in raw_tags:
        case_en, case_pl = PRESENT_META
    else:
        case = next((t for t in raw_tags if t in CASE_META), "genitive")
        case_en, case_pl = CASE_META[case]
    ref = REFERENCE_TEMPLATES.get(tags, "references/TODO.html")
    return render_template("drill.html", ref_template=ref,
                           case_en=case_en, case_pl=case_pl)


@app.get("/settings")
def settings_page():
    """The one form-driven page: no fetch, a classic form POST.
    Settings are stored facts (the user's own choices), so they go
    straight into user_settings."""
    s = settings.get_settings(db.get_db(), session["user_id"])
    return render_template("settings.html", s=s,
                           total_words=len(NOUNS),
                           saved=request.args.get("saved") == "1")


@app.post("/settings")
def settings_save():
    """POST /settings — validate lightly, store, redirect. PRG
    (Post-Redirect-Get): the redirect makes refreshing the page
    re-GET instead of silently re-submitting the form."""
    form = request.form

    level_raw = (form.get("level") or "").strip()
    level = int(level_raw) if level_raw.isdigit() else None

    def positive_int(name, fallback):
        # Bad or empty goal fields fall back to their default
        # rather than crashing the save.
        try:
            v = int(form.get(name))
        except (TypeError, ValueError):
            return fallback
        return v if v > 0 else fallback

    settings.save_settings(
        db.get_db(), session["user_id"], level,
        positive_int("daily_goal", settings.DEFAULTS["daily_goal"]),
        positive_int("weekly_goal", settings.DEFAULTS["weekly_goal"]),
        positive_int("monthly_goal", settings.DEFAULTS["monthly_goal"]),
    )
    return redirect("/settings?saved=1")


@app.get("/")
def home():
    p = progress.get_progress(db.get_db(), session["user_id"], len(NOUNS))
    s = settings.get_settings(db.get_db(), session["user_id"])
    return render_template("home.html", p=p, s=s)


if __name__ == "__main__":
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.init_db()
    app.run(debug=True, port=5001)
