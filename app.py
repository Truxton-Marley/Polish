from datetime import date, datetime, timedelta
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

# Verbs are the second content type, one record per aspect since
# batch 3: the imperfective member conjugates in the present, the
# perfective member carries the pair's simple FUTURE (its own
# "present" forms), and both aspects carry the gendered past and
# the imperative. Records with no perfective partner (być, mieć,
# the modals) keep perfective: null. Always-reflexive verbs store
# every form WITH the particle (uczę się); the drills move it out
# of the blank. The old 30 records keep their minimal shape until
# their pages are fetched for past/imperative.
with open("data/verbs_mvp_sample.json", encoding="utf-8") as f:
    VERBS = json.load(f)

# Adjectives are the third content type, and the drills treat them
# the way they actually behave: never alone, always agreeing with a
# noun. Each record carries the FULL paradigm — singular in four
# gender columns (masculine, masculine_inanimate, feminine, neuter),
# plural in two class columns (masculine_personal,
# nonmasculine_personal), seven cases each — plus two separately
# curated noun lists: noun_ids pairs the singular genitive drill,
# noun_ids_plural the nominative-plural drill. They are separate
# because a pair can read naturally in one drill and not the other
# (stary dziadek: "Dziadkowie są starzy" fine, "Potrzebuję starego
# dziadka" odd), and sentences lists the templates its genitive
# pairs read naturally with.
with open("data/adjectives_mvp_sample.json", encoding="utf-8") as f:
    ADJECTIVES = json.load(f)

# Culture items are the fourth content type: reading pages (a poem,
# a song, a person) whose own text becomes their quiz. Each item
# carries its text, an English glossary of its words (linked to
# noun records where they exist) and BLANKS: lines of the text with
# one word removed — the dictionary form stays in the hint, the
# exact text form is the answer. The quiz is generated from the
# item, so the reading and its questions can never drift apart.
with open("data/culture_mvp_sample.json", encoding="utf-8") as f:
    CULTURE = json.load(f)

# Ordinals are the fifth content type, and the time drill's
# vocabulary. 1-31 covers dates too (May 31st), but telling
# time only ever needs 1-24, in the feminine (pierwsza, druga
# godzina...). Each record carries the three gender cells the
# time patterns and the coming date drills need: masculine
# nominative/genitive/locative, feminine nominative/genitive/
# locative (genitive == locative, the whole reason o + time
# phrases will be free later), neuter nominative/genitive.
# Compounds (dwudziesty pierwszy) carry their parts so the
# composition is checkable, not just asserted.
with open("data/ordinals_mvp_sample.json", encoding="utf-8") as f:
    ORDINALS = json.load(f)
ORDINALS_BY_NUM = {o["num"]: o for o in ORDINALS}

# Dictation entries are the sixth content type: short texts the
# user never reads — they HEAR the text (the browser's speech
# synthesis), write out what they heard, then check their writing
# against the real words one by one. The text still comes from
# the server, the way a quiz's answers do: the page itself ships
# without it, and fetches it from /api/dictation/<slug> when the
# browser needs it to read aloud.
with open("data/dictation_mvp_sample.json", encoding="utf-8") as f:
    DICTATION = json.load(f)

# Vocab sentences are the seventh content type and the vocab
# builder's authored layer: one blank per sentence, typed with the
# properly declined form. A word WITH sentences always serves them
# (every one of them on the introduction round, one random pick on
# a review); a word WITHOUT any falls back to the drill engine —
# a random frame the engine itself says fits the word, so the case
# and number come from a real sentence, never from a coin flip
# over cells the word might not even have (singular-only words
# never draw plural exercises). The same protocol now covers all
# three kinds: the noun file, plus a verb file (answers carry the
# conjugated form; the tense field says which of the record's two
# tenses the sentence lives in) and an adjective file (case and
# number name the agreement cell; noun_id names the agreed noun).
with open("data/vocab_sentences_nouns_mvp_sample.json", encoding="utf-8") as f:
    VOCAB_SENTENCES = json.load(f)
VOCAB_BY_NOUN = {}
for _s in VOCAB_SENTENCES:
    VOCAB_BY_NOUN.setdefault(_s["noun_id"], []).append(_s)

with open("data/vocab_sentences_verbs_mvp_sample.json", encoding="utf-8") as f:
    VERB_SENTENCES = json.load(f)
VOCAB_BY_VERB = {}
for _s in VERB_SENTENCES:
    VOCAB_BY_VERB.setdefault(_s["verb_id"], []).append(_s)

with open("data/vocab_sentences_adjectives_mvp_sample.json", encoding="utf-8") as f:
    ADJ_SENTENCES = json.load(f)
VOCAB_BY_ADJ = {}
for _s in ADJ_SENTENCES:
    VOCAB_BY_ADJ.setdefault(_s["adjective_id"], []).append(_s)

# Sentence templates the adjective drills use. The noun arrives
# already declined, right after the blank, so the blank is only
# ever the adjective: "Nie mam ___ samochodu."
ADJ_SENTENCES = {
    "nie-mam": ("Nie mam", "."),
    "potrzebuje": ("Potrzebuję", "."),
}

# Noun genders map onto the adjective table's singular columns:
# masculine PERSONS and animals share the general masculine column
# (their singular adjectives never differ), inanimate masculines
# take their own. (The genitive adjective never distinguishes
# masculine animacy — the two masculine columns hold identical
# genitive forms — but other cells do, e.g. the accusative.)
ADJ_GENDERS = {
    "masculine_personal": "masculine",
    "masculine_animate": "masculine",
    "masculine_inanimate": "masculine_inanimate",
    "feminine": "feminine",
    "neuter": "neuter",
}

# Present-tense persons, in canonical order. The prompt shows the
# plain label (on covers on/ona/ono, oni covers oni/one: the forms
# never differ in the present tense).
PERSONS = ["ja", "ty", "on", "my", "wy", "oni"]

# The data's gender field uses the 5-class Polish system
# (męskoosobowy / męskozwierzęcy / męskonieżywotny / żeński /
# nijaki): masculine_personal covers PERSONS, masculine_animate
# covers ANIMALS only. Personhood, not animacy, governs the
# masculine plural endings (koledzy vs psy), so the
# nominative-plural noun drill can ask for either half of the
# masculine on its own — a plain gender lookup, no tag filtering.
GENDER_TAGS = {
    "feminine":             {"feminine"},
    "masculine":            {"masculine_personal", "masculine_animate",
                             "masculine_inanimate"},
    "masculine_animate":    {"masculine_animate"},
    "masculine_inanimate":  {"masculine_inanimate"},
    "masculine_personal":    {"masculine_personal"},
    "masculine_nonpersonal": {"masculine_animate", "masculine_inanimate"},
    "neuter":               {"neuter"},
}

QUIZ_SIZE = 10
QUIZZES = {}

# Vocab deck sessions: like QUIZZES, the answers live in this
# server-side registry, keyed by session id — the payload the
# browser fetches carries the sentences but never the answers,
# and only /api/vocab/answer can tell right from wrong.
VOCAB_SESSIONS = {}
VOCAB_SESSION_SIZE = 20        # cards per session, due cards first
VOCAB_NEW_PER_SESSION = 10     # new words introduced per session
VOCAB_REVIEW_SIZE = 10         # cards per review drill, most overdue first
VOCAB_PARADIGM_CELLS = 3       # blanked paradigm cells per new card
VOCAB_VERB_REVIEW_BLANKS = 5   # blanked conjugation cells per verb-review card
VOCAB_VERB_REVIEW_SIZE = 5     # verbs per verb-review drill
VOCAB_NOUN_REVIEW_BLANKS = 5   # blanked declension cells per noun-review card
VOCAB_NOUN_REVIEW_SIZE = 5     # nouns per noun-review drill

# The deck's three parts of speech. SRS state, the session
# protocol and the SM-2 ladder are identical for all of them; only
# the card payloads (what the introduction shows) and the plan
# builders (which exercises a card walks) differ per kind.
VOCAB_KINDS = ("noun", "verb", "adjective")

# The user's level (settings page) is a CEFR ceiling: while one is
# set, a word joins a quiz only if its CEFR label sits at or below
# it. Words still carrying "TODO" (awaiting a manual label) can't
# prove they qualify, so they wait until labeled, the same rule the
# retired frequency-rank ceiling applied to unranked words.
CEFR_ORDER = {level: i for i, level in enumerate(settings.CEFR_LEVELS)}


def cefr_fits(cefr, level):
    """True if a word with this CEFR label is inside the included set.
    level is a comma-separated list ("A1,A2,B1") as normalized by
    settings.expand_level; None/'' means no limit."""
    if not level:
        return True
    return cefr in level.split(",")


DIFF_ORDER = {d: i for i, d in enumerate(settings.DIFFICULTY_LEVELS)}


def diff_fits(difficulty, ceiling):
    """True if a sentence of this difficulty is served under this
    ceiling: A serves only A sentences, B serves A+B, C serves A+B+C.
    Records written before the field existed read as "A"."""
    return DIFF_ORDER.get(difficulty, 0) <= DIFF_ORDER[ceiling]


# Review picks one authored sentence per word. Higher-difficulty
# sentences are weighted up, so at ceiling C the literary C sentences
# come up more often than the plain A ones (A=1, B=2, C=3).
DIFF_WEIGHTS = {"A": 1, "B": 2, "C": 3}

def _pick_review_sentence(authored):
    weights = [DIFF_WEIGHTS.get(s.get("difficulty", "A"), 1) for s in authored]
    return random.choices(authored, weights=weights, k=1)[0]


