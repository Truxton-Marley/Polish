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


Intending to add more sections for grammar and diverse content beyond just
grammar: the homepage is now organized in tabs — **Grammar drills**,
**Time** (telling the time now; days of the week, months and date
phrases to follow) and
**Culture** (reading pages whose text becomes their own quiz, starting
with Tuwim's poem *Lokomotywa*, in the public domain since 2024).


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
  derived at read time. A settings page sets a word-rarity level
  (frequency-rank ceiling) and answer-count goals.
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
schema.sql                  word_progress / daily_activity / user_settings
data/nouns_mvp_sample.json   735 nouns with full declensions (MVP sample,
                            a larger set is planned)
data/verbs_mvp_sample.json   30 imperfective/perfective verb pairs with
                            present-tense conjugations (MVP sample)
data/adjectives_mvp_sample.json  15 adjectives with full declensions
                            (singular × 4 gender columns, plural ×
                            2 class columns, 7 cases each) and two
                            curated noun-pair lists: noun_ids for the
                            genitive drill, noun_ids_plural for the
                            nominative-plural drill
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
templates/home.html         landing page (tabs: grammar / time / culture,
                            plus progress scoreboard)
templates/drill.html        the drill page (fetches /api/quiz client-side)
templates/culture.html      one culture item: the text, glossary, quiz link
templates/settings.html     level + goals form (classic POST + redirect)
templates/references/       one reference panel per drill (TODO placeholders)
```

### Noun record schema

* Note: nouns are not labeled with CEFR levels (no official CEFR word
list exists for Polish). `frequency_band`, derived from an OpenSubtitles
corpus frequency rank, is used instead as the working measure of how
common a word is.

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
  "frequency_rank": 1321,
  "frequency_form": "pies",
  "frequency_band": "common"
}
```

Declensions come from pl.wiktionary.org; the frequency fields are based
on the OpenSubtitles corpus 50k word list (corpus frequency, not an
official CEFR label).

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
The present tense exists only for the imperfective half — a
perfective's "present" forms are the future of the pair — so only
the imperfective member conjugates in the present drills.

```json
{
  "id": 6,
  "verb": "robić",
  "aspect": "imperfective",
  "perfective": "zrobić",
  "english": "to do, to make",
  "class": "regular",
  "present": { "ja": "robię", "ty": "robisz", "on": "robi",
               "my": "robimy", "wy": "robicie", "oni": "robią" }
}
```

Unpaired verbs (the modals `być`, `mieć`, `móc`, `musieć`, `chcieć`,
plus `wiedzieć`, which has no perfective partner)
have `"perfective": null`. The `class` field (`regular` /
`irregular`) drives the home-page drill split.

## API

- `GET /api/quiz?tags=case,gender,frame-tag` — 10 questions, no answers.
  Add `plural` to the tags for plural drills (`tags=genitive,plural`).
- `GET /api/quiz?tags=present` — the verb-conjugation quiz instead of
  the noun quiz; add `regular` / `irregular` to filter.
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
- `POST /api/answer` — `{quiz_id, question_id, response}` →
  `{correct, answer, sentence}`.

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
- **Verb conjugations**: the present-tense tables and imperfective/
  perfective pairings were extracted from
  [en.wiktionary.org](https://en.wiktionary.org) (same license family,
  CC BY-SA 3.0), because its Polish verb tables expose all six
  persons in one extractable table.
- **Frequency bands**: based on the
  [FrequencyWords](https://github.com/hermitdave/FrequencyWords) Polish
  50k list (OpenSubtitles corpus, 2018).

