"""Sentence frames: the content layer of the drills.

Each frame is one fill-in-the-blank sentence template plus the rules
for which nouns make sense in it:
  - case:       the case this frame drills
  - tags:       frame categories selectable from the URL (?tags=...)
  - before/after: the sentence around the blank
  - noun_tags:  coarse semantic classes accepted in the blank
  - noun_ids:   curated allowlist; when non-empty, the list IS the rule
  - exclude_ids: nouns that clash with the words already in the sentence
  - locative_prep: for w/na frames, only place nouns whose own
                  locative_prep field (in the data) matches are accepted
  - number:     "plural" for plural-only frames (singular is the default)

Content lives here (not in app.py) so that adding a new case section
is a content change, and so diffs stay one-purpose per commit.
"""

FRAMES = [
    {"id": "nie-mam", "before": "Nie mam", "after": "",
     "case": "genitive", "tags": ["negation"], "noun_tags": None,
     "label": "negation: nie mam ___"},
    {"id": "szukam", "before": "Szukam", "after": "",
     "case": "genitive", "tags": ["verbs"],
     "noun_tags": ["person", "place", "activity", "object", "abstract"],
     "label": "verb: szukać + ___"},
    {"id": "potrzebuje", "before": "Potrzebuję", "after": "",
     "case": "genitive", "tags": ["verbs"],
     "noun_tags": ["object", "food", "drink", "person", "abstract"],
     "label": "verb: potrzebować + ___"},
    {"id": "bez", "before": "Bez", "after": "proszę.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["food", "drink"],
     "label": "preposition: bez ___"},
    {"id": "dla", "before": "To prezent dla", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person", "animal"],
     "label": "preposition: dla ___"},
    {"id": "do", "before": "Idę do", "after": ".",
     "case": "genitive", "tags": ["prepositions"],
     "noun_tags": ["person", "place", "activity", "vehicle"],
     "label": "preposition: do ___"},
    {"id": "od", "before": "Dostałem list od", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person"],
     "label": "preposition: od ___"},
    {"id": "u", "before": "Wczoraj byłem u", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person"],
     "label": "preposition: u ___"},
    {"id": "koło", "before": "Mieszkam koło", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["place"],
     "label": "preposition: koło ___"},
    {"id": "blisko", "before": "Mieszkam blisko", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["place"],
     "label": "preposition: blisko ___"},
    {"id": "okolica", "before": "Około", "after": "wrócę do domu.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["time"],
     "label": "preposition: około ___ (time)"},
    {"id": "wokół", "before": "Wokół", "after": "siedzieli goście.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person", "place"], "noun_ids": [31],
     "label": "preposition: wokół ___"},
    {"id": "wewnątrz", "before": "Klucze są wewnątrz", "after": ".",
     "case": "genitive", "tags": ["prepositions"],
     "noun_tags": ["place", "vehicle"], "noun_ids": [76, 77],
     "label": "preposition: wewnątrz ___"},
    {"id": "z", "before": "Wracam z", "after": ".",
     "case": "genitive", "tags": ["prepositions"],
     "noun_tags": ["person", "place", "activity"],
     "label": "preposition: z ___ (origin)"},
    {"id": "zamiast", "before": "Zamiast", "after": "wypiłem herbatę.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["food", "drink"],
     "exclude_ids": [73],
     "label": "preposition: zamiast ___"},
    {"id": "oprócz", "before": "Oprócz", "after": "kupiłem chleb.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["food", "drink", "object"],
     "exclude_ids": [50],
     "label": "preposition: oprócz ___"},
    {"id": "podczas", "before": "Podczas", "after": "słuchałem muzyki.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["activity"],
     "label": "preposition: podczas ___"},
    {"id": "z-powodu", "before": "Z powodu", "after": "spóźniłem się.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["activity"],
     "label": "preposition: z powodu ___"},
    {"id": "wobec", "before": "Był wobec", "after": "bardzo miły.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person"],
     "label": "preposition: wobec ___"},
    {"id": "względem", "before": "Względem", "after": "miał wysokie wymagania.",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": ["person"],
     "label": "preposition: względem ___"},
    {"id": "wzdłuż", "before": "Szedłem wzdłuż", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [79, 91, 87, 55],
     "label": "preposition: wzdłuż ___ (ulica, morze, miasto, kraj)"},
    {"id": "spod", "before": "Piłka wypadła spod", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [31, 33, 70],
     "label": "preposition: spod ___ (stół, samochód, książka)"},
    {"id": "znad", "before": "Ptak przyleciał znad", "after": ".",
     "case": "genitive", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [87, 91, 79, 55, 32, 88],
     "label": "preposition: znad ___ (miasto, morze, ulica...)"},
    # --- locative (miejscownik) ---
    # The locative lives almost entirely inside prepositions:
    # w, na, o, po, przy. Which of w/na a noun takes is a property of
    # the noun (the locative_prep field in the data: w mieście, na
    # wsi, na korytarzu), so these frames consult that field instead
    # of maintaining exclude lists by hand.
    {"id": "w-mieszkam", "before": "Mieszkam w", "after": ".",
     "case": "locative", "tags": ["prepositions"], "noun_tags": ["place"],
     "locative_prep": "w",
     "label": "preposition: w ___ (mieszkam)"},
    {"id": "w-jestem", "before": "Teraz jestem w", "after": ".",
     "case": "locative", "tags": ["prepositions"], "noun_tags": ["place"],
     "locative_prep": "w",
     "label": "preposition: w ___ (jestem)"},
    {"id": "na-lezy", "before": "Książka leży na", "after": ".",
     "case": "locative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [31, 139, 140, 141, 169],
     "label": "preposition: na ___ (stół, dywan, fotel, talerz, poduszka)"},
    {"id": "na-jestem", "before": "Jesteśmy na", "after": ".",
     "case": "locative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [79, 91, 131, 135, 159, 182, 196, 197],
     "label": "preposition: na ___ (ulica, morze, rynek, wieś...)"},
    {"id": "o-mysle", "before": "Myślę o", "after": ".",
     "case": "locative", "tags": ["verbs"],
     "noun_tags": ["person", "place", "activity", "abstract", "time", "food"],
     "label": "verb: myśleć o ___"},
    {"id": "o-slyszalem", "before": "Słyszałem o", "after": ".",
     "case": "locative", "tags": ["verbs"],
     "noun_tags": ["person", "place", "activity", "abstract"],
     "label": "verb: słyszeć o ___"},
    {"id": "o-opowiadam", "before": "Opowiadam o", "after": ".",
     "case": "locative", "tags": ["verbs"],
     "noun_tags": ["person", "place", "activity", "abstract"],
     "label": "verb: opowiadać o ___"},
    # bać się o / martwić się o take o + ACCUSATIVE (o babcię, o pracę),
    # not the locative. Parked here for the future accusative section.
    {"id": "o-martwie", "before": "Martwię się o", "after": ".",
     "case": "accusative", "tags": ["verbs"],
     "noun_tags": ["person", "activity", "abstract"],
     "label": "verb: martwić się o ___"},
    {"id": "o-boje", "before": "Boję się o", "after": ".",
     "case": "accusative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: bać się o ___"},
    {"id": "po", "before": "Po", "after": "idziemy do kina.",
     "case": "locative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [49, 68, 69, 71, 80, 83, 192, 193],
     "label": "preposition: po ___ (obiad, szkoła, praca, lekcja...)"},
    {"id": "przy", "before": "Dom stoi przy", "after": ".",
     "case": "locative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [79, 91, 133, 134, 135, 160, 197],
     "label": "preposition: przy ___ (ulica, morze, park, las, droga, jezioro)"},

    # --- dative (celownik) ---
    # The dative answers "komu?" (to whom): the recipient or
    # beneficiary of an action. It appears as the indirect object
    # of verbs of giving, telling and helping (dawać komuś,
    # dziękować komuś), and after a small closed set of
    # prepositions (dzięki, wbrew, przeciw). Recipients are
    # usually persons or animals, so these frames are noun_tags-
    # driven; wbrew is curated because only a few abstracts fit.
    {"id": "daje", "before": "Daję obiad", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person", "animal"],
     "label": "verb: dawać komuś ___"},
    {"id": "kupuje", "before": "Kupuję kwiaty", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: kupować komuś ___"},
    {"id": "pomagam", "before": "Pomagam", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: pomagać ___"},
    {"id": "dziekuje", "before": "Dziękuję", "after": "za pomoc.",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: dziękować ___"},
    {"id": "tlumacze", "before": "Tłumaczę zadanie", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: tłumaczyć komuś ___"},
    {"id": "wierze", "before": "Wierzę", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: wierzyć ___"},
    {"id": "radze", "before": "Radzę", "after": ".",
     "case": "dative", "tags": ["verbs"], "noun_tags": ["person"],
     "label": "verb: radzić ___"},
    {"id": "dzieki", "before": "Dzięki", "after": "wszystko się udało.",
     "case": "dative", "tags": ["prepositions"], "noun_tags": ["person"],
     "label": "preposition: dzięki ___"},
    {"id": "wbrew", "before": "Wbrew", "after": "poszliśmy na spacer.",
     "case": "dative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [84, 166],
     "label": "preposition: wbrew ___ (decyzja, pogoda)"},

    # --- plural drills (liczba mnoga) ---
    # Frames marked "number": "plural" ask for the PLURAL cell of the
    # declension table (build_question reads the frame's number). The
    # sections above stay singular by default: a plain ?tags=genitive
    # drill never mixes in a plural frame, and ?tags=genitive,plural
    # sees only these.

    # Genitive plural: quantity words (kilo, dużo, wiele) and negation
    # take the genitive plural with countable nouns.
    {"id": "pl-nie-ma", "before": "Nie ma", "after": "w sklepie.",
     "case": "genitive", "tags": ["negation"], "number": "plural",
     "noun_ids": [189, 190, 51, 53, 191],
     "label": "plural: nie ma ___ (jajek, jabłek...)"},
    {"id": "pl-kilo", "before": "Kupiłem kilo", "after": "na targu.",
     "case": "genitive", "tags": [], "number": "plural",
     "noun_ids": [189, 190],
     "label": "plural: kilo ___ (jajek, jabłek)"},
    {"id": "pl-duzo", "before": "Zjadłem dużo", "after": ".",
     "case": "genitive", "tags": [], "number": "plural",
     "noun_ids": [189, 190, 75, 98],
     "label": "plural: dużo ___ (jajek, zup, ciast...)"},
    {"id": "pl-szukam", "before": "Szukam", "after": "od rana.",
     "case": "genitive", "tags": ["verbs"], "number": "plural",
     "noun_ids": [42, 43, 44, 41, 121, 127],
     "label": "plural: szukać ___ (kluczy, noży, biletów...)"},
    {"id": "pl-wiele", "before": "Widziałem dziś wiele", "after": "na ulicy.",
     "case": "genitive", "tags": [], "number": "plural",
     "noun_ids": [33, 34, 37, 183],
     "label": "plural: wiele ___ (samochodów, autobusów...)"},

    # Locative plural: numbers and quantity words force the plural
    # reading (w dwóch domach, o wielu podróżach), and po keeps its
    # temporal sense (po lekcjach).
    {"id": "pl-w-mieszkamy", "before": "Mieszkamy w dwóch", "after": ".",
     "case": "locative", "tags": ["prepositions"], "number": "plural",
     "noun_ids": [32, 55, 87, 88, 136],
     "label": "plural: w dwóch ___ (domach, miastach...)"},
    {"id": "pl-w-bylismy", "before": "Byliśmy w trzech", "after": ".",
     "case": "locative", "tags": ["prepositions"], "number": "plural",
     "noun_tags": ["place"], "locative_prep": "w", "exclude_ids": [68],
     "label": "plural: w trzech ___ (muzeach, kinach...)"},
    {"id": "pl-o-opowiadal", "before": "Opowiadał o wielu", "after": ".",
     "case": "locative", "tags": ["verbs"], "number": "plural",
     "noun_tags": ["activity"],
     "label": "plural: o wielu ___ (podróżach, spotkaniach...)"},
    {"id": "pl-po", "before": "Po", "after": "idziemy do domu.",
     "case": "locative", "tags": ["prepositions"], "number": "plural",
     "noun_ids": [71, 192, 193],
     "label": "plural: po ___ (lekcjach, ćwiczeniach, spotkaniach)"},

    # Dative plural: rare in speech, but dziękować / pomagać with
    # groups of people (braciom, dziadkom, kolegom) are natural.
    {"id": "pl-dziekuje", "before": "Dziękuję", "after": "za wszystko.",
     "case": "dative", "tags": ["verbs"], "number": "plural",
     "noun_tags": ["person"],
     "label": "plural: dziękować ___ (braciom, lekarzom...)"},
    {"id": "pl-pomagam", "before": "Pomagam", "after": "w domu.",
     "case": "dative", "tags": ["verbs"], "number": "plural",
     "noun_tags": ["person"],
     "label": "plural: pomagać ___ (dziadkom, kolegom...)"},
]