def normalize(s):
    """Canonical form for comparing answers.

    NFD decomposition splits accented letters into base + combining
    mark, so dropping marks strips ALL Polish diacritics in one pass.
    """
    s = unicodedata.normalize("NFD", s.strip().lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    # ł (and Ł, now lowercased) has no NFD decomposition, so it
    # survives the mark-stripping pass; map it by hand.
    s = s.replace("ł", "l")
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


def _make_q(qtype, hint, english, before, after, label):
    """The question scaffold every drill builder returns: the same
    shape for nouns, verbs, adjectives, culture and time, so
    drill.html needs no per-kind rendering path."""
    return {
        "id": uuid.uuid4().hex,
        "type": qtype,
        "noun": hint,
        "english": english,
        "before": before,
        "after": after,
        "label": label,
    }


def _make_key(accepted, answer, sentence):
    """The server-side answer key registered per question id: every
    accepted form, the primary answer, the full sentence."""
    return {
        "accepted": accepted,
        "answer": answer,
        "sentence": sentence,
    }


def _sample_pool(pool, n=3):
    """Draw up to n distinct distractors from a pool."""
    return random.sample(pool, min(n, len(pool)))


def _add_choice_options(q, answer, distractors):
    """Attach shuffled options to a choice question: the answer plus
    the given distractors."""
    q["options"] = random.sample([answer] + distractors,
                                 len([answer] + distractors))


def _reflexive_accepted(answer, suffix, full):
    """Accepted forms for a reflexive verb question: the bare form,
    plus the full form with the particle when there is one."""
    accepted = [answer]
    if suffix:
        accepted.append(full)
    return accepted


def _build_questions(items, make, qtype_fn=None):
    """Build one question per item, alternating choice/type by index
    (or via qtype_fn), collecting questions and their answer keys."""
    questions, key = [], {}
    for i, item in enumerate(items):
        qtype = qtype_fn(i) if qtype_fn else ("choice" if i % 2 == 0 else "type")
        question, answer_key = make(item, qtype)
        questions.append(question)
        key[question["id"]] = answer_key
    return questions, key


def _register_quiz(questions, key):
    quiz_id = uuid.uuid4().hex
    QUIZZES[quiz_id] = key
    return jsonify({"quiz_id": quiz_id, "questions": questions})


def build_question(noun, frame, qtype):
    case = frame["case"]
    number = frame.get("number", "singular")
    forms = forms_for(noun, case, number)
    if not forms:
        return None
    answer = forms[0]

    q = _make_q(qtype, noun["noun"], noun["english"],
                frame["before"], frame["after"], frame["label"])
    if qtype == "choice":
        # Distractors: any noun that fits this frame, not just this
        # quiz's nouns — so even a thin quiz gets plausible options.
        pool = [n for n in NOUNS
                if n["id"] != noun["id"] and frame_accepts(frame, n)]
        if len(pool) < 3:
            pool = [n for n in NOUNS if n["id"] != noun["id"]]
        wrong = [forms_for(n, case, number)[0]
                 for n in _sample_pool(pool)
                 if forms_for(n, case, number)]
        _add_choice_options(q, answer, wrong)
    return q, _make_key(forms, answer, sentence_for(frame, answer))


def verb_drillable(verb):
    """False for the 3rd-person-only verbs (pattern group G10:
    boleć, dziać się, padać). Their personal forms exist in the
    data but are marginal, and a (ja) ___ prompt would teach
    nobody anything, so they stay in the data and out of drills."""
    return not (verb.get("pattern") or "").startswith("G10")


def split_reflexive(verb, form):
    """(bare form, suffix shown after the blank). Always-reflexive
    verbs store forms WITH the particle (uczę się); the drill puts
    the particle outside the blank — (ja) ___ się — so the answer
    drills the conjugated stem. Typed answers accept both
    spellings."""
    if verb.get("reflexive") == "always" and form.endswith(" się"):
        return form[:-len(" się")], " się"
    return form, ""


# Person+gender prompts for the past tense: the Polish past agrees
# with the subject's person AND gender, so (ja, m) zrobiłem but
# (ja, f) zrobiłam, (my, m) zrobiliśmy but (my, f) zrobiłyśmy. The
# marginal 1st/2nd person neuter forms (kochałom, kochałoś) exist
# in the data but stay out of the drill. Tuples are
# (prompt, sentence person, past block, gender cell).
PAST_COMBOS = [
    ("ja, m", "ja", "s1", "m"), ("ja, f", "ja", "s1", "f"),
    ("ty, m", "ty", "s2", "m"), ("ty, f", "ty", "s2", "f"),
    ("on", "on", "s3", "m"), ("ona", "ona", "s3", "f"),
    ("ono", "ono", "s3", "n"),
    ("my, m", "my", "p1", "vr"), ("my, f", "my", "p1", "nv"),
    ("wy, m", "wy", "p2", "vr"), ("wy, f", "wy", "p2", "nv"),
    ("oni", "oni", "p3", "vr"), ("one", "one", "p3", "nv"),
]

# The verb drill tags. "future" serves the perfective records'
# stored future (the pair's simple future); the imperfectives'
# compound future (będę robić / robiłem) is a derived form and is
# deliberately not drilled yet.
VERB_TENSES = ("present", "future", "past", "imperative")


def build_verb_question(verb, person, qtype, tense="present"):
    """One conjugation question: (ja) ___ for robić (present) or
    zagrać (future — the perfective's "present" forms ARE the
    pair's future).

    Reuses the noun question's shape (before/after/noun/english/
    label) so drill.html needs no separate rendering path. The hint
    shows ONLY the tested verb — robić here, zrobić on the future
    drill — never the aspect pair. Pairing the two in the hint made
    it ambiguous which aspect's forms to type (tańczyłem or
    zatańczyłem?); aspect itself is taught in the reference pages,
    not in the prompt.
    """
    forms = verb[tense]
    answer, suffix = split_reflexive(verb, forms[person])
    # "future simple", not "future tense": this drill serves only
    # the perfective records' forms (zrobię, czas przyszły
    # prosty). The compound future (będę robić, czas przyszły
    # złożony) is a separate later grammar point and saying just
    # "future" made it unclear which one was being asked for.
    label = "future simple" if tense == "future" else tense + " tense"
    q = _make_q(qtype, verb["verb"], verb["english"],
                "(" + person + ")", suffix, label)
    if qtype == "choice":
        # Distractors are the SAME verb's other persons: telling
        # robimy from robisz is the skill, not telling robić from
        # czytać.
        pool = []
        for p, f in forms.items():
            if p != person:
                bare, _ = split_reflexive(verb, f)
                pool.append(bare)
        _add_choice_options(q, answer, _sample_pool(pool))
    full = forms[person]
    sentence = person[0].upper() + person[1:] + " " + full + "."
    return q, _make_key(_reflexive_accepted(answer, suffix, full),
                       answer, sentence)


def build_verb_past_question(verb, combo, qtype):
    """One past-tense question: (ja, m) ___ zrobiłem for zagrać.

    The past is gendered, so the prompt carries the gender.
    Distractors are the same verb's other person/gender forms:
    telling zrobiłem from zrobiłam is the skill.
    """
    prompt, person, block, cell = combo
    flat = {c[0]: verb["past"][c[2]][c[3]] for c in PAST_COMBOS}
    full = flat[prompt]
    answer, suffix = split_reflexive(verb, full)
    q = _make_q(qtype, verb["verb"], verb["english"],
                "(" + prompt + ")", suffix, "past tense")
    if qtype == "choice":
        pool = []
        for k, f in flat.items():
            if k != prompt and f != full and f not in pool:
                bare, _ = split_reflexive(verb, f)
                pool.append(bare)
        _add_choice_options(q, answer, _sample_pool(pool))
    sentence = (person[0].upper() + person[1:] + " " + full + ".")
    return q, _make_key(_reflexive_accepted(answer, suffix, full),
                       answer, sentence)


def build_verb_imperative_question(verb, qtype):
    """One imperative question: (ty) ___! → zagraj. The 2nd person
    singular is the drilled form; the 1p/2p imperatives (zagrajmy,
    zagrajcie) are the same-verb distractors."""
    imp = verb["imperative"]
    full = imp["ty"]
    answer, suffix = split_reflexive(verb, full)
    q = _make_q(qtype, verb["verb"], verb["english"],
                "(ty)", suffix + "!", "imperative")
    if qtype == "choice":
        pool = []
        for p in ("my", "wy"):
            bare, _ = split_reflexive(verb, imp[p])
            pool.append(bare)
        _add_choice_options(q, answer, pool)
    sentence = full[0].upper() + full[1:] + "!"
    return q, _make_key(_reflexive_accepted(answer, suffix, full),
                       answer, sentence)


def adj_plural_column(noun):
    """Which plural column of the adjective table this noun takes.

    The whole lesson of the nominative-plural drill: the adjective
    has one plural shape for masculine PERSONS (koledzy są nowi)
    and another for everything else — animals (psy są nowe),
    feminines, neuters, even the person-tagged dziecko (dzieci są
    małe). Personhood lives in the noun's gender field itself now
    (masculine_personal), so this is a plain lookup.
    """
    if noun["gender"] == "masculine_personal":
        return "masculine_personal"
    return "nonmasculine_personal"


def build_adjective_question(adj, noun, sentence_id, qtype, plural=False):
    """One adjective-agreement question, in either drill.

    Singular (genitive): Nie mam ___ samochodu. The noun arrives
    already declined, right after the blank, so the blank is only
    ever the adjective; the answer is its genitive, agreeing with
    the noun's gender: that whole lesson. The prompt shows the
    nominative pair (nowy samochód), so knowing the noun's gender
    is the skill being drilled, not something the sentence gives
    away.

    Plural (nominative): Samochody są ___. The noun arrives as the
    nominative-plural subject of "są"; the answer is the
    adjective's nominative plural, whose lesson is the
    masculine-personal split (Koledzy są nowi, Psy są nowe). The
    prompt still shows the singular nominative pair (nowy kolega).
    No demonstrative: ci/te would leak the answer. And the singular
    nominative is never drilled — it IS the hint form.
    """
    if plural:
        column = adj_plural_column(noun)
        forms = adj["declensions"]["plural"][column]["nominative"]
        answer = forms[0]
        noun_pl = noun["declensions"]["plural"]["nominative"][0]
        sg = ADJ_GENDERS[noun["gender"]]
        q = _make_q(qtype,
                    adj["declensions"]["singular"][sg]["nominative"][0] + " " + noun["noun"],
                    adj["english"] + " " + noun["english"],
                    noun_pl + " są", ".", "nominative plural agreement")
        if qtype == "choice":
            # Distractors are the SAME adjective's other real forms:
            # the singular nominatives plus the other plural column.
            # Telling nowi from nowe — or from the nowy/nowa the
            # hint shows — is the agreement skill.
            pool = []
            for col in ("masculine", "masculine_inanimate", "feminine", "neuter"):
                for form in adj["declensions"]["singular"][col]["nominative"]:
                    if form != answer and form not in pool:
                        pool.append(form)
            for col in ("masculine_personal", "nonmasculine_personal"):
                for form in adj["declensions"]["plural"][col]["nominative"]:
                    if form != answer and form not in pool:
                        pool.append(form)
            _add_choice_options(q, answer, _sample_pool(pool))
        sentence = noun_pl[0].upper() + noun_pl[1:] + " są " + answer + "."
        return q, _make_key(forms, answer, sentence)

    g = ADJ_GENDERS[noun["gender"]]
    answer = adj["declensions"]["singular"][g]["genitive"][0]
    noun_gen = noun["declensions"]["singular"]["genitive"][0]
    before, after = ADJ_SENTENCES[sentence_id]
    q = _make_q(qtype,
                adj["declensions"]["singular"][g]["nominative"][0] + " " + noun["noun"],
                adj["english"] + " " + noun["english"],
                before, noun_gen + after, "genitive agreement")
    if qtype == "choice":
        # Distractors are the SAME adjective's wrong endings:
        # telling nowego from nowej is the agreement skill, not
        # telling nowy from dobry.
        pool = []
        for gk in ("masculine", "masculine_inanimate", "feminine", "neuter"):
            for case in ("genitive", "nominative"):
                for form in adj["declensions"]["singular"][gk][case]:
                    if form != answer and form not in pool:
                        pool.append(form)
        _add_choice_options(q, answer, _sample_pool(pool))
    sentence = before + " " + answer + " " + noun_gen + after
    return q, _make_key(adj["declensions"]["singular"][g]["genitive"],
                         answer, sentence)


def _adjective_quiz(tags, number):
    """Shared machinery for both adjective drills (api_quiz
    dispatches here): pair every adjective with its curated nouns —
    noun_ids for the singular genitive, noun_ids_plural for the
    nominative plural — honor the level ceiling through BOTH the
    adjective's and the paired noun's CEFR labels, spread the
    questions across adjectives and across answer shapes, and
    register the quiz."""
    if number == "plural":
        pair_key, noun_case, noun_number = "noun_ids_plural", "nominative", "plural"
    else:
        pair_key, noun_case, noun_number = "noun_ids", "genitive", "singular"

    level = settings.get_settings(db.get_db(), session["user_id"])["level"]
    by_id = {n["id"]: n for n in NOUNS}
    pool = []
    for adj in ADJECTIVES:
        fitting = []
        for nid in adj.get(pair_key, []):
            noun = by_id.get(nid)
            if noun is None or not forms_for(noun, noun_case, noun_number):
                continue
            if level and not (cefr_fits(noun.get("cefr"), level)
                              and cefr_fits(adj.get("cefr"), level)):
                continue
            fitting.append(noun)
        if fitting:
            random.shuffle(fitting)
            pool.append([adj, fitting])

    if not pool:
        return jsonify({"error": "no adjective pair fits this level"}), 400

    # Round-robin across adjectives so ten questions reach ten
    # different ones instead of draining one adjective's nouns.
    # Each pick prefers a noun whose answer shape hasn't been served
    # yet — gender columns in the singular, plural classes in the
    # plural — so one quiz covers masculine, feminine and neuter
    # endings (or BOTH plural classes) instead of, say, ten
    # masculines; otherwise every answer ends in -ego and the choice
    # questions can be solved by suffix alone, without reading the
    # noun.
    def shape(noun):
        if number == "plural":
            return adj_plural_column(noun)
        return ADJ_GENDERS[noun["gender"]]

    random.shuffle(pool)
    picked = []
    served = set()
    while len(picked) < QUIZ_SIZE and any(f for _, f in pool):
        for group in pool:
            if group[1] and len(picked) < QUIZ_SIZE:
                adj, fitting = group
                chosen = next(
                    (n for n in fitting if shape(n) not in served),
                    fitting[-1])
                fitting.remove(chosen)
                served.add(shape(chosen))
                picked.append((adj, chosen))

    def make(item, qtype):
        adj, noun, sentence_id = item
        return build_adjective_question(adj, noun, sentence_id, qtype,
                                        plural=(number == "plural"))
    items = []
    for i, (adj, noun) in enumerate(picked):
        if number == "plural":
            items.append((adj, noun, None))
        else:
            choices = adj.get("sentences") or ["nie-mam"]
            items.append((adj, noun, choices[i % len(choices)]))
    questions, key = _build_questions(items, make)
    return _register_quiz(questions, key)


def build_culture_question(item, blank, qtype):
    """One culture-quiz question: a line of the text with one word
    removed — the same before/after shape the noun drills use, so
    drill.html needs no separate rendering path. The hint shows the
    dictionary form (the base the answer is built from), exactly
    like a noun drill: (hairdresser: fryzjer) → fryzjera. The answer
    is the exact form the text uses."""
    answer = blank["answer"]
    q = _make_q(qtype, blank["word"], blank["english"], blank["before"],
                blank.get("after") or "", "form from the text")
    if qtype == "choice":
        # Distractors are curated per blank: real forms of the same
        # word that fit other cases — telling fryzjera from
        # fryzjerowi is the skill, not telling fryzjer from ser.
        _add_choice_options(q, answer, blank["options"])
    # A blank linked to a noun record accepts every form of that
    # noun's cell (dual forms included); unlinked words (verbs,
    # diminutives, rare words, the poem's one archaic form) accept
    # only the exact text form.
    accepted = [answer]
    if blank.get("noun_id") is not None and blank.get("case"):
        noun = next((n for n in NOUNS if n["id"] == blank["noun_id"]), None)
        if noun:
            accepted = forms_for(noun, blank["case"],
                                 blank.get("number") or "singular") or [answer]
    return q, _make_key(accepted, answer, sentence_for(q, answer))


def _culture_quiz(item):
    """Ten fill-in-the-blank questions drawn from one culture item:
    a line of its text with a word missing, the dictionary form in
    the hint, the exact text form as the answer. Choice and type
    alternate like every other drill; the quiz samples the item's
    blanks, so ten questions never rhyme into a pattern."""
    blanks = random.sample(item["blanks"],
                           min(QUIZ_SIZE, len(item["blanks"])))
    random.shuffle(blanks)
    questions, key = _build_questions(
        blanks, lambda blank, qtype: build_culture_question(item, blank, qtype))
    return _register_quiz(questions, key)



# --- telling the time (która godzina?) ---
# Minutes move in five-minute steps, the way Poles actually say
# them; the quiz samples only these buckets, never odd minutes.
TIME_BUCKETS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]
TIME_MINUTES = {
    5: "pięć", 10: "dziesięć", 15: "kwadrans", 20: "dwadzieścia",
    25: "dwadzieścia pięć", 35: "dwadzieścia pięć", 40: "dwadzieścia",
    45: "kwadrans", 50: "dziesięć", 55: "pięć",
}

