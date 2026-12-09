# Polish Grammar Drills

A Flask web app for drilling Polish grammatical cases — started with the
genitive, now also covering the locative, the dative, the accusative, the
instrumental and the vocative — plus adjective agreement drills (genitive
singular, nominative plural) and a nominative plural noun drill
(`To są ___`: koledzy, psy, samochody).
Built as a learning project:
every piece (routing, quiz engine, semantic-fit system) is intentionally
plain and readable.


AI assisted build. Some of the sample questions are a bit akward for now, but
I'll be trying to fix this.


Working on making more logical sentences and adding more grammar references
bit by bit. All sections are currently works in progress. 


Intending to add more sections for grammar and diverse content beyond just
grammar: the homepage is now organized in tabs — **Cases** (the case
drills), **Verbs** (the tense drills: present, future simple, past,
imperative),
**Time** (telling the time now; days of the week, months and date
phrases to follow) and
**Culture** (reading pages whose text becomes their own quiz, starting
with Tuwim's poem *Lokomotywa*, in the public domain since 2024) and
**Vocab** (spaced repetition over the whole deck — nouns, verbs and
adjectives together: due cards first, then new words a few at a time,
plus a free review drill over the words already started).


**Code: MIT** (see [LICENSE](LICENSE)) · **Data: CC BY-SA 3.0** (see
[Data sources & attribution](#data-sources--attribution))

## What it does

- **Fill-in-the-blank drills** in two formats: multiple-choice and
  type-in (diacritics optional — the server normalizes answers).
- **Plural drills**: quantity words and prepositions with plural
  nouns (`kilo jabłek`, `w dwóch miastach`, `o wielu podróżach`),
  and the nominative plural itself (`To są ___` — `koledzy`, `psy`,
  `samochody`), drillable per gender and by masculine personhood
  (`masculine_personal` vs `masculine_nonpersonal`).
- **Semantic fit**: every question pairs a noun with a sentence frame it
  actually makes sense in (you will never see "bez studentki"). Frames
  filter nouns by semantic tags, a curated allowlist, or exclusions.
- **Server-side answer checking**: `/api/quiz` serves questions without
  answers; only `POST /api/answer` ever says right or wrong, and records
  the result in SQLite as facts (per-word progress and daily activity).
- **Case-aware pages**: one drill page serves every case; the home page
  links into it (`/drill?tags=locative,feminine`).
- **Reference panels**: each drill has a "📖 Reference" chip with an
  explanations panel matched to that drill.
- **Audio**: sentences are read aloud with the browser's built-in
  `speechSynthesis` (pl-PL voice), with a replay chip on each sentence.
- **Progress tracking**: every answer is stored in SQLite as facts
  (word progress, daily activity); mastery, streak and points are
  derived at read time. A settings page sets a CEFR level
  (ceiling: while a level is set, quizzes serve only words whose
  CEFR label sits at or below it) and answer-count goals.
- **Vocab deck** (`/vocab`): spaced repetition over the whole vocab
  list — nouns, verbs and adjectives together in one deck (the CEFR
  ceiling gates all three kinds like the drills; the 3rd-person-only
  G10 verbs sit it out). New words open with an introduction — meaning
  plus the word's own paradigm: a declension table for nouns and
  adjectives, the aspect's own tense table for verbs — then their
  exercises; reviews recall from memory, with the full table one
  click away. New cards also get a paradigm test: three cells of the
  word's own table (declension or conjugation) are blanked and typed
  in. Words with authored sentences serve them — all of
  them on the introduction round, one random pick on a review —
  and the rest fall back to the drill engine, a random frame the
  engine itself says fits the word (singular-only words never draw
  plural exercises). Authored sentences exist for the nouns of
  the first sentence batch, the first 50 verbs (present tense for
  imperfectives, future simple for perfectives, one blank per
  sentence, the reflexive się optional in the typed answer) and
  the first 50 adjectives (one genitive singular and one
  nominative plural each, agreeing with a noun the adjective
  curates). Verbs without them quiz the tense their aspect
  carries — present for imperfectives, future simple for
  perfectives — two persons on introduction, one on review.
  Adjectives without them quiz agreement with their
  curated nouns: the genitive singular and the nominative plural,
  the two shapes the adjective drills teach. Due cards come first, then
  new words with the three kinds interleaved: nouns by frequency
  rank, verbs and adjectives by CEFR then id. Scheduling is SM-2
  with day granularity and binary grading; the state lives in
  `vocab_cards` keyed by user, kind and word id (absence of a
  row = "new"). Sessions are 20 cards, 10 new per session; answers
  update the same scoreboard facts as drill answers. The page also
  offers a free review drill (`GET /api/vocab/review`) over the
  words already started: most overdue first, 10 cards, one exercise
  each. Review answers schedule the card exactly like deck answers,
  so each review rotates the pool to less-overdue words.
- **Culture pages**: reading pages (`/culture/<slug>`) with the text,
  a Polish description, an English glossary, and a fill-in-the-blank
  quiz generated from that same text: a line of the reading with one
  word missing, the dictionary form in the hint, the exact text form
  as the answer (`Stoi na ___ (stacja)` → *stacji*). An item may embed
  a performance video (privacy-enhanced YouTube embed, credited).
  The quiz is built from the item, so reading and questions can
  never drift apart. Descriptions are in Polish; the homepage shows
  a short excerpt of each.

## Quickstart

```bash
pip install flask
python3 app.py
```

Then open http://127.0.0.1:5001

Sessions are signed with a `SECRET_KEY` read from the environment; the
hardcoded fallback exists only so a fresh clone boots. Set a real one in
production.

## Project structure

```
app.py                      Flask app: routes, quiz API, answer checking
frames.py                   FRAMES: sentence frames per case (content layer)
db.py                       SQLite connection layer (one per request)
progress.py                 derived numbers: mastery, streak, points
settings.py                 stored settings: level ceiling, answer goals
schema.sql                  word_progress / daily_activity / user_settings /
                            vocab_cards (spaced-repetition state,
                            keyed user, kind, word id)
data/nouns_mvp_sample.json   979 nouns with full declensions (MVP sample,
                            a larger set is planned)
data/verbs_mvp_sample.json   261 verb records: aspect pairs stored as
                            separate entries (191 imperfective +
                            70 perfective), with present/future
                            conjugations, gendered past tense,
                            and the 2sg imperative
data/adjectives_mvp_sample.json  239 adjectives with full declensions
                            (singular × 4 gender columns, plural ×
                            2 class columns, 7 cases each) and two
                            curated noun-pair lists: noun_ids for the
                            genitive drill, noun_ids_plural for the
                            nominative-plural drill. The original 15
                            sample words plus adjective batch 1: 146
                            A1 gap-fill adjectives (colors, weather,
                            size and physical, feelings, quality and
                            opinion, position and time) fetched from
                            pl.wiktionary via scripts/fetch_wiktionary_raw.sh.
                            Collision headwords are kept as separate
                            records per English gloss (zły = bad/angry/
                            wrong, wolny = slow/free, wysoki = tall/high),
                            each record with its own 3-7 curated drill
                            nouns covering all gender columns. Excited
                            (podekscytowany) is queued for a later fetch.
data/vocab_sentences_mvp_sample.json  authored vocab sentences, nouns:
                            190 records, 2 per word (one blank,
                            typed with the declined form; the answer
                            must be a cell of the noun's table)
data/vocab_sentences_verbs_mvp_sample.json  authored vocab sentences,
                            verbs: 100 records, 2 for each of the
                            first 50 verbs, person + tense naming the
                            conjugated form (reflexive się optional)
data/vocab_sentences_adjectives_mvp_sample.json  authored vocab
                            sentences, adjectives: 100 records, 2
                            for each of the first 50 adjectives, one
                            genitive singular + one nominative plural,
                            the agreed noun drawn from the adjective's
                            curated lists; sentence strings are unique
                            across all three sentence files
data/ordinals_mvp_sample.json  ordinals 1-31 (the fifth content type):
                            masculine/feminine/neuter cells the time
                            and date drills need, compounds (21-29,
                            31) composed from their recorded parts
data/culture_mvp_sample.json  reading pages (poems, songs, people):
                            text, English glossary with noun links,
                            and blanks: lines of the text with one
                            word removed (hint = dictionary form,
                            answer = exact text form, 3 distractor
                            forms of the same word); optional
                            embedded performance video
templates/home.html         landing page (tabs: grammar / time / culture /
                            dictation / vocab, plus progress scoreboard)
templates/drill.html        the drill page (fetches /api/quiz client-side)
templates/vocab.html        the spaced-repetition player (fetches
                            /api/vocab/session or /api/vocab/review
                            client-side)
templates/culture.html      one culture item: the text, glossary, quiz link
templates/settings.html     level + goals form (classic POST + redirect)
templates/references/       one reference panel per drill (TODO placeholders)
```

### Noun record schema


```json
{
  "id": 1,
  "noun": "pies",
  "gender": "masculine_animate",
  "english": "dog",
  "genitive_sg": "psa",
  "declensions": { "singular": { "genitive": ["psa"], "...": [] },
                   "plural":   { "genitive": ["psów"], "...": [] } },
  "tags": ["animal"],
  "cefr": "A1",
  "frequency_rank": 1321,
  "frequency_form": "pies",
  "frequency_band": "common"
}
```

Genders use the 5-class Polish system, matching pl.wiktionary's labels:
`masculine_personal` (męskoosobowy, male persons), `masculine_animate`
(męskozwierzęcy, animals), `masculine_inanimate` (męskonieżywotny,
things), `feminine` (żeński), `neuter` (nijaki). Personhood — not
animacy — governs the masculine plural endings (`koledzy` vs `psy`) and
plural adjective agreement, so it lives in the gender field itself;
feminine and neuter nouns can still carry the `person` tag (`kobieta`,
`dziecko`), which never changes their gender.

Place nouns also carry `locative_prep` (`"w"` / `"na"`): the locative
preposition they take (`w mieście`, but `na wsi`, `na korytarzu`).
The `w`/`na` sentence frames consult this field, so every new place
noun needs it set — the frames then stay correct without edits.

### Verb record schema

Polish usually pairs one English verb with two: an imperfective
(`robić`, ongoing/habitual) and a perfective (`zrobić`, completed).
Each half is its own record, cross-referenced through the
`perfective` / `imperfective` fields. The present tense exists only
for the imperfective half, so an imperfective record stores its
`present`; a perfective record stores its `future` instead (a
perfective's "present" forms are the future of the pair). Both
aspects carry the gendered `past` and the `imperative`.

```json
{
  "id": 31,
  "verb": "biegać",
  "aspect": "imperfective",
  "perfective": null,
  "imperfective": null,
  "english": "run",
  "class": "regular",
  "reflexive": "no",
  "pattern": "G1 -am/-asz",
  "present": { "ja": "biegam", "ty": "biegasz", "on": "biega",
               "my": "biegamy", "wy": "biegacie", "oni": "biegają" },
  "past": { "s1": { "m": "biegałem", "f": "biegałam" },
            "s2": { "m": "biegałeś", "f": "biegałaś" },
            "s3": { "m": "biegał", "f": "biegała", "n": "biegało" },
            "p1": { "vr": "biegaliśmy", "nv": "biegałyśmy" },
            "p2": { "vr": "biegaliście", "nv": "biegałyście" },
            "p3": { "vr": "biegali", "nv": "biegały" },
            "impers": "biegano" },
  "imperative": { "ty": "biegaj", "my": "biegajmy", "wy": "biegajcie" },
  "cefr": "A1"
}
```

The past block is keyed by person (`s1`-`s3` singular, `p1`-`p3`
plural) and gender (`m` masculine, `f` feminine, `n` neuter in the
3rd singular; plural splits `vr` personal-masculine, `nv`
non-masculine). The past drill prompts the 13 ordinary combinations
(ja/ty × m/f, on/ona/ono, my/wy/oni/one) and skips the rare
neuter first/second person forms. The validator requires the full
shape whenever `past` is present, and every verb that has an
imperative at all must have the `ty` cell. A handful of third-person-only verbs
(`boleć`, `dziać się`, `padać`, pattern `G10 3rd person only`) are
excluded from every verb drill; their `ja` cell cannot be prompted.

Unpaired verbs (the modals `być`, `mieć`, `móc`, `musieć`, `chcieć`,
plus `wiedzieć`, which has no perfective partner)
have `"perfective": null`. The `class` field (`regular` /
`irregular`) drives the home-page drill split. The 24 perfective
partners of the original 30 verbs (`zrobić`, `powiedzieć`, ...)
inherit their English gloss, CEFR band, and class from their
imperfective partner. The `pattern` field (conjugation group,
`G1`-`G12`) is filled on the batch-3 records and stays `null` on
the older records until they are enriched.

## API

- `GET /api/quiz?tags=case,gender,frame-tag` — 10 questions, no answers.
  Add `plural` to the tags for plural drills (`tags=genitive,plural`).
- `GET /api/quiz?tags=present` — the verb-conjugation quiz instead of
  the noun quiz; add `regular` / `irregular` to filter. The same
  endpoint serves the other verb drills with `tags=future`
  (the **future simple**, czas przyszły prosty: perfective
  records, their stored forms, zrobię — the compound future
  będę robić is a separate later grammar point and is not
  drilled), `tags=past` (gendered
  past: prompts like `(ja, f)` → `robiłam`), and `tags=imperative`
  (the 2sg forms). Two verb tenses in one request are a 400.
  Verb answers count toward the daily goals but not the per-word
  progress table (verbs get their own progress shape later).
- `GET /api/quiz?tags=nominative,plural` — the noun-plural drill:
  the prompt shows the singular (`To są ___`, *car: samochód*), the
  answer is the plural nominative. Gender tags narrow it
  (`feminine`, `neuter`, ...); `masculine_personal` /
  `masculine_nonpersonal` split the masculine by personhood — the
  split that governs the plural endings (`koledzy` vs `psy`).
  Singular-only nouns (no plural cells) never appear.
- `GET /api/quiz?tags=genitive,adjectives` — adjective agreement
  drill (singular genitive): the noun arrives already declined
  (`Nie mam ___ samochodu`), the answer is the adjective's genitive.
- `GET /api/quiz?tags=nominative,plural,adjectives` — nominative
  plural agreement (`Koledzy są ___`): masculine personal `-i / -y`
  vs everything else `-e`. Adjective answers count toward the daily
  goals but not the per-word progress table (same as verbs).
- `GET /api/quiz?tags=culture,<slug>` — the quiz of one culture item
  (`/culture/<slug>` links here): 10 fill-in-the-blank questions
  sampled from the item's curated blanks, each quoting a line of the
  text. Choice questions offer 3 distractor forms of the same word;
  typed answers accept every form of a linked noun's cell (dual
  forms included) and diacritic-free typing. Culture answers count
  toward the daily goals but not the per-word progress table.
- `GET /api/quiz?tags=time` — the telling-the-time quiz (closed tag
  list: any other tag 400s): 10 questions sampled from all 24 hours
  × the five-minute buckets, in the five patterns (on the hour,
  `po` + genitive, `wpół do` + genitive, `za` + nominative,
  `do` + genitive — `za` and `do` alternate as equals). Most go
  clock → Polish (typed or chosen against case traps); every third
  goes Polish → clock, multiple-choice only. The 24-hour style is
  taught after noon with the 12-hour twin accepted; `południe` and
  `północ` are noon and midnight. Time answers count toward the
  daily goals but not the per-word progress table.
- `GET /api/quiz?tags=time,o` — the at-what-time quiz (`o której
  godzinie?`, same closed-list rule): `o` + the feminine locative of
  the hour ordinal, minutes read plainly past the hour — `o pierwszej`
  (1:00), `o piątej dziesięć` (5:10), `o dziewiątej czterdzieści pięć`
  (9:45), never the `po`/`za` backwards arithmetic. Noon is
  `o dwunastej` (never `o południu`); midnight is `o północy` (ordinal
  twin accepted); after noon the 12-hour twin is accepted too. Answers
  count toward the daily goals but not the per-word progress table.
- `POST /api/answer` — `{quiz_id, question_id, response}` →
  `{correct, answer, sentence}`.
- `GET /vocab` — the spaced-repetition player (no data in the page;
  the browser fetches the session). `GET /vocab?mode=review` opens
  the player straight into the review drill.
- `GET /api/vocab/session` — the day's session across nouns, verbs
  and adjectives: due cards first (most overdue first), then new
  words — nouns by frequency rank, verbs and adjectives by CEFR
  then id, the three kinds interleaved — 20 cards with at most 10
  new. Cards carry their sentences but never the answers; those
  live in a server-side registry, like a quiz's. The response
  also reports the deck stats (`deck`, `due`, `new`, `learning`).
- `GET /api/vocab/review` — the review drill over the words the user
  has already started (their `vocab_cards` rows, gated by the CEFR
  ceiling like the deck): most overdue first, capped at 10 cards,
  one exercise each, no introductions. Same payload shape as a
  session, plus `mode: "review"` and a `pool` stat; an empty pool is
  a 200 with zero cards.
- `POST /api/vocab/answer` — `{session_id, kind, word_id, idx,
  response}` →
  `{correct, answer, sentence}`; when the card's last exercise is
  answered, the schedule is written and the response adds
  `card_done`, `next_due`, `interval` and the card's `outcome`
  (all-correct-first-try or not). Each exercise is answered exactly
  once: a miss reveals the answer, and the schedule is the
  relearning. Unknown session/card/exercise 404s; a repeat answer 400s.
  Review-session cards schedule identically, so the review pool
  rotates.

## Adding a new case section

1. Add frames to `FRAMES` in `frames.py` (with `case`, sentence template,
   and noun selection: `noun_tags` / `noun_ids` / `exclude_ids` /
   `locative_prep`).
2. Add a card to `templates/home.html` with drill links.
3. Add reference files in `templates/references/` plus entries in
   `REFERENCE_TEMPLATES` (in `app.py`).

The data already carries all 7 cases, so no data changes are needed.

## Data sources & attribution

- **Declensions**: all paradigm data was extracted from
  [pl.wiktionary.org](https://pl.wiktionary.org), whose text is licensed
  under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
  This project's derived data files (`data/*.json`) carry that license
  along with this attribution.
- **Verb conjugations**: the present/future tables, gendered past
  tense, imperatives, and imperfective/perfective pairings were
  extracted from
  [en.wiktionary.org](https://en.wiktionary.org) (same license family,
  CC BY-SA 3.0), because its Polish verb tables expose all six
  persons in one extractable table.
- **Frequency bands**: based on the
  [FrequencyWords](https://github.com/hermitdave/FrequencyWords) Polish
  50k list (OpenSubtitles corpus, 2018).

