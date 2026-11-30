from flask import Flask, render_template, jsonify, request
import json
import random
import unicodedata
import uuid

from frames import FRAMES

app = Flask(__name__)

with open("data/nouns_mvp_sample.json", encoding="utf-8") as f:
    NOUNS = json.load(f)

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
        "accepted": forms,
        "answer": answer,
        "sentence": sentence_for(frame, answer),
    }


@app.get("/api/quiz")
def api_quiz():
    """GET /api/quiz?tags=genitive,feminine,prepositions

    Tag rules:
      - a case name selects the case
      - "plural" selects the plural frames (and plural answer forms);
        without it only singular frames are served
      - a gender tag filters nouns
      - anything else filters frames (verbs, prepositions, negation)
    A noun is only ever paired with a frame it makes sense in.
    """
    tags = [t.strip() for t in request.args.get("tags", "").split(",") if t.strip()]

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
    return jsonify({
        "correct": correct,
        "answer": entry["answer"],
        "sentence": entry["sentence"],
    })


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


@app.get("/drill")
def drill():
    # No quiz data in the page: the template fetches from /api/quiz.
    # The reference panel and the case labels, though, are picked
    # here so the page always matches the ?tags= in the URL.
    raw_tags = [t.strip() for t in
                request.args.get("tags", "genitive").split(",") if t.strip()]
    tags = ",".join(raw_tags)
    case = next((t for t in raw_tags if t in CASE_META), "genitive")
    case_en, case_pl = CASE_META[case]
    ref = REFERENCE_TEMPLATES.get(tags, "references/TODO.html")
    return render_template("drill.html", ref_template=ref,
                           case_en=case_en, case_pl=case_pl)


@app.get("/")
def home():
    return render_template("home.html")


if __name__ == "__main__":
    app.run(debug=True, port=5001)