# Minutes for the o-pattern (o której godzinie?): AT a time always
# reads its minutes PAST the hour — o piątej dziesięć (5:10), o
# dziewiątej czterdzieści pięć (9:45) — never the po/za/wpół do/do
# arithmetic of telling the time. So the plain cardinals cover
# every bucket, and the quarter is piętnaście, not kwadrans.
TIME_O_MINUTES = {
    5: "pięć", 10: "dziesięć", 15: "piętnaście", 20: "dwadzieścia",
    25: "dwadzieścia pięć", 30: "trzydzieści", 35: "trzydzieści pięć",
    40: "czterdzieści", 45: "czterdzieści pięć", 50: "pięćdziesiąt",
    55: "pięćdziesiąt pięć",
}


def hour_forms(hour, case):
    """The hour word(s) a time expression needs, in the case its
    pattern asks for: the nominative for "Jest piąta" and "za pięć
    szósta", the genitive for "po piątej", "wpół do szóstej" and
    "pięć do szóstej" (the feminine genitive and locative are one
    form). Midnight and noon are nouns, not ordinals: północ and
    południe come first with the ordinal accepted alongside — and
    południe has no genitive special on purpose: "pięć po
    dwunastej", never "pięć po południu" (that phrase means "in
    the afternoon"). Hours run 0-24: the 24-hour style (Jest
    trzynasta) is the taught answer for 13-23 with the 12-hour
    twin (Jest pierwsza) accepted alongside; 24 itself stays
    dwudziesta czwarta, because its twin dwunasta is noon, not
    midnight."""
    col = "nominative" if case == "nominative" else "genitive"
    forms = []
    if hour == 0:
        forms.append("północ" if col == "nominative" else "północy")
        hour = 24                     # the 24-hour style of midnight
    elif hour == 12 and col == "nominative":
        forms.append("południe")
    forms.append(ORDINALS_BY_NUM[hour]["forms"]["feminine"][col])
    if 13 <= hour <= 23:
        forms.append(ORDINALS_BY_NUM[hour - 12]["forms"]["feminine"][col])
    return forms


def _hour_traps(target, target_case, accepted):
    """Three wrong hour words for a choice question: the same hour
    in the OTHER case first (the case lesson), then the
    neighbouring hours in both (the arithmetic lesson). Every
    accepted form (the 12-hour twins included) stays out."""
    other = "genitive" if target_case == "nominative" else "nominative"
    traps = []
    for form in hour_forms(target, other):
        if form not in accepted and form not in traps:
            traps.append(form)
    step = 1
    while len(traps) < 3 and step <= 24:
        for h in ((target - step) % 24, (target + step) % 24):
            for c in ("nominative", "genitive"):
                for form in hour_forms(h, c):
                    if form not in accepted and form not in traps:
                        traps.append(form)
        step += 1
    return traps[:3]


def build_time_question(hour, minute, direction, qtype, at=False):
    """One time question, in either direction.

    Telling the time (at=False), "pl" (digital -> Polish): the
    scaffold is a clock reading (13:15) and the blank is the hour
    word, case included — the pattern decides it: Jest trzynasta
    (nominative), Jest kwadrans po trzynastej (genitive), Jest
    wpół do czternastej (genitive), Jest za kwadrans czternasta
    (nominative), Jest kwadrans do czternastej (genitive). "za"
    and "do" are both primary, so minutes-to-the-hour alternate
    between them.

    At what time (at=True, "o której godzinie?"): o + the feminine
    locative, the minutes read plainly past the hour — o pierwszej
    (1:00), o piątej dziesięć (5:10), o dziewiątej czterdzieści
    pięć (9:45). Noon is o dwunastej (never o południu, the phrase
    that means "in the afternoon"); midnight is o północy. The
    blank is the hour word, case included.

    "en" (Polish -> digital): the scaffold is the whole Polish
    sentence, and the blank in parentheses is the clock reading.
    Choice only: telling 13:15 from 13:45 is a reading exercise,
    not a spelling one."""
    if at:
        accepted = hour_forms(hour, "locative")
        answer = accepted[0]
        minutes = " " + TIME_O_MINUTES[minute] if minute else ""
        sentence = "O " + answer + minutes + "."
        if direction == "en":
            digital = f"{hour}:{minute:02d}"
            if minute == 0:
                wrong = [f"{(hour + 1) % 24}:00", f"{(hour - 1) % 24}:00",
                         f"{(hour + 12) % 24}:00"]
            else:
                # The mirrored reading (5:10 vs 5:50) is the real trap:
                # reading backwards is the skill here, not spelling.
                wrong = [f"{hour}:{60 - minute:02d}",
                         f"{(hour + 1) % 24}:{minute:02d}",
                         f"{(hour - 1) % 24}:{minute:02d}"]
            q = _make_q(qtype, "O której godzinie?", "time",
                        "O " + answer + minutes + " (", ")", "read the clock")
            q["options"] = random.sample([digital] + wrong, 4)
            return q, _make_key([digital], digital,
                                "O " + answer + minutes + " (" + digital + ").")
        q = _make_q(qtype, f"{hour}:{minute:02d}", "time", "O",
                    TIME_O_MINUTES[minute] + "." if minute else ".",
                    "o + locative (at what time)")
        if qtype == "choice":
            # The same traps as telling the time: o piątej vs o piąta
            # is the case lesson, o piątej vs o szóstej the arithmetic.
            q["options"] = random.sample(
                [answer] + _hour_traps(hour, "locative", accepted), 4)
            return q, _make_key(accepted, answer, sentence)

    if minute == 0:
        family, target, target_case = "onhour", hour, "nominative"
        pattern = "Jest"
    elif minute < 30:
        family, target, target_case = "po", hour, "genitive"
        pattern = "Jest " + TIME_MINUTES[minute] + " po"
    elif minute == 30:
        # wpół do always looks forward, even at 23:30 -> 24
        family, target, target_case = "wpol", hour + 1, "genitive"
        pattern = "Jest wpół do"
    elif random.choice([True, False]):
        family, target, target_case = "za", hour + 1, "nominative"
        pattern = "Jest za " + TIME_MINUTES[60 - minute]
    else:
        family, target, target_case = "do", hour + 1, "genitive"
        pattern = "Jest " + TIME_MINUTES[60 - minute] + " do"
    labels = {
        "onhour": "on the hour",
        "po": "po + genitive",
        "wpol": "wpół do + genitive",
        "za": "za + nominative",
        "do": "do + genitive",
    }
    accepted = hour_forms(target, target_case)
    answer = accepted[0]

    if direction == "en":
        base = pattern + " " + answer
        digital = f"{hour}:{minute:02d}"
        if minute == 0:
            wrong = [f"{(hour + 1) % 24}:00", f"{(hour - 1) % 24}:00",
                     f"{(hour + 12) % 24}:00"]
        elif minute == 30:
            wrong = [f"{(hour + 1) % 24}:30", f"{(hour - 1) % 24}:30",
                     f"{hour}:00"]
        else:
            wrong = [f"{hour}:{60 - minute:02d}",
                     f"{(hour + 1) % 24}:{minute:02d}",
                     f"{(hour - 1) % 24}:{minute:02d}"]
        q = _make_q(qtype, "Która godzina?", "time",
                    base + " (", ")", "read the clock")
        q["options"] = random.sample([digital] + wrong, 4)
        return q, _make_key([digital], digital, base + " (" + digital + ").")

    q = _make_q(qtype, f"{hour}:{minute:02d}", "time",
                pattern, ".", labels[family])
    sentence = pattern + " " + answer + "."
    if qtype == "choice":
        # Traps are the same hour in the OTHER case plus the
        # neighbouring hours in both: telling "po trzynastej" from
        # "po trzynasta" is the case lesson, telling it from
        # "czternastej" is the arithmetic lesson.
        q["options"] = random.sample(
            [answer] + _hour_traps(target, target_case, accepted), 4)
    return q, _make_key(accepted, answer, sentence)


