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
    # not the locative. Kept here next to the locative o-frames for
    # the contrast; the rest of the accusative section lives below.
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

    # --- instrumental (narzędnik) ---
    # The instrumental answers "kim? czym?": the tool or companion
    # (idę z bratem, kawa z mlekiem), the location relative to
    # something (nad rzeką, pod stołem, za domem), and the PREDICATE
    # of być/zostać (on jest lekarzem). Note the contrast with the
    # genitive "z" frame above: wracam z pracy is origin (genitive),
    # idę z bratem is companionship (instrumental).
    {"id": "jest", "before": "On jest", "after": ".",
     "case": "instrumental", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [11, 12, 13, 19, 22, 104, 105, 106, 107, 116, 117,
                  118, 119, 201, 202, 206, 215, 303],
     "label": "verb: być ___ (lekarzem, programistą...)"},
    {"id": "zostac", "before": "Chcę zostać", "after": ".",
     "case": "instrumental", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [11, 12, 13, 19, 22, 104, 105, 106, 107, 116, 117,
                  118, 119, 201, 202, 206, 215, 303],
     "label": "verb: zostać ___ (chcę zostać lekarzem)"},
    {"id": "interesuje", "before": "Interesuję się", "after": ".",
     "case": "instrumental", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [39, 353, 354, 356, 397, 398],
     "label": "verb: interesować się ___ (muzyką, historią...)"},
    {"id": "z-ide", "before": "Idę z", "after": ".",
     "case": "instrumental", "tags": ["prepositions"],
     "noun_tags": ["person", "animal"],
     "label": "preposition: z ___ (idę z bratem, z psem)"},
    {"id": "z-herbata", "before": "Piję herbatę z", "after": ".",
     "case": "instrumental", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [52, 99, 242],
     "label": "preposition: z ___ (herbata z mlekiem, z cytryną)"},
    {"id": "nad", "before": "Samolot leci nad", "after": ".",
     "case": "instrumental", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [55, 79, 87, 91, 197, 337, 338],
     "label": "preposition: nad ___ (nad rzeką, nad morzem...)"},
    {"id": "pod", "before": "Kot siedzi pod", "after": ".",
     "case": "instrumental", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [31, 139, 140, 169, 181, 285, 286, 288, 289],
     "label": "preposition: pod ___ (pod stołem, pod łóżkiem...)"},
    {"id": "przed", "before": "Stoję przed", "after": ".",
     "case": "instrumental", "tags": ["prepositions"],
     "noun_tags": ["place"], "exclude_ids": [68],
     "label": "preposition: przed ___ (przed domem, przed szkołą)"},
    {"id": "za", "before": "Ogród jest za", "after": ".",
     "case": "instrumental", "tags": ["prepositions"],
     "noun_tags": ["place"], "exclude_ids": [68, 218],
     "label": "preposition: za ___ (za domem, za miastem)"},

    # --- accusative (biernik) ---
    # The accusative answers "kogo? co?": the DIRECT OBJECT of most
    # verbs (widzę psa, jem chleb, mam plan) and movement through/
    # to a destination (idę przez park, na plażę). The o-verb frames
    # sit up in the locative block on purpose: boję się o babcię
    # (accusative) right next to myślę o babci (locative). And na-ide
    # pairs with the locative na-jestem: same preposition, movement
    # (accusative) vs rest (locative). słuchać and szukać take the
    # GENITIVE, not the accusative — deliberately not drilled here.
    {"id": "widze", "before": "Widzę", "after": ".",
     "case": "accusative", "tags": ["verbs"],
     "noun_tags": ["person", "animal", "place", "object", "vehicle", "food", "drink"],
     "label": "verb: widzieć ___ (psa, ulicę, kawę...)"},
    # mam is curated: the family you "have" (brat, syn, ojciec, mąż,
    # chłopak, kolega, przyjaciel, rodzina, rodzic) plus the abstracts
    # you "have" (cel, sposób, adres, myśl, plan, problem, pomysł,
    # projekt, marzenie, sen, szansa).
    {"id": "mam", "before": "Mam", "after": ".",
     "case": "accusative", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [4, 5, 6, 7, 8, 9, 10, 63, 302, 369, 370, 374,
                  379, 380, 381, 382, 383, 384, 385, 386],
     "label": "verb: mieć ___ (brata, plan, problem, marzenie...)"},
    # kupuje-co, not kupuje: the dative section already has a "kupuje"
    # frame (kupuję kwiaty komuś — the recipient). This one is the
    # direct object: kupuję co? (chleb, kawę, gazetę).
    {"id": "kupuje-co", "before": "Kupuję", "after": ".",
     "case": "accusative", "tags": ["verbs"],
     "noun_tags": ["food", "drink", "object"],
     "label": "verb: kupować ___ (chleb, kawę, gazetę...)"},
    # jem is tag-driven but pieprz and olej are not things you eat.
    {"id": "jem", "before": "Jem", "after": ".",
     "case": "accusative", "tags": ["verbs"],
     "noun_tags": ["food"], "exclude_ids": [314, 315],
     "label": "verb: jeść ___ (chleb, jabłko, kanapkę...)"},
    # pije is curated: szklanka is drink-tagged but you don't drink it.
    {"id": "pije", "before": "Piję", "after": ".",
     "case": "accusative", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [53, 72, 73, 74, 99, 191, 276, 318],
     "label": "verb: pić ___ (kawę, herbatę, piwo, sok...)"},
    {"id": "lubie", "before": "Lubię", "after": ".",
     "case": "accusative", "tags": ["verbs"], "noun_tags": [],
     "noun_ids": [53, 72, 73, 99, 191, 243, 316, 353, 354, 355, 356],
     "label": "verb: lubić ___ (kawę, czekoladę, film, muzykę...)"},
    {"id": "przez", "before": "Idę przez", "after": ".",
     "case": "accusative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [79, 87, 133, 134, 227, 236],
     "label": "preposition: przez ___ (przez park, przez ulicę)"},
    # na + accusative: movement to a destination/event. Curated to
    # the places and events you actually go TO (na plażę, na targ,
    # na koncert, na wycieczkę) — pairs with na-jestem above.
    {"id": "na-ide", "before": "Idę na", "after": ".",
     "case": "accusative", "tags": ["prepositions"], "noun_tags": [],
     "noun_ids": [91, 159, 197, 235, 248, 249, 254, 256, 275,
                  279, 280, 333, 336, 337, 339, 357],
     "label": "preposition: na ___ (na plażę, na koncert, na targ...)"},

    # --- vocative (wołacz) ---
    # The vocative is direct address: calling or writing to someone
    # (Cześć, mamo! / Drogi Bracie!). It is the one case that never
    # follows a preposition, and in everyday speech it survives
    # mainly in greetings, leave-takings and letters — everywhere
    # else the nominative has taken over. The greeting frames share
    # one exclusion list: persons you don't greet or write to
    # (wróg, osoba, złodziej, bóg, diabeł, ofiara). Watch the -o
    # ending on masculine -a nouns (kolego, tato) — the same ending
    # as feminine -a nouns (mamo), a classic trap.
    {"id": "voc-czesc", "before": "Cześć,", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "greeting: cześć, ___!"},
    {"id": "voc-dzien-dobry", "before": "Dzień dobry,", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "greeting: dzień dobry, ___!"},
    {"id": "voc-do-widzenia", "before": "Do widzenia,", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "leave-taking: do widzenia, ___!"},
    {"id": "voc-przepraszam", "before": "Przepraszam,", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "getting attention: przepraszam, ___!"},
    # Curated: the family you call for help (Pomocy, mamo!).
    {"id": "voc-pomocy", "before": "Pomocy,", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": [],
     "noun_ids": [4, 6, 65, 66, 101, 151, 401, 402],
     "label": "call for help: pomocy, ___!"},
    # Letter openings — a preview of adjective agreement:
    # drogi + masculine (Drogi Bracie!), droga + feminine
    # (Droga Mamo!). The curated lists are gender-pure on purpose.
    {"id": "voc-drogi", "before": "Drogi", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": [],
     "noun_ids": [4, 5, 6, 7, 8, 9, 10, 15, 101, 102, 114],
     "label": "letter: drogi ___!"},
    {"id": "voc-droga", "before": "Droga", "after": "!",
     "case": "vocative", "tags": [],
     "noun_tags": [],
     "noun_ids": [62, 63, 64, 65, 66, 67, 151, 152, 153, 154, 401],
     "label": "letter: droga ___!"},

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

    # Instrumental plural: companionship in the plural (idziemy z
    # kolegami, z rodzicami) and the plural predicate of być (oni
    # są studentami, nauczycielami).
    {"id": "pl-z", "before": "Idziemy do kina z", "after": ".",
     "case": "instrumental", "tags": ["prepositions"], "number": "plural",
     "noun_tags": ["person"],
     "label": "plural: z ___ (idziemy z kolegami, z rodzicami)"},
    {"id": "pl-sa", "before": "Oni są", "after": ".",
     "case": "instrumental", "tags": ["verbs"], "number": "plural",
     "noun_ids": [11, 12, 13, 19, 22, 104, 105, 106, 107, 116, 117,
                  118, 119, 201, 202, 206, 215, 303],
     "label": "plural: oni są ___ (studentami, lekarzami...)"},

    # Accusative plural: liking whole groups (lubię studentów, psy)
    # and the market shopping list (kupuję jajka, jabłka, ziemniaki).
    {"id": "pl-lubie", "before": "Lubię", "after": ".",
     "case": "accusative", "tags": ["verbs"], "number": "plural",
     "noun_tags": ["person", "animal"],
     "label": "plural: lubić ___ (studentów, psy, kobiety...)"},
    {"id": "pl-kupuje", "before": "Kupuję", "after": "na targu.",
     "case": "accusative", "tags": ["verbs"], "number": "plural",
     "noun_tags": [],
     "noun_ids": [189, 190, 241, 244, 245, 246, 317],
     "label": "plural: kupować ___ (jajka, jabłka, ziemniaki...)"},

    # Vocative plural: addressing a whole group. The plural vocative
    # is always identical to the nominative plural (Cześć, chłopcy!),
    # which is itself the lesson.
    {"id": "pl-voc-czesc", "before": "Cześć,", "after": "!",
     "case": "vocative", "tags": [], "number": "plural",
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "plural: cześć, ___! (chłopcy, panie...)"},
    {"id": "pl-voc-do-widzenia", "before": "Do widzenia,", "after": "!",
     "case": "vocative", "tags": [], "number": "plural",
     "noun_tags": ["person"],
     "exclude_ids": [30, 175, 209, 409, 410, 411],
     "label": "plural: do widzenia, ___!"},

    # Nominative plural (mianownik liczby mnogiej): the plural
    # itself is the lesson. The prompt shows the singular
    # ((friend: kolega)), the blank is its plural: To są ___.
    # The frames accept any noun with a plural nominative — the
    # quiz engine filters out singular-only nouns (mleko, miłość) —
    # while gender and personhood narrowing happens through the URL
    # tags (?tags=nominative,plural,masculine_personal etc.), not
    # here, because those filters are the drill, not the sentence.
    {"id": "pl-to-sa", "before": "To są", "after": ".",
     "case": "nominative", "tags": [], "number": "plural",
     "noun_tags": None,
     "label": "plural: to są ___ (koledzy, psy, samochody...)"},
    {"id": "pl-tu-sa", "before": "Tu są", "after": ".",
     "case": "nominative", "tags": [], "number": "plural",
     "noun_tags": None,
     "label": "plural: tu są ___"},
]