def _time_quiz(tags, at=False):
    """Ten time questions drawn from all 24 hours and the five-minute
    buckets. at=False: telling the time — on the hour, po, wpół do, za
    and do. at=True: at what time (o której godzinie?), o + locative
    with the minutes read plainly past the hour. No level ceiling
    either way: the ordinals aren't CEFR-labeled words, and reading
    a clock isn't vocabulary. Most questions go digital -> Polish
    (typing the pattern's case, or choosing it from traps); every
    third goes Polish -> digital, choice only."""
    combos = [(h, m) for h in range(24) for m in TIME_BUCKETS]
    picked = random.sample(combos, QUIZ_SIZE)

    def make(item, qtype):
        h, m, direction = item
        return build_time_question(h, m, direction, qtype, at=at)

    items = [(h, m, "en" if i % 3 == 2 else "pl")
             for i, (h, m) in enumerate(picked)]

    def qtype_fn(i):
        return "choice" if (i % 3 == 2 or i % 2 == 0) else "type"

    questions, key = _build_questions(items, make, qtype_fn)
    return _register_quiz(questions, key)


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
      - "culture,<slug>" selects the reading-based quiz of that
        culture item (fill-in-the-blank questions quoting its text)
      - "time" selects the telling-the-time quiz (clock readings
        to Polish patterns and back); "time,o" the at-what-time
        quiz (o + locative)
      - "plural" selects the plural frames (and plural answer forms);
        without it only singular frames are served
      - a gender tag filters nouns; masculine_personal /
        masculine_nonpersonal split the masculine by personhood
        (the split that governs the plural endings: koledzy vs psy)
      - anything else filters frames (verbs, prepositions, negation)
    A noun is only ever paired with a frame it makes sense in.
    """
    tags = [t.strip() for t in request.args.get("tags", "").split(",") if t.strip()]

    # The time quizzes are the fifth question shape: reading a
    # clock, not declining a noun. They branch off before
    # everything else because the tag list is closed on purpose
    # (a test section): "time" alone and "time,o" are the drills,
    # anything else 400s — including combinations that other
    # branches would happily claim.
    if "time" in tags:
        if set(tags) == {"time"}:
            return _time_quiz(tags)
        if set(tags) == {"time", "o"}:
            return _time_quiz(tags, at=True)
        return jsonify({"error": "the time drill takes no other tags yet"}), 400

    # The verb quizzes are a different question shape (conjugation,
    # not case), so they branch off before any of the noun
    # machinery. Four tenses share one branch: "present" drills the
    # imperfective records, "future" the perfective records (their
    # stored future), "past" the gendered past of whichever records
    # have it, "imperative" the 2sg forms. The CEFR ceiling applies
    # here too; asking for two tenses at once is a 400.
    tense = next((t for t in VERB_TENSES if t in tags), None)
    if tense is not None:
        if len([t for t in VERB_TENSES if t in tags]) > 1:
            return jsonify({"error": "one verb tense per drill"}), 400
        if tense == "present":
            verbs = [v for v in VERBS
                     if v["aspect"] == "imperfective" and verb_drillable(v)]
        elif tense == "future":
            verbs = [v for v in VERBS if v["aspect"] == "perfective"]
        elif tense == "past":
            verbs = [v for v in VERBS
                     if "past" in v and verb_drillable(v)]
        else:   # imperative
            verbs = [v for v in VERBS
                     if (v.get("imperative") or {}).get("ty")
                     and verb_drillable(v)]
        for t in tags:
            if t in ("regular", "irregular"):
                verbs = [v for v in verbs if v.get("class") == t]
        level = settings.get_settings(db.get_db(), session["user_id"])["level"]
        if level:
            verbs = [v for v in verbs if cefr_fits(v.get("cefr"), level)]
        if not verbs:
            return jsonify({"error": "no verbs match those tags"}), 400

        picked = random.sample(verbs, min(QUIZ_SIZE, len(verbs)))
        questions, key = [], {}
        for i, verb in enumerate(picked):
            qtype = "choice" if i % 2 == 0 else "type"
            if tense in ("present", "future"):
                person = random.choice(PERSONS)
                question, answer_key = build_verb_question(
                    verb, person, qtype, tense)
            elif tense == "past":
                combo = random.choice(PAST_COMBOS)
                question, answer_key = build_verb_past_question(
                    verb, combo, qtype)
            else:
                question, answer_key = build_verb_imperative_question(
                    verb, qtype)
            questions.append(question)
            key[question["id"]] = answer_key

        quiz_id = uuid.uuid4().hex
        QUIZZES[quiz_id] = key
        return jsonify({"quiz_id": quiz_id, "questions": questions})

    # The culture quiz is the fourth question shape: reading-based.
    # ?tags=culture,<slug> picks the item; the quiz quotes its text.
    # The tag list is closed on purpose (a test section): an unknown
    # slug, "culture" alone or extra tags all 400.
    if "culture" in tags:
        slug = next((t for t in tags if t != "culture"), None)
        item = next((c for c in CULTURE if c["slug"] == slug), None)
        if (item is None or len(tags) != 2
                or set(tags) != {"culture", slug}):
            return jsonify({"error": "unknown culture item"}), 400
        return _culture_quiz(item)

    # The adjective drills are the third question shape: agreement,
    # not declension. Like the verbs they branch off before the
    # noun/frame machinery — but each question still pairs the
    # adjective with one of its curated nouns, whose CEFR labels
    # are honored exactly like in noun quizzes. Two drills exist:
    # the singular genitive (?tags=genitive,adjectives) and the
    # nominative plural (?tags=nominative,plural,adjectives). The
    # tag lists are
    # closed on purpose (a test section): gender filters and every
    # other case 400 for now.
    if "adjectives" in tags:
        case = next((t for t in tags if t in
                     ("nominative", "genitive", "dative", "accusative",
                      "instrumental", "locative", "vocative")), "genitive")
        if case == "genitive" and set(tags) <= {"genitive", "adjectives"}:
            return _adjective_quiz(tags, "singular")
        if case == "nominative" and set(tags) <= {"nominative", "plural", "adjectives"}:
            return _adjective_quiz(tags, "plural")
        return jsonify({"error": "adjective drills exist only for the singular genitive and the nominative plural so far"}), 400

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
        # masculine_personal / masculine_nonpersonal are genders
        # in the data now, so plain set union does the personhood
        # split (koledzy vs psy) — the same field
        # adj_plural_column reads, so this drill and the adjective
        # drills can never disagree about which nouns are
        # "masculine personal".
        allowed = set().union(*(GENDER_TAGS[t] for t in gender_tags))
        nouns = [n for n in NOUNS if n["gender"] in allowed]

    # The user's level is a CEFR ceiling: only words labeled at or
    # below it may appear. A word still carrying "TODO" can't prove
    # it qualifies, so it's out while any level is set.
    level = settings.get_settings(db.get_db(), session["user_id"])["level"]
    if level:
        nouns = [n for n in nouns if cefr_fits(n.get("cefr"), level)]

    # A noun joins the quiz only if it actually HAS the cell the
    # frame asks for: singular-only nouns (mleko, miłość) are real
    # in the singular drills but have nothing to give a plural one.
    # Without this check they'd be picked and then skipped by
    # build_question, silently shrinking plural quizzes.
    usable = [n for n in nouns
              if forms_for(n, case, "plural" if plural else "singular")
              and any(frame_accepts(f, n) for f in frames)]
    if not usable:
        return jsonify({"error": "no noun fits these frames"}), 400

    picked = random.sample(usable, min(QUIZ_SIZE, len(usable)))

    def make(item, qtype):
        noun, frame = item
        return build_question(noun, frame, qtype)

    items = []
    for noun in picked:
        fitting = [f for f in frames if frame_accepts(f, noun)]
        items.append((noun, random.choice(fitting)))
    # build_question can still return None (empty cell): skip those
    questions, key = [], {}
    for i, item in enumerate(items):
        qtype = "choice" if i % 2 == 0 else "type"
        built = make(item, qtype)
        if not built:
            continue
        question, answer_key = built
        questions.append(question)
        key[question["id"]] = answer_key
    return _register_quiz(questions, key)


def _record_daily(conn, user_id, today, correct):
    """Fact 2: something was answered today."""
    conn.execute(
        "INSERT INTO daily_activity (user_id, day, answered, correct)"
        " VALUES (?, ?, 1, ?)"
        " ON CONFLICT(user_id, day) DO UPDATE SET"
        "  answered = answered + 1, correct = correct + excluded.correct",
        (user_id, today, int(correct)),
    )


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
    today = date.today().isoformat()

    # Drill answers are activity only: they earn points and count
    # toward the day below, but the SRS (vocab_cards) is updated
    # exclusively by the vocab tab's own drills.
    _record_daily(conn, user_id, today, correct)

    conn.commit()
    return jsonify({
        "correct": correct,
        "answer": entry["answer"],
        "sentence": entry["sentence"],
    })


def _deck_size():
    """Every word in the vocab deck, all three parts of speech."""
    return len(NOUNS) + len(VERBS) + len(ADJECTIVES)


@app.get("/api/progress")
def api_progress():
    return jsonify(progress.get_progress(
        db.get_db(), session["user_id"], _deck_size()))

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
    "genitive,adjectives":   "references/genitive_adjectives.html",
    "nominative,adjectives":        "references/nominative_adjectives.html",
    "nominative,plural,adjectives":  "references/nominative_adjectives.html",
    "nominative,plural":                       "references/nominative_plural.html",
    "nominative,plural,masculine":              "references/nominative_plural.html",
    "nominative,plural,masculine_personal":     "references/nominative_masculine_personal.html",
    "nominative,plural,masculine_nonpersonal":  "references/nominative_masculine_nonpersonal.html",
    "nominative,plural,feminine":              "references/nominative_feminine.html",
    "nominative,plural,neuter":                "references/nominative_neuter.html",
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
    "vocative":              "references/vocative_all.html",
    "vocative,feminine":     "references/vocative_feminine.html",
    "vocative,masculine":    "references/vocative_masculine.html",
    "vocative,plural":       "references/vocative_plural.html",
    "present":               "references/present_all.html",
    "present,regular":       "references/present_all.html",
    "present,irregular":     "references/present_all.html",
    "future":                "references/future_all.html",
    "future,regular":        "references/future_all.html",
    "future,irregular":      "references/future_all.html",
    "past":                  "references/past_all.html",
    "past,regular":          "references/past_all.html",
    "past,irregular":        "references/past_all.html",
    "imperative":            "references/imperative_all.html",
    "imperative,regular":    "references/imperative_all.html",
    "imperative,irregular":  "references/imperative_all.html",
    "time":                 "references/time.html",
    "time,o":               "references/time_o.html",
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
# route into drill.html (title, Polish tag, subtitle word). One
# pair per tense, so the same page serves all four verb drills.
VERB_META = {
    "present":   ("Present tense",  "czas teraźniejszy"),
    "future":    ("Future simple",  "czas przyszły prosty"),
    "past":      ("Past tense",     "czas przeszły"),
    "imperative": ("Imperative",    "tryb rozkazujący"),
}

# The time drill rides the same metadata route into drill.html
# (title, the Polish question it answers). The o-drill has its
# own pair: it answers a different question (when?) with its own
# pattern (o + locative).
TIME_META = ("Telling time", "która godzina?")
O_TIME_META = ("At what time", "o której godzinie?")


@app.get("/drill")
def drill():
    # No quiz data in the page: the template fetches from /api/quiz.
    # The reference panel and the case labels, though, are picked
    # here so the page always matches the ?tags= in the URL.
    raw_tags = [t.strip() for t in
                request.args.get("tags", "genitive").split(",") if t.strip()]
    tags = ",".join(raw_tags)
    culture_item = None
    if raw_tags and raw_tags[0] == "culture":
        # A culture drill rides the same page, but its "reference
        # material" is the text itself — the reading and the quiz
        # can never drift apart.
        slug = raw_tags[1] if len(raw_tags) > 1 else None
        culture_item = next((c for c in CULTURE if c["slug"] == slug), None)
        if culture_item:
            case_en, case_pl = culture_item["title"], "kultura"
        else:
            case_en, case_pl = "Culture", "kultura"
        ref = "references/culture_text.html"
    else:
        verb_tag = next((t for t in VERB_TENSES if t in raw_tags), None)
        if verb_tag is not None:
            case_en, case_pl = VERB_META[verb_tag]
        elif "time" in raw_tags:
            case_en, case_pl = O_TIME_META if "o" in raw_tags else TIME_META
        else:
            case = next((t for t in raw_tags if t in CASE_META), "genitive")
            case_en, case_pl = CASE_META[case]
        ref = REFERENCE_TEMPLATES.get(tags, "references/TODO.html")
    return render_template("drill.html", ref_template=ref,
                           case_en=case_en, case_pl=case_pl,
                           culture_item=culture_item)


@app.get("/culture/<slug>")
def culture_page(slug):
    """One culture item: the text, a glossary and a door into the
    quiz generated from it."""
    item = next((c for c in CULTURE if c["slug"] == slug), None)
    if item is None:
        return redirect("/")
    return render_template("culture.html", item=item)


@app.get("/dictation/<slug>")
def dictation_page(slug):
    """One dictation entry: listen, write, check. The page carries
    the entry's title and description but NOT its text; the
    browser fetches that from /api/dictation/<slug> when it needs
    to read the entry aloud."""
    item = next((d for d in DICTATION if d["slug"] == slug), None)
    if item is None:
        return redirect("/")
    return render_template("dictation.html", slug=item["slug"],
                           title=item["title"],
                           subtitle=item["subtitle"],
                           blurb=item["blurb"],
                           level=item["level"],
                           word_count=sum(len(p.split()) for p in item["paragraphs"]))


@app.get("/api/dictation/<slug>")
def api_dictation(slug):
    """The dictation entry itself: its paragraphs (what the browser
    reads aloud and checks the writing against) and its
    translation. The word-by-word check runs client-side, so this
    is the one place the exercise's text crosses the wire."""
    item = next((d for d in DICTATION if d["slug"] == slug), None)
    if item is None:
        return jsonify({"error": "unknown dictation entry"}), 404
    return jsonify(item)


# --- the vocab deck (słownik): spaced repetition ---
# Anki meets the app: every word in the current vocab list — noun,
# verb or adjective — is a card, all three kinds in one deck. New
# cards arrive as an introduction (meaning plus the word's own
# paradigm: the noun declension table, the verb's tense forms, the
# adjective's agreement columns) followed by their exercises;
# reviews ask for one form from memory. Nouns with authored
# sentences serve them; the rest fall back to the drill engine.
# Verbs drill their aspect's own tense (present for imperfectives,
# the simple future for perfectives); adjectives drill agreement
# with their curated noun pairs. Scheduling is the same SM-2 with
# day granularity and binary grading for all kinds — the exercise
# itself is the grade — and the SRS state lives in vocab_cards,
# keyed (user_id, kind, word_id).

def _vocab_next_interval(interval, ease, correct):
    """SM-2 with day granularity and binary grading. A miss empties
    the card back to a one-day interval and dents the ease factor
    (floored at 1.3, as in SM-2); a pass walks the ladder — first
    success one day, second three, every later one the interval
    times the ease factor."""
    if not correct:
        return 1, max(1.3, ease - 0.2)
    if interval <= 0:
        return 1, ease
    if interval == 1:
        return 3, ease
    return max(1, round(interval * ease)), ease


def _vocab_finalize_card(conn, user_id, kind, word_id, correct, now):
    """Apply one finished card to the SRS table; return the
    scheduling facts the browser shows (next due date, interval).
    Rows are keyed (user_id, kind, word_id) — one schedule per
    word per part of speech."""
    row = conn.execute(
        "SELECT interval, ease, reps, lapses FROM vocab_cards"
        " WHERE user_id = ? AND kind = ? AND word_id = ?",
        (user_id, kind, word_id)).fetchone()
    if row is None:
        interval, ease, reps, lapses = 0, 2.5, 0, 0
    else:
        interval, ease = row["interval"], row["ease"]
        reps, lapses = row["reps"], row["lapses"]
    new_interval, new_ease = _vocab_next_interval(interval, ease, correct)
    if correct:
        reps += 1
    else:
        reps, lapses = 0, lapses + 1
    due = (date.today() + timedelta(days=new_interval)).isoformat()
    conn.execute(
        "INSERT INTO vocab_cards"
        " (user_id, kind, word_id, due, interval, ease, reps, lapses, last_seen)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        " ON CONFLICT(user_id, kind, word_id) DO UPDATE SET"
        "  due=excluded.due, interval=excluded.interval,"
        "  ease=excluded.ease, reps=excluded.reps,"
        "  lapses=excluded.lapses, last_seen=excluded.last_seen",
        (user_id, kind, word_id, due, new_interval, new_ease, reps,
         lapses, now))
    return {"due": due, "interval": new_interval}


VOCAB_CASES = ["nominative", "genitive", "dative", "accusative",
               "instrumental", "locative", "vocative"]


def _paradigm_plans(cells, start_idx):
    """Paradigm-test exercises for a new card: each picked cell becomes
    one exercise, blanked in the word's table on the exercise screen.
    cells are (cell_key, label, forms) — the payload carries only the
    cell's location, never the forms; those stay in the registry key."""
    plans = []
    for i, (cell_key, label, forms) in enumerate(cells, start_idx):
        payload = {
            "idx": i,
            "paradigm": {"cell": cell_key},
            "before": "",
            "after": "",
            "label": label,
            "placeholder": "type the form…",
            "audio": None,
        }
        key = {
            "accepted": forms,
            "answer": forms[0],
            "sentence": forms[0],
        }
        plans.append((payload, key))
    return plans


TENSE_LABELS = {"present": "present tense", "future": "future simple",
                "past": "past tense", "imperative": "imperative",
                "conditional": "conditional"}


def _sentence_plan(s, label, placeholder):
    """One authored vocab sentence -> (payload, key): the browser gets
    the blank's surroundings, the session registry keeps the answers."""
    return ({
        "idx": s["idx"],
        "before": s["sentence"].split("___")[0],
        "after": s["sentence"].split("___")[1],
        "label": label,
        "placeholder": placeholder,
        "audio": s.get("audio"),
        "translation": s.get("translation"),
        "source": s.get("source"),
    }, {
        "accepted": s["answers"],
        "answer": s["answers"][0],
        "sentence": s["sentence"].replace("___", s["answers"][0]),
    })


def _authored_plans(authored, is_new, label_fn, placeholder_fn):
    """All of a word's authored sentences on a new card, one weighted
    random pick on a review."""
    chosen = authored if is_new else [_pick_review_sentence(authored)]
    return [_sentence_plan(s, label_fn(s), placeholder_fn(s)) for s in chosen]


def _maybe_paradigm(plans, is_new, cells_fn):
    """A new card also gets a paradigm test: a few blanked cells of
    its own table. cells_fn is only called for a new card, so the
    RNG stream is unchanged on reviews."""
    if is_new:
        cells = cells_fn()
        picked = random.sample(cells, min(VOCAB_PARADIGM_CELLS, len(cells)))
        plans += _paradigm_plans(picked, len(plans) + 1)
    return plans


def _vocab_noun_plan(noun, is_new, max_diff="A"):
    """One noun card's exercises: payloads for the browser, answer
    keys for the session registry. A word with authored sentences
    serves them — all of them on the introduction round, one
    random pick on a review, filtered to the user's difficulty
    ceiling; a word without (eligible) sentences falls back to the
    drill engine, a random frame that fits it, so the case and
    number come from a real sentence (and never from cells the
    word doesn't have). A new card also gets a paradigm test:
    a few blanked cells of its own declension table."""
    authored = [s for s in VOCAB_BY_NOUN.get(noun["id"], [])
                if diff_fits(s.get("difficulty", "A"), max_diff)]
    plans = []
    if authored:
        plans += _authored_plans(
            authored, is_new,
            lambda s: s["case"] + " " + s["number"],
            lambda s: "type the " + s["case"] + "…")
    else:
        fitting = [f for f in FRAMES
                   if forms_for(noun, f["case"], f.get("number", "singular"))
                   and frame_accepts(f, noun)]
        if not fitting:
            return []   # nothing sensible to ask: the word sits this round out
        frame = random.choice(fitting)
        built = build_question(noun, frame, "type")
        if not built:
            return []
        q, key = built
        payload = {
            "idx": 1,
            "before": q["before"],
            "after": q["after"],
            "label": q["label"],
            "placeholder": "type the " + frame["case"] + "…",
            "audio": None,
        }
        plans.append((payload, key))
    def noun_cells():
        cells = [(f"{number}:{case}", f"{case} {number}",
                  noun["declensions"][number].get(case) or [])
                 for number in ("singular", "plural")
                 for case in VOCAB_CASES]
        return [c for c in cells if c[2]]
    return _maybe_paradigm(plans, is_new, noun_cells)


def _vocab_verb_plan(verb, is_new, max_diff="A"):
    """One verb card's exercises, from the record's MAIN tense by
    default: the present for imperfectives, the simple future for
    perfectives. Past / imperative / conditional sentences join at
    higher difficulty ceilings (see the ladder in add_vocab_sentences).
    Authored sentences come first, under the same protocol the
    nouns follow (all on the introduction round, one random pick
    on a review, filtered to the user's difficulty ceiling); a verb
    without any eligible falls back to the conjugation drill, TWO
    different persons for a new card, one for a review.
    The hint always shows the tested verb alone (the single-verb
    hint policy the drills settled on). A new card also gets a
    paradigm test: a few blanked cells of its own conjugation."""
    authored = [s for s in VOCAB_BY_VERB.get(verb["id"], [])
                if diff_fits(s.get("difficulty", "A"), max_diff)]
    plans = []
    if authored:
        plans += _authored_plans(
            authored, is_new,
            lambda s: TENSE_LABELS[s["tense"]],
            lambda s: "type the conjugated form…")
    else:
        tense = "future" if verb["aspect"] == "perfective" else "present"
        count = 2 if is_new else 1
        persons = random.sample(PERSONS, count)
        for i, person in enumerate(persons, 1):
            q, key = build_verb_question(verb, person, "type", tense)
            plans.append(({
                "idx": i,
                "before": q["before"],
                "after": q["after"],
                "label": q["label"],
                "placeholder": "type the conjugated form…",
                "audio": None,
            }, key))
    def verb_cells():
        tense = "future" if verb["aspect"] == "perfective" else "present"
        forms = verb[tense]
        persons = random.sample(PERSONS, min(VOCAB_PARADIGM_CELLS, len(PERSONS)))
        return [(f"{tense}:{p}", f"{p} · {tense}", [forms[p]]) for p in persons]
    return _maybe_paradigm(plans, is_new, verb_cells)


def _vocab_verb_review_plan(verb, max_diff="A"):
    """The verb-review drill: the verb's own conjugation with
    VOCAB_VERB_REVIEW_BLANKS cells blanked, one paradigm exercise per
    blank. Which fields are fair game follows the sentence difficulty
    ladder: ceiling A blanks the main tense only (present for
    imperfectives, future simple for perfectives), B adds past and
    imperative, C adds conditional, adverbial participles and the
    gerund (always included when present; active/passive participles
    are not tested for now). Cell keys are
    "tense:person", "past:s:g"-style, "imperative:ty", or the bare
    field name; the browser maps them onto the tables."""
    tense = "future" if verb["aspect"] == "perfective" else "present"
    forms = verb[tense]
    cells = [(f"{tense}:{p}", f"{p} · {tense}", [forms[p]])
             for p in PERSONS if forms.get(p)]
    S_LABEL = {"s1": "ja", "s2": "ty", "s3": "on/ona/ono",
               "p1": "my", "p2": "wy", "p3": "oni"}
    def gendered(prefix, block):
        out = []
        for s in ("s1", "s2", "s3", "p1", "p2", "p3"):
            for g, cell in (block.get(s) or {}).items():
                f = cell if isinstance(cell, list) else [cell]
                if f:
                    out.append((f"{prefix}:{s}:{g}",
                                f"{prefix} · {S_LABEL[s]} · {g}", f))
        return out
    if diff_fits("B", max_diff):
        cells += gendered("past", verb.get("past") or {})
        for p in ("ty", "my", "wy"):
            cell = (verb.get("imperative") or {}).get(p)
            f = cell if isinstance(cell, list) else ([cell] if cell else [])
            if f:
                cells.append((f"imperative:{p}", f"imperative · {p}", f))
    if diff_fits("C", max_diff):
        cells += gendered("conditional", verb.get("conditional") or {})
        # participles are viewable in the peek but not tested for now;
        # the gerund is always kept (guaranteed below)
        for key, label in (("adverbial_participle", "adverbial participle"),
                           ("adverbial_participle_anterior", "anterior participle"),
                           ("gerund", "gerund")):
            f = verb.get(key) or []
            if f:
                cells.append((key, label, f))
    # Sample VOCAB_VERB_REVIEW_BLANKS cells, but guarantee the level's
    # new fields actually appear: at B at least one past/imperative
    # cell, at C also one conditional and one non-tense form
    # (participle/gerund) when the record carries them.
    picked = []
    main = [c for c in cells if c[0].startswith(tense + ":")]
    rest = [c for c in cells if not c[0].startswith(tense + ":")]
    if diff_fits("B", max_diff):
        extra = [c for c in rest if c[0].startswith(("past:", "imperative:"))]
        if extra and len(picked) < VOCAB_VERB_REVIEW_BLANKS:
            picked.append(random.choice(extra))
    if diff_fits("C", max_diff):
        cond = [c for c in rest if c[0].startswith("conditional:")]
        if cond and len(picked) < VOCAB_VERB_REVIEW_BLANKS:
            picked.append(random.choice(cond))
        # the gerund is always one of the blanks when the record has one
        ger = [c for c in rest if c[0] == "gerund"]
        if ger and len(picked) < VOCAB_VERB_REVIEW_BLANKS:
            picked.append(ger[0])
        else:
            forms = [c for c in rest
                     if not c[0].startswith(("past:", "imperative:", "conditional:", "gerund"))]
            if forms and len(picked) < VOCAB_VERB_REVIEW_BLANKS:
                picked.append(random.choice(forms))
    pool = [c for c in cells if c not in picked]
    picked += random.sample(pool, min(VOCAB_VERB_REVIEW_BLANKS - len(picked), len(pool)))
    return _paradigm_plans(picked, 1)


def _flatten_forms(x):
    """All string forms inside a paradigm block (lists of forms,
    nested person/gender dicts, ...)."""
    out = []
    def walk(v):
        if isinstance(v, list):
            out.extend(f for f in v if isinstance(f, str))
        elif isinstance(v, dict):
            for sub in v.values():
                walk(sub)
    walk(x)
    return out


def _vocab_distractor_pool(kind, word):
    """Every form the word itself carries, for choice distractors —
    the options then differ in FORM (case, number, person, tense), not
    in word, which is what makes them plausible."""
    if kind in ("noun", "adjective"):
        return _flatten_forms(word["declensions"])
    forms = []
    for t in VERB_TENSES + ("conditional",):
        if isinstance(word.get(t), dict):
            forms += _flatten_forms(word[t])
    for key in ("participle_active", "participle_passive",
                "adverbial_participle", "adverbial_participle_anterior",
                "gerund"):
        if word.get(key):
            forms += _flatten_forms(word[key])
    return forms


def _vocab_sentence_review_card(kind, wid, noun_by_id, verb_by_id,
                                adj_by_id, max_diff="A"):
    """One seen word's sentence-review card: a single authored sentence
    (weighted pick, exactly like the review drill) rendered as MULTIPLE
    CHOICE — the answer plus up to three distractors drawn from the
    word's own paradigm. Words without an eligible authored sentence
    sit this round out (there is no fallback frame for a sentence
    review). The registry key is unchanged, so /api/vocab/answer grades
    the picked option like a typed one and schedules the card the same
    way."""
    if kind == "noun":
        word = noun_by_id[wid]
        authored = [s for s in VOCAB_BY_NOUN.get(wid, [])
                    if diff_fits(s.get("difficulty", "A"), max_diff)]
        label_fn = lambda s: s["case"] + " " + s["number"]
    elif kind == "verb":
        word = verb_by_id[wid]
        authored = [s for s in VOCAB_BY_VERB.get(wid, [])
                    if diff_fits(s.get("difficulty", "A"), max_diff)]
        label_fn = lambda s: TENSE_LABELS[s["tense"]]
    else:
        word = adj_by_id[wid]
        authored = [s for s in VOCAB_BY_ADJ.get(wid, [])
                    if diff_fits(s.get("difficulty", "A"), max_diff)]
        label_fn = lambda s: s["case"] + " " + s["number"]
    if not authored:
        return None
    s = _pick_review_sentence(authored)
    payload, key = _sentence_plan(s, label_fn(s), "pick the form…")
    accepted_norm = {normalize(a) for a in s["answers"]}
    pool = {}
    for f in _vocab_distractor_pool(kind, word):
        n = normalize(f)
        if n not in accepted_norm and n not in pool:
            pool[n] = f
    payload["type"] = "choice"
    _add_choice_options(payload, s["answers"][0],
                        _sample_pool(list(pool.values()), 3))
    if kind == "noun":
        card = {
            "kind": "noun", "word_id": wid,
            "word": word["noun"], "english": word["english"],
            "gender": word["gender"], "cefr": word.get("cefr"),
            "new": False, "declensions": word["declensions"],
            "exercises": [payload],
        }
    elif kind == "verb":
        tense = "future" if word["aspect"] == "perfective" else "present"
        card = {
            "kind": "verb", "word_id": wid,
            "word": word["verb"], "english": word["english"],
            "aspect": word["aspect"],
            "partner": word.get("perfective") or word.get("imperfective"),
            "cefr": word.get("cefr"), "new": False,
            "tense": tense, "forms": word[tense],
            "all_forms": {t: word[t] for t in VERB_TENSES + ("conditional",)
                          if isinstance(word.get(t), dict)},
            "exercises": [payload],
        }
    else:
        card = {
            "kind": "adjective", "word_id": wid,
            "word": word["adjective"], "english": word["english"],
            "cefr": word.get("cefr"), "new": False,
            "declensions": word["declensions"],
            "exercises": [payload],
        }
    entry = {
        "mode": "sentence-review", "new": False,
        "exercises": {payload["idx"]: key},
        "answered": {}, "all_correct": True,
    }
    return card, entry


def _vocab_noun_review_plan(noun, max_diff="A"):
    """The noun-review drill: the noun's own declension with
    VOCAB_NOUN_REVIEW_BLANKS cells blanked, one paradigm exercise per
    blank. All case x number cells the record carries are fair game
    at every difficulty ceiling — unlike verbs, nouns have no tense
    ladder, so the sentence-level setting does not gate the cells.
    Cell keys are "singular:genitive"-style; the browser maps them onto
    the declension table."""
    cells = [(f"{number}:{case}", f"{case} {number}",
              noun["declensions"][number].get(case) or [])
             for number in ("singular", "plural")
             for case in VOCAB_CASES]
    cells = [c for c in cells if c[2]]
    picked = random.sample(cells, min(VOCAB_NOUN_REVIEW_BLANKS, len(cells)))
    return _paradigm_plans(picked, 1)


def _vocab_adj_plan(adj, is_new, noun_by_id, max_diff="A"):
    """One adjective card's exercises: agreement with its curated
    nouns — the singular genitive ("Nie mam ___ samochodu.") and
    the nominative plural ("Samochody są ___."), the two shapes
    the adjective drills already teach. Authored sentences come
    first, under the same protocol the nouns follow (all on the
    introduction round, one random pick on a review); an adjective
    without any falls back to the agreement drill: a new card gets
    one of each shape when both sides have a fitting pair (the
    same differ-within-a-card pedagogy the nouns follow), otherwise
    two of what fits; a review asks for one. Pairs whose noun sits
    above the CEFR ceiling sit out, exactly like in the drills.
    A new card also gets a paradigm test: a few blanked cells of
    its own agreement table."""
    authored = [s for s in VOCAB_BY_ADJ.get(adj["id"], [])
                if diff_fits(s.get("difficulty", "A"), max_diff)]
    plans = []
    if authored:
        plans += _authored_plans(
            authored, is_new,
            lambda s: s["case"] + " " + s["number"],
            lambda s: "type the " + s["case"] + "…")
    else:
        pairs = []
        for nid in adj.get("noun_ids", []):
            noun = noun_by_id.get(nid)
            if noun and forms_for(noun, "genitive", "singular"):
                pairs.append((noun, False))
        for nid in adj.get("noun_ids_plural", []):
            noun = noun_by_id.get(nid)
            if noun and forms_for(noun, "nominative", "plural"):
                pairs.append((noun, True))
        if not pairs:
            return []    # no noun fits the ceiling: the word sits this round out
        singulars = [p for p in pairs if not p[1]]
        plurals = [p for p in pairs if p[1]]
        if is_new:
            if singulars and plurals:
                chosen = [random.choice(singulars), random.choice(plurals)]
            elif len(pairs) >= 2:
                chosen = random.sample(pairs, 2)
            else:
                chosen = pairs[:]
        else:
            chosen = [random.choice(pairs)]
        for i, (noun, plural) in enumerate(chosen, 1):
            if plural:
                q, key = build_adjective_question(adj, noun, None, "type",
                                                  plural=True)
                placeholder = "type the plural adjective…"
            else:
                choices = adj.get("sentences") or ["nie-mam"]
                q, key = build_adjective_question(adj, noun,
                                                  random.choice(choices), "type")
                placeholder = "type the genitive adjective…"
            plans.append(({
                "idx": i,
                "before": q["before"],
                "after": q["after"],
                "label": q["label"],
                "placeholder": placeholder,
                "audio": None,
            }, key))
    def adj_cells():
        sg_cols = ["masculine", "masculine_inanimate", "feminine", "neuter"]
        pl_cols = ["masculine_personal", "nonmasculine_personal"]
        cells = []
        for number, cols in (("singular", sg_cols), ("plural", pl_cols)):
            for col in cols:
                for case in VOCAB_CASES:
                    forms = (adj["declensions"].get(number, {})
                             .get(col, {}).get(case) or [])
                    if forms:
                        cells.append((f"{number}:{col}:{case}",
                                      f"{case} {number} {col}", forms))
        return cells
    return _maybe_paradigm(plans, is_new, adj_cells)


def _vocab_build_card(kind, wid, is_new, noun_by_id, verb_by_id,
                      adj_by_id, mode, max_diff="A"):
    """One picked word's card payload for the browser plus its
    answer-key entry for the session registry. Returns None when the
    word has no sensible exercise this round (it sits out). Shared by
    the day's session and the review drill; mode rides on the
    registry entry so /api/vocab/answer knows which rules apply.
    max_diff is the user's sentence difficulty ceiling."""
    if kind == "noun":
        word = noun_by_id[wid]
        plans = _vocab_noun_plan(word, is_new, max_diff)
        if not plans:
            return None
        # Every card ships the full paradigm: the introduction
        # shows the whole table up front, and from the exercise
        # screen it is one click away. The toggle starts
        # closed, so a review is still recalled from memory
        # first — the peek is a study aid, not an auto-reveal.
        card = {
            "kind": "noun", "word_id": wid,
            "word": word["noun"], "english": word["english"],
            "gender": word["gender"],
            "cefr": word.get("cefr"), "new": is_new,
            "declensions": word["declensions"],
            "exercises": [p for p, _ in plans],
        }
        if is_new:
            card["tags"] = word["tags"]
            card["band"] = word.get("frequency_band")
    elif kind == "verb":
        word = verb_by_id[wid]
        plans = _vocab_verb_plan(word, is_new, max_diff)
        tense = "future" if word["aspect"] == "perfective" else "present"
        card = {
            "kind": "verb", "word_id": wid,
            "word": word["verb"], "english": word["english"],
            "aspect": word["aspect"],
            "partner": word.get("perfective") or word.get("imperfective"),
            "cefr": word.get("cefr"), "new": is_new,
            "tense": tense,
            "forms": word[tense],
            # every tense the record carries, so the peek can show the
            # table behind a past/imperative exercise too
            "all_forms": {t: word[t] for t in VERB_TENSES + ("conditional",)
                          if isinstance(word.get(t), dict)},
            "exercises": [p for p, _ in plans],
        }
    else:
        word = adj_by_id[wid]
        plans = _vocab_adj_plan(word, is_new, noun_by_id, max_diff)
        if not plans:
            return None
        card = {
            "kind": "adjective", "word_id": wid,
            "word": word["adjective"], "english": word["english"],
            "cefr": word.get("cefr"), "new": is_new,
            "declensions": word["declensions"],
            "exercises": [p for p, _ in plans],
        }
    entry = {
        "mode": mode,
        "new": is_new,
        "exercises": {p["idx"]: k for p, k in plans},
        "answered": {},
        "all_correct": True,
    }
    return card, entry


@app.get("/vocab")
def vocab_page():
    """The vocab builder: spaced repetition over the whole deck —
    nouns, verbs and adjectives together. The page ships no data;
    the browser fetches the day's session from
    /api/vocab/session (or the review drill from
    /api/vocab/review)."""
    return render_template("vocab.html")


@app.get("/api/vocab/session")
def api_vocab_session():
    """The day's spaced-repetition session across the whole deck —
    nouns, verbs and adjectives in one pile. Due cards come first
    (most overdue first), then new words: the three kinds
    interleave round-robin, so a session meets all of them. Nouns
    arrive by frequency rank (the language's own order), verbs and
    adjectives by CEFR then id — they carry no rank. The response
    carries the cards and their exercises but never the answers;
    those stay in VOCAB_SESSIONS, exactly the way QUIZZES holds a
    quiz's answers."""
    user_id = session["user_id"]
    conn = db.get_db()
    s = settings.get_settings(conn, user_id)
    level = s["level"]
    max_diff = s["sentence_level"]

    nouns = [n for n in NOUNS if not level or cefr_fits(n.get("cefr"), level)]
    verbs = [v for v in VERBS
             if (not level or cefr_fits(v.get("cefr"), level))
             and verb_drillable(v)]
    adjectives = [a for a in ADJECTIVES
                  if not level or cefr_fits(a.get("cefr"), level)]
    noun_by_id = {n["id"]: n for n in nouns}
    verb_by_id = {v["id"]: v for v in verbs}
    adj_by_id = {a["id"]: a for a in adjectives}

    rows = conn.execute(
        "SELECT kind, word_id, due, interval FROM vocab_cards"
        " WHERE user_id = ?", (user_id,)).fetchall()
    in_deck = ({("noun", n["id"]) for n in nouns}
               | {("verb", v["id"]) for v in verbs}
               | {("adjective", a["id"]) for a in adjectives})
    cards = {(r["kind"], r["word_id"]): r for r in rows
             if (r["kind"], r["word_id"]) in in_deck}
    today = date.today().isoformat()

    due_keys = sorted(
        ((kind, wid) for (kind, wid), r in cards.items() if r["due"] <= today),
        key=lambda kw: (cards[kw]["due"], kw[0], kw[1]))

    def new_queue(kind, by_id, order):
        return [(kind, wid) for wid in sorted(by_id, key=lambda w: order(by_id[w]))
                if (kind, wid) not in cards]

    queues = [
        new_queue("noun", noun_by_id,
                  lambda n: (n.get("frequency_rank") is None,
                             n.get("frequency_rank") or 0, n["id"])),
        new_queue("verb", verb_by_id,
                  lambda v: (CEFR_ORDER.get(v.get("cefr"), 99), v["id"])),
        new_queue("adjective", adj_by_id,
                  lambda a: (CEFR_ORDER.get(a.get("cefr"), 99), a["id"])),
    ]
    # Round-robin across the three kinds: noun, verb, adjective,
    # noun, verb... so the day's new words meet all three parts of
    # speech instead of draining one queue at a time.
    new_keys = []
    while len(new_keys) < VOCAB_NEW_PER_SESSION and any(queues):
        for q in queues:
            if q and len(new_keys) < VOCAB_NEW_PER_SESSION:
                new_keys.append(q.pop(0))

    picked = due_keys[:VOCAB_SESSION_SIZE]
    picked += new_keys[:min(VOCAB_NEW_PER_SESSION,
                            VOCAB_SESSION_SIZE - len(picked))]

    cards_payload, registry = [], {}
    for kind, wid in picked:
        is_new = (kind, wid) not in cards
        built = _vocab_build_card(kind, wid, is_new, noun_by_id,
                                  verb_by_id, adj_by_id, "deck", max_diff)
        if not built:
            continue
        card, entry = built
        cards_payload.append(card)
        registry[(kind, wid)] = entry

    session_id = uuid.uuid4().hex
    VOCAB_SESSIONS[session_id] = registry
    return jsonify({
        "session_id": session_id,
        "cards": cards_payload,
        "stats": vocab_counts(conn, user_id),
    })


@app.get("/api/vocab/review")
def api_vocab_review():
    """Free review of the words already in the deck: the user's
    vocab_cards rows intersected with the in-deck set (the CEFR
    ceiling applies, same as the day's session), most overdue first,
    capped at VOCAB_REVIEW_SIZE. Cards are built on the review path
    (one exercise, no introduction) and registered with mode
    "review". Answered cards are scheduled like deck cards, so each
    review rotates the pool. An empty pool is a normal 200 with
    zero cards, not an error."""
    user_id = session["user_id"]
    conn = db.get_db()
    s = settings.get_settings(conn, user_id)
    level = s["level"]
    max_diff = s["sentence_level"]

    nouns = [n for n in NOUNS if not level or cefr_fits(n.get("cefr"), level)]
    verbs = [v for v in VERBS
             if (not level or cefr_fits(v.get("cefr"), level))
             and verb_drillable(v)]
    adjectives = [a for a in ADJECTIVES
                  if not level or cefr_fits(a.get("cefr"), level)]
    noun_by_id = {n["id"]: n for n in nouns}
    verb_by_id = {v["id"]: v for v in verbs}
    adj_by_id = {a["id"]: a for a in adjectives}
    in_deck = ({("noun", n["id"]) for n in nouns}
               | {("verb", v["id"]) for v in verbs}
               | {("adjective", a["id"]) for a in adjectives})

    rows = conn.execute(
        "SELECT kind, word_id, due FROM vocab_cards"
        " WHERE user_id = ?", (user_id,)).fetchall()
    cards = {(r["kind"], r["word_id"]): r for r in rows
             if (r["kind"], r["word_id"]) in in_deck}
    picked = sorted(cards, key=lambda kw: (cards[kw]["due"], kw[0], kw[1]))
    picked = picked[:VOCAB_REVIEW_SIZE]

    cards_payload, registry = [], {}
    for kind, wid in picked:
        built = _vocab_build_card(kind, wid, False, noun_by_id,
                                  verb_by_id, adj_by_id, "review", max_diff)
        if not built:
            continue
        card, entry = built
        cards_payload.append(card)
        registry[(kind, wid)] = entry

    session_id = uuid.uuid4().hex
    VOCAB_SESSIONS[session_id] = registry
    return jsonify({
        "session_id": session_id,
        "mode": "review",
        "cards": cards_payload,
        "stats": {"pool": len(cards)},
    })


@app.get("/api/vocab/verb-review")
def api_vocab_verb_review():
    """Free verb-only review: the seen verbs (the user's vocab_cards
    rows, kind verb, intersected with the in-deck set — the CEFR
    ceiling applies, same as the day's session), most overdue first,
    capped at VOCAB_VERB_REVIEW_SIZE. Every card is a conjugation-paradigm
    drill with VOCAB_VERB_REVIEW_BLANKS cells blanked; which fields
    are blanked follows the sentence-level setting (A: main tense
    only, B: + past + imperative, C: + conditional + adverbial
    participles + gerund; the gerund is always included when present).
    Answers go through /api/vocab/answer and schedule the
    card exactly like the other vocab modes."""
    user_id = session["user_id"]
    conn = db.get_db()
    s = settings.get_settings(conn, user_id)
    level = s["level"]
    max_diff = s["sentence_level"]

    verbs = [v for v in VERBS
             if (not level or cefr_fits(v.get("cefr"), level))
             and verb_drillable(v)]
    verb_by_id = {v["id"]: v for v in verbs}
    in_deck = {v["id"] for v in verbs}

    rows = conn.execute(
        "SELECT word_id, due FROM vocab_cards"
        " WHERE user_id = ? AND kind = 'verb'", (user_id,)).fetchall()
    cards = {r["word_id"]: r for r in rows if r["word_id"] in in_deck}
    picked = sorted(cards, key=lambda wid: (cards[wid]["due"], wid))
    picked = picked[:VOCAB_VERB_REVIEW_SIZE]

    cards_payload, registry = [], {}
    for wid in picked:
        verb = verb_by_id[wid]
        tense = "future" if verb["aspect"] == "perfective" else "present"
        plans = _vocab_verb_review_plan(verb, max_diff)
        all_forms = {t: verb[t] for t in VERB_TENSES + ("conditional",)
                     if isinstance(verb.get(t), dict)}
        # at ceiling C the drill can blank these too, so ship them
        for t in ("participle_active", "participle_passive",
                  "adverbial_participle", "adverbial_participle_anterior",
                  "gerund"):
            if verb.get(t):
                all_forms[t] = verb[t]
        card = {
            "kind": "verb", "word_id": wid,
            "word": verb["verb"], "english": verb["english"],
            "aspect": verb["aspect"],
            "partner": verb.get("perfective") or verb.get("imperfective"),
            "cefr": verb.get("cefr"), "new": False,
            "tense": tense,
            "forms": verb[tense],
            "all_forms": all_forms,
            "exercises": [p for p, _ in plans],
        }
        entry = {
            "mode": "verb-review", "new": False,
            "exercises": {p["idx"]: k for p, k in plans},
            "answered": {}, "all_correct": True,
        }
        cards_payload.append(card)
        registry[("verb", wid)] = entry

    session_id = uuid.uuid4().hex
    VOCAB_SESSIONS[session_id] = registry
    return jsonify({
        "session_id": session_id,
        "mode": "verbs",
        "cards": cards_payload,
        "stats": {"pool": len(cards)},
    })


@app.get("/api/vocab/noun-review")
def api_vocab_noun_review():
    """Free noun-only review: the seen nouns (the user's vocab_cards
    rows, kind noun, intersected with the in-deck set — the CEFR
    ceiling applies, same as the day's session), most overdue first,
    capped at VOCAB_NOUN_REVIEW_SIZE. Every card is a declension-paradigm
    drill with VOCAB_NOUN_REVIEW_BLANKS cells blanked. Answers go
    through /api/vocab/answer and schedule the card exactly like the
    other vocab modes."""
    user_id = session["user_id"]
    conn = db.get_db()
    s = settings.get_settings(conn, user_id)
    level = s["level"]
    max_diff = s["sentence_level"]

    nouns = [n for n in NOUNS if not level or cefr_fits(n.get("cefr"), level)]
    noun_by_id = {n["id"]: n for n in nouns}
    in_deck = {n["id"] for n in nouns}

    rows = conn.execute(
        "SELECT word_id, due FROM vocab_cards"
        " WHERE user_id = ? AND kind = 'noun'", (user_id,)).fetchall()
    cards = {r["word_id"]: r for r in rows if r["word_id"] in in_deck}
    picked = sorted(cards, key=lambda wid: (cards[wid]["due"], wid))
    picked = picked[:VOCAB_NOUN_REVIEW_SIZE]

    cards_payload, registry = [], {}
    for wid in picked:
        noun = noun_by_id[wid]
        plans = _vocab_noun_review_plan(noun, max_diff)
        if not plans:
            continue
        card = {
            "kind": "noun", "word_id": wid,
            "word": noun["noun"], "english": noun["english"],
            "gender": noun["gender"],
            "cefr": noun.get("cefr"), "new": False,
            "declensions": noun["declensions"],
            "exercises": [p for p, _ in plans],
        }
        entry = {
            "mode": "noun-review", "new": False,
            "exercises": {p["idx"]: k for p, k in plans},
            "answered": {}, "all_correct": True,
        }
        cards_payload.append(card)
        registry[("noun", wid)] = entry

    session_id = uuid.uuid4().hex
    VOCAB_SESSIONS[session_id] = registry
    return jsonify({
        "session_id": session_id,
        "mode": "nouns",
        "cards": cards_payload,
        "stats": {"pool": len(cards)},
    })


@app.get("/api/vocab/sentence-review")
def api_vocab_sentence_review():
    """Sentence review in MULTIPLE-CHOICE form: the seen words (the
    user's vocab_cards rows intersected with the in-deck set — the
    CEFR ceiling applies, same as the day's session), most overdue
    first, capped at VOCAB_REVIEW_SIZE. Each card is one authored
    sentence (weighted pick, like the review drill) with the answer plus
    distractors from the word's own paradigm as options; words without
    an eligible sentence sit out. Answers go through
    /api/vocab/answer and schedule the card exactly like the other
    vocab modes."""
    user_id = session["user_id"]
    conn = db.get_db()
    s = settings.get_settings(conn, user_id)
    level = s["level"]
    max_diff = s["sentence_level"]

    nouns = [n for n in NOUNS if not level or cefr_fits(n.get("cefr"), level)]
    verbs = [v for v in VERBS
             if (not level or cefr_fits(v.get("cefr"), level))
             and verb_drillable(v)]
    adjectives = [a for a in ADJECTIVES
                  if not level or cefr_fits(a.get("cefr"), level)]
    noun_by_id = {n["id"]: n for n in nouns}
    verb_by_id = {v["id"]: v for v in verbs}
    adj_by_id = {a["id"]: a for a in adjectives}
    in_deck = ({("noun", n["id"]) for n in nouns}
               | {("verb", v["id"]) for v in verbs}
               | {("adjective", a["id"]) for a in adjectives})

    rows = conn.execute(
        "SELECT kind, word_id, due FROM vocab_cards"
        " WHERE user_id = ?", (user_id,)).fetchall()
    cards = {(r["kind"], r["word_id"]): r for r in rows
             if (r["kind"], r["word_id"]) in in_deck}
    # The cap is on cards SERVED, not on candidates scanned: words
    # without an eligible authored sentence sit out, so walk the whole
    # pool most-overdue-first until the drill is full.
    picked = sorted(cards, key=lambda kw: (cards[kw]["due"], kw[0], kw[1]))

    cards_payload, registry = [], {}
    for kind, wid in picked:
        if len(cards_payload) >= VOCAB_REVIEW_SIZE:
            break
        built = _vocab_sentence_review_card(kind, wid, noun_by_id,
                                           verb_by_id, adj_by_id, max_diff)
        if not built:
            continue
        card, entry = built
        cards_payload.append(card)
        registry[(kind, wid)] = entry

    session_id = uuid.uuid4().hex
    VOCAB_SESSIONS[session_id] = registry
    return jsonify({
        "session_id": session_id,
        "mode": "sentences",
        "cards": cards_payload,
        "stats": {"pool": len(cards)},
    })


@app.post("/api/vocab/answer")
def api_vocab_answer():
    """POST /api/vocab/answer {session_id, kind, word_id, idx,
    response}

    One exercise of one card. Each exercise is answered exactly
    once — a miss reveals the answer, and the schedule IS the
    relearning (tomorrow, on the one-day lapse interval). When the
    card's last exercise is answered the SRS row is written: the
    card's outcome is all-correct-first-try or it isn't. Review
    cards schedule exactly the same way, so a review pass moves the
    card out of the most-overdue end of the review pool."""
    data = request.get_json(silent=True) or {}
    state = VOCAB_SESSIONS.get(data.get("session_id"))
    card = (state or {}).get((data.get("kind"), data.get("word_id")))
    if card is None or data.get("idx") not in card["exercises"]:
        return jsonify({"error": "unknown vocab card or exercise"}), 404
    idx = data["idx"]
    if idx in card["answered"]:
        return jsonify({"error": "this exercise was already answered"}), 400

    key = card["exercises"][idx]
    response = data.get("response", "")
    correct = normalize(response) in (normalize(f) for f in key["accepted"])
    card["answered"][idx] = correct
    if not correct:
        card["all_correct"] = False

    user_id = session["user_id"]
    conn = db.get_db()
    now = datetime.now().isoformat(timespec="seconds")
    today = date.today().isoformat()

    # Vocab answers are the only ones that touch the SRS
    # (vocab_cards, finalized when the card's last exercise is
    # answered); every answer, drill or vocab, counts toward the day.
    _record_daily(conn, user_id, today, correct)

    payload = {
        "correct": correct,
        "answer": key["answer"],
        "sentence": key["sentence"],
    }
    if len(card["answered"]) == len(card["exercises"]):
        # the schedule is written when the card's last exercise is
        # answered, in both modes: a review pass advances the card
        # like a deck pass, so the review pool rotates to fresh words
        sched = _vocab_finalize_card(conn, user_id, data["kind"],
                                     data["word_id"],
                                     card["all_correct"], now)
        payload["card_done"] = True
        payload["next_due"] = sched["due"]
        payload["interval"] = sched["interval"]
        payload["outcome"] = "good" if card["all_correct"] else "again"
    conn.commit()
    return jsonify(payload)


@app.get("/settings")
def settings_page():
    """The one form-driven page: no fetch, a classic form POST.
    Settings are stored facts (the user's own choices), so they go
    straight into user_settings."""
    s = settings.get_settings(db.get_db(), session["user_id"])
    return render_template("settings.html", s=s,
                           total_words=len(NOUNS),
                           cefr_levels=settings.CEFR_LEVELS,
                           difficulty_levels=settings.DIFFICULTY_LEVELS,
                           saved=request.args.get("saved") == "1")


@app.post("/settings")
def settings_save():
    """POST /settings — validate lightly, store, redirect. PRG
    (Post-Redirect-Get): the redirect makes refreshing the page
    re-GET instead of silently re-submitting the form."""
    form = request.form

    # Levels arrive as checkboxes: any subset of CEFR_LEVELS, stored
    # as a JSON array so a single checked box stays distinct from the
    # legacy ceiling rows; nothing checked means no limit.
    levels = [l for l in form.getlist("levels") if l in settings.CEFR_LEVELS]
    level = json.dumps(levels) if levels else None

    # Sentence difficulty ceiling: A serves A, B serves A+B, C serves
    # A+B+C. Anything but a known letter falls back to the default.
    sentence_level = form.get("sentence_level") or ""
    if sentence_level not in settings.DIFFICULTY_LEVELS:
        sentence_level = settings.DEFAULTS["sentence_level"]

    def positive_int(name, fallback):
        # Bad or empty goal fields fall back to their default
        # rather than crashing the save.
        try:
            v = int(form.get(name))
        except (TypeError, ValueError):
            return fallback
        return v if v > 0 else fallback

    settings.save_settings(
        db.get_db(), session["user_id"], level, sentence_level,
        positive_int("daily_goal", settings.DEFAULTS["daily_goal"]),
        positive_int("weekly_goal", settings.DEFAULTS["weekly_goal"]),
        positive_int("monthly_goal", settings.DEFAULTS["monthly_goal"]),
    )
    return redirect("/settings?saved=1")


def vocab_counts(conn, user_id):
    """Deck size and card counts for the vocab deck at the user's level —
    the same numbers /api/vocab/session reports, so the home page and
    the drill always agree."""
    level = settings.get_settings(conn, user_id)["level"]
    nouns = [n for n in NOUNS if not level or cefr_fits(n.get("cefr"), level)]
    verbs = [v for v in VERBS
             if (not level or cefr_fits(v.get("cefr"), level))
             and verb_drillable(v)]
    adjectives = [a for a in ADJECTIVES
                  if not level or cefr_fits(a.get("cefr"), level)]
    deck = len(nouns) + len(verbs) + len(adjectives)
    in_deck = ({("noun", n["id"]) for n in nouns}
               | {("verb", v["id"]) for v in verbs}
               | {("adjective", a["id"]) for a in adjectives})
    rows = conn.execute(
        "SELECT kind, word_id, due FROM vocab_cards WHERE user_id = ?",
        (user_id,)).fetchall()
    card_keys = {(r["kind"], r["word_id"]) for r in rows
                 if (r["kind"], r["word_id"]) in in_deck}
    today = date.today().isoformat()
    due = sum(1 for r in rows
              if (r["kind"], r["word_id"]) in card_keys and r["due"] <= today)
    new = deck - len(card_keys)
    return {"deck": deck, "due": due, "new": new,
            "learning": len(card_keys) - due}


@app.get("/")
def home():
    conn = db.get_db()
    p = progress.get_progress(conn, session["user_id"], _deck_size())
    s = settings.get_settings(conn, session["user_id"])
    v = vocab_counts(conn, session["user_id"])
    return render_template("home.html", p=p, s=s, v=v,
                           words=len(NOUNS), adjectives=len(ADJECTIVES),
                           verbs=len(VERBS), culture=CULTURE,
                           dictation=DICTATION)


if __name__ == "__main__":
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.init_db()
    app.run(debug=True, port=5001)
