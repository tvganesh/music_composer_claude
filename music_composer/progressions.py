"""Chord progression library, organised by level -> mode -> section.

Each progression is a space-separated string of Roman numerals. A chord lasts
one bar unless it carries a length suffix, e.g. "I:2" (two bars) or "V:0.5".

Verse 2 reuses the verse progression; its second half changes one chord so it
sounds familiar but not identical. At Basic that is a diatonic substitution from
SUBSTITUTIONS; at Intermediate and Advanced it is modal interchange (a chord
borrowed from the parallel key, MODAL_SUBSTITUTIONS) whenever the verse allows.
Chorus 2 repeats the chorus progression.

The church modes (Dorian, Phrygian, Lydian, Mixolydian) have their own library,
MODE_PROGRESSIONS, with Basic (triads) and rich (Intermediate and Advanced) tiers.
"""
from __future__ import annotations

import random
import re

PROGRESSIONS = {
    "basic": {
        "major": {
            "intro":  ["I IV I V", "vi IV I V", "I vi IV V", "IV I IV V"],
            "verse":  ["I vi IV V", "I IV vi V", "I iii IV V", "I vi ii V"],
            "chorus": ["IV V iii vi", "IV I V vi", "vi IV I V", "IV V I vi"],
            "ending": ["IV V I:2", "ii V I:2", "vi IV V I"],
        },
        "minor": {
            # Upper-case V is the harmonic-minor dominant (raised 7th).
            "intro":  ["i VI III VII", "i iv i V", "i VII VI V", "i VI iv V"],
            "verse":  ["i VI III VII", "i iv VII III", "i VII VI V", "i VI iv V"],
            "chorus": ["VI VII i V", "VI III VII V", "iv VII III VI", "VI iv i V"],
            "ending": ["iv V i:2", "VI VII i:2", "VI iv V i"],
        },
    },
    # Sevenths, ii-V-I, sus chords and simple modal changes: borrowed iv and bVII
    # in major (Mixolydian colour), the Dorian IV and v7 in minor.
    "intermediate": {
        "major": {
            "intro":  ["Imaj7 IVmaj7 Imaj7 V7sus4", "vi7 IVmaj7 Imaj7 V7", "Imaj7 iii7 IVmaj7 Vsus4",
                       "IVmaj7 Imaj7 ii7 V7"],
            "verse":  ["Imaj7 vi7 ii7 V7", "Imaj7 iii7 IVmaj7 V7sus4", "Imaj7 IVmaj7 vi7 V7",
                       "Isus2 vi7 IVmaj7 V7"],
            "chorus": ["IVmaj7 V7 iii7 vi7", "IVmaj7 Imaj7 bVII IV", "ii7 V7 Imaj7 vi7",
                       "IVmaj7 iv Imaj7 V7"],
            "ending": ["ii7 V7 Imaj7:2", "IVmaj7 iv Imaj7:2", "ii7 V7sus4 V7 Imaj7:2"],
        },
        "minor": {
            "intro":  ["i7 VImaj7 IIImaj7 VII7", "i7 iv7 i7 V7", "i7 IV i7 IV", "VImaj7 VII7 i7 V7sus4"],
            "verse":  ["i7 iv7 VII7 IIImaj7", "i7 VImaj7 iiø7 V7", "i7 IV VImaj7 V7", "i7 v7 VImaj7 VII7"],
            "chorus": ["VImaj7 VII7 i7 V7", "iv7 VII7 IIImaj7 VImaj7", "VImaj7 iv7 i7 V7",
                       "IIImaj7 VII7 VImaj7 V7sus4"],
            "ending": ["iiø7 V7 i:2", "iv7 V7sus4 V7 i:2", "VImaj7 VII7 i:2"],
        },
    },
    # Modal interchange (bVI, bVII, iv6), secondary dominants (V7/vi, V7/ii, V7/iv),
    # diminished passing chords (#i°7, #vii°7), 9ths and add9, the Neapolitan (bII),
    # the minor line cliché (i, i(maj7), i7, i6) and the Picardy third (minor song ending on I).
    "advanced": {
        "major": {
            "intro":  ["Imaj9 IVmaj7 bVImaj7 V7sus4", "Imaj7 V7/vi vi7 IVmaj7", "IVmaj9 iv6 Imaj7 V7sus4",
                       "Iadd9 bVII IVadd9 V7sus4"],
            "verse":  ["Imaj7 V7/vi vi7 ii7:0.5 V7:0.5", "Imaj7 #i°7 ii7 V7", "Imaj9 vi7 bVImaj7 V7sus4",
                       "Imaj7 iii7 V7/ii ii7:0.5 V7:0.5"],
            "chorus": ["IVmaj7 V7/vi vi7 bVII9", "IVmaj7 iv6 iii7 vi7", "ii7 V7 iii7 V7/ii",
                       "bVImaj7 bVII9 Imaj7 V7sus4"],
            "ending": ["bVImaj7 bVII Imaj9:2", "IVmaj7 iv6 Imaj9:2", "V7/V V7sus4 V7 Imaj9:2"],
        },
        "minor": {
            "intro":  ["i imaj7 i7 i6", "i9 VImaj7 IIImaj7 VII7", "i7 bII i7 V7sus4", "VImaj7 IV i9 V7"],
            "verse":  ["i imaj7 i7 i6", "i7 V7/iv iv7 V7", "i7 iv7 bII V7", "i9 VImaj7 iiø7 V7"],
            "chorus": ["VImaj7 VII7 i9 V7", "iv7 VII9 IIImaj7 V7/iv", "VImaj7 IV i7 V7",
                       "i7 bII VImaj7 #vii°7"],
            "ending": ["iv6 V7 I:2", "bII V7 i:2", "VImaj7 #vii°7 i:2", "iiø7 V7 I:2"],
        },
    },
}

LEVEL_INFO = {
    "basic": "Triads from the key, with the major V in minor keys.",
    "intermediate": "Seventh chords, ii–V–I, sus chords and modal colour: borrowed iv and ♭VII in major, "
                    "the Dorian IV in minor. Verse 2 borrows a chord from the parallel key.",
    "advanced": "Modal interchange (♭VI, ♭VII, iv6), secondary dominants, diminished passing chords, "
                "9ths, the Neapolitan ♭II, the minor line cliché and the Picardy third. "
                "Verse 2 borrows a chord from the parallel key.",
}

# Chords that can stand in for each other (shared tones / same function).
SUBSTITUTIONS = {
    "basic": {
        "major": {"I": ["vi"], "ii": ["IV"], "iii": ["vi"], "IV": ["ii"], "V": ["iii"], "vi": ["iii", "IV"]},
        "minor": {"i": ["III"], "III": ["VI"], "iv": ["VI"], "VI": ["iv", "III"], "VII": ["v"]},
    },
    "intermediate": {
        "major": {"Imaj7": ["vi7"], "vi7": ["iii7", "IVmaj7"], "iii7": ["vi7"], "ii7": ["IVmaj7"],
                  "IVmaj7": ["ii7", "iv"], "V7": ["V7sus4"], "Isus2": ["Imaj7"]},
        "minor": {"i7": ["IIImaj7"], "iv7": ["IV", "iiø7"], "VII7": ["v7"], "IIImaj7": ["VImaj7"],
                  "VImaj7": ["iv7", "IIImaj7"], "iiø7": ["iv7"], "v7": ["VII7"], "IV": ["iv7"]},
    },
    "advanced": {
        "major": {"V7/vi": ["iii7"], "vi7": ["bVImaj7", "iii7"], "#i°7": ["V7/ii"], "ii7": ["IVmaj7"],
                  "iii7": ["V7/vi"], "V7/ii": ["#i°7"], "IVmaj7": ["iv6", "ii7"], "bVImaj7": ["iv6"]},
        "minor": {"i7": ["V7/iv", "VImaj7"], "V7/iv": ["VII7"], "iv7": ["bII", "iiø7"],
                  "bII": ["iiø7"], "VImaj7": ["IV", "bII"], "iiø7": ["bII"]},
    },
}

# Modal interchange for Verse 2: the same chord function, borrowed from the parallel key.
#   major <- parallel minor: vi7 -> bVImaj7 or iv7, ii7 -> iiø7, iii7 -> bIIImaj7, IVmaj7 -> iv7
#                            (in C: Am7 -> Abmaj7/Fm7, Dm7 -> Dm7b5, Em7 -> Ebmaj7, Fmaj7 -> Fm7)
#   minor <- Dorian / melodic and harmonic minor / Phrygian:
#            iv7 -> IV7, iiø7 -> ii7, v7 -> V7, VImaj7 -> bIImaj7
#            (in D minor: Gm7 -> G7, Em7b5 -> Em7, Am7 -> A7, Bbmaj7 -> Ebmaj7)
MODAL_SUBSTITUTIONS = {
    "major": {"vi7": ["bVImaj7", "iv7"], "ii7": ["iiø7"], "iii7": ["bIIImaj7"], "IVmaj7": ["iv7"]},
    "minor": {"iv7": ["IV7"], "iiø7": ["ii7"], "v7": ["V7"], "VImaj7": ["bIImaj7"]},
}
MODAL_LEVELS = ("intermediate", "advanced")

# Church modes (Key modes beyond major and minor). Every chord is diatonic to the
# mode, there is no major V, and phrases lean on the mode's signature chord:
#   Dorian      i -> IV       (Am -> D: the raised 6th)        answers come home from IV
#   Phrygian    i -> bII      (Am -> Bb: the flat 2nd)         answers come home from bII
#   Lydian      I -> II       (C -> D: the raised 4th)         answers come home from II
#   Mixolydian  I -> bVII     (C -> Bb: the flat 7th)          answers come home from bVII
# Numerals follow the parallel minor (Dorian, Phrygian) or major (Lydian,
# Mixolydian), as in theory.py. "basic" is triads (the Basic level); "rich" adds
# sevenths, 9ths and add9 (Intermediate and Advanced).
MODE_PROGRESSIONS = {
    "dorian": {
        "basic": {
            "intro":  ["i IV i IV", "i VII IV i", "i v IV i"],
            "verse":  ["i IV VII IV", "i III VII IV", "i v IV VII", "i VII III IV"],
            "chorus": ["III VII i IV", "IV III VII IV", "v IV VII IV"],
            "ending": ["VII IV i:2", "v IV i:2", "ii IV i:2"],
        },
        "rich": {
            "intro":  ["i9 IV9 i9 IV9", "i7 VIImaj7 IV7 i7", "i7 v7 IVadd9 i7"],
            "verse":  ["i7 IV7 VIImaj7 IV9", "i9 IIImaj7 VIImaj7 IV7", "i7 v7 IVadd9 VIImaj7",
                       "i7 ii7 IIImaj7 IV7"],
            "chorus": ["IIImaj7 VIImaj7 i7 IV7", "IVadd9 IIImaj7 VIImaj7 IV7", "v7 IV9 VIImaj7 IV7"],
            "ending": ["VIImaj7 IV9 i9:2", "v7 IV7 i9:2", "ii7 IV7 i9:2"],
        },
    },
    "phrygian": {
        "basic": {
            "intro":  ["i bII i bII", "i bII III bII", "i vii VI bII"],
            "verse":  ["i bII III bII", "i vii VI bII", "i iv III bII", "i III iv vii"],
            "chorus": ["VI vii i bII", "III vii VI bII", "iv VI vii bII"],
            "ending": ["vii bII i:2", "iv bII i:2", "VI bII i:2"],
        },
        "rich": {
            "intro":  ["i7 bIImaj7 i7 bIImaj7", "i7 bIImaj7 III7 bIImaj7", "isus4 i7 bIIadd9 i7"],
            "verse":  ["i7 bIImaj7 III7 bIImaj7", "i7 vii7 VImaj7 bIImaj7", "i7 iv7 III7 bIImaj7",
                       "i7 III7 iv7 vii7"],
            "chorus": ["VImaj7 vii7 i7 bIImaj7", "III7 vii7 VImaj7 bIIadd9", "iv7 VImaj7 vii7 bIImaj7"],
            "ending": ["vii7 bIImaj7 i7:2", "iv7 bIImaj7 i:2", "VImaj7 bIImaj7 isus4 i"],
        },
    },
    "lydian": {
        "basic": {
            "intro":  ["I II I II", "I II iii II", "I vi II I"],
            "verse":  ["I II iii II", "I vi vii II", "I II V vi", "I iii vii II"],
            "chorus": ["vi vii V II", "iii vi V II", "V vi vii II"],
            "ending": ["vii II I:2", "vi II I:2", "V II I:2"],
        },
        "rich": {
            "intro":  ["Imaj7 II7 Imaj7 II7", "Imaj9 IIadd9 vii7 IIadd9", "Isus2 II7 Imaj7 II7"],
            "verse":  ["Imaj7 II7 iii7 II7", "Imaj9 vi7 vii7 II7", "Imaj7 IIadd9 Vmaj7 vi7",
                       "Imaj7 iii7 vii7 II7"],
            "chorus": ["vi7 vii7 Vmaj7 II7", "iii7 vi7 Vmaj7 IIadd9", "Vmaj7 vi7 vii7 II7"],
            "ending": ["vii7 II7 Imaj7:2", "vi7 IIadd9 Imaj9:2", "Vmaj7 II7 Imaj7:2"],
        },
    },
    "mixolydian": {
        "basic": {
            "intro":  ["I bVII IV I", "I bVII I bVII", "I v IV I"],
            "verse":  ["I bVII IV bVII", "I v IV bVII", "I IV v bVII", "I vi IV bVII"],
            "chorus": ["IV bVII I IV", "vi IV v bVII", "bVII IV I bVII"],
            "ending": ["IV bVII I:2", "v bVII I:2", "bVII IV I:2"],
        },
        "rich": {
            "intro":  ["I7 bVIIadd9 IVadd9 I7", "Iadd9 bVIImaj7 Iadd9 bVIImaj7", "I9 v7 IVmaj7 I9"],
            "verse":  ["Iadd9 bVIImaj7 IVmaj7 bVIIadd9", "I7 v7 IVadd9 bVIImaj7", "Iadd9 IVmaj7 v7 bVIImaj7",
                       "I7 vi7 IVmaj7 bVIIadd9"],
            "chorus": ["IVmaj7 bVIImaj7 Iadd9 IVadd9", "vi7 IVmaj7 v7 bVIImaj7", "bVIIadd9 IVmaj7 I7 bVIImaj7"],
            "ending": ["IVmaj7 bVIImaj7 Iadd9:2", "v7 bVIIadd9 I:2", "bVIImaj7 IVadd9 I9:2"],
        },
    },
}

# Verse 2 changes one chord for another of the same mode (both tiers in one table).
MODE_SUBSTITUTIONS = {
    "dorian": {"IV": ["ii"], "ii": ["IV"], "VII": ["v", "III"], "III": ["VII"], "v": ["VII"],
               "IV7": ["ii7"], "IV9": ["ii7"], "IVadd9": ["ii7"], "ii7": ["IV7"],
               "VIImaj7": ["v7", "IIImaj7"], "IIImaj7": ["VIImaj7"], "v7": ["VIImaj7"]},
    "phrygian": {"bII": ["vii"], "III": ["VI"], "VI": ["iv", "III"], "iv": ["VI"], "vii": ["III"],
                 "bIImaj7": ["vii7"], "bIIadd9": ["vii7"], "III7": ["VImaj7"], "VImaj7": ["iv7", "III7"],
                 "iv7": ["VImaj7"], "vii7": ["III7"]},
    "lydian": {"II": ["vii"], "vii": ["II"], "iii": ["vi"], "vi": ["iii"], "V": ["iii"],
               "II7": ["vii7"], "IIadd9": ["vii7"], "vii7": ["II7"], "iii7": ["vi7"], "vi7": ["iii7"],
               "Vmaj7": ["iii7"]},
    "mixolydian": {"bVII": ["v"], "v": ["bVII"], "IV": ["ii", "vi"], "vi": ["IV"], "ii": ["IV"],
                   "bVIImaj7": ["v7"], "bVIIadd9": ["v7"], "v7": ["bVIImaj7"], "IVmaj7": ["ii7"],
                   "IVadd9": ["ii7"], "vi7": ["IVmaj7"], "ii7": ["IVmaj7"]},
}

# The chord an answer phrase comes home from, (Basic, Intermediate/Advanced).
MODE_CADENCE = {"dorian": ("IV", "IV7"), "phrygian": ("bII", "bIImaj7"),
                "lydian": ("II", "II7"), "mixolydian": ("bVII", "bVIImaj7")}

# What each scale sounds like, for the web app and the README.
SCALE_INFO = {
    "major": ("Major", "Major (Ionian): bright and settled. Phrases come home from V."),
    "minor": ("Minor", "Minor (Aeolian): sad and serious. Phrases come home from the major V."),
    "dorian": ("Dorian", "Minor with a raised 6th (F♯ in A minor): wistful, hopeful sadness. "
                         "Its signature is i → IV (Am → D), and phrases come home from IV."),
    "phrygian": ("Phrygian", "Minor with a flat 2nd (B♭ in A minor): dark, Spanish, menacing. "
                             "Phrases come home from ♭II (B♭ → Am)."),
    "lydian": ("Lydian", "Major with a raised 4th (F♯ in C major): dreamy, floating, full of wonder. "
                         "Phrases come home from II (D → C)."),
    "mixolydian": ("Mixolydian", "Major with a flat 7th (B♭ in C major): earthy, rock and folk. "
                                 "Phrases come home from ♭VII (B♭ → C)."),
}

LEVELS = tuple(PROGRESSIONS)


def parse_progression(spec: str) -> list:
    """'IV V I:2' -> [('IV', 1.0), ('V', 1.0), ('I', 2.0)]"""
    out = []
    for token in spec.split():
        roman, _, bars = token.partition(":")
        out.append((roman, float(bars) if bars else 1.0))
    return out


def _degree(token: str) -> str:
    """'bVImaj7' -> 'bVI', 'iv7' -> 'IV': the chord's root as a scale degree."""
    m = re.match(r"([b#]?)(VII|VI|V|IV|III|II|I)", token, re.IGNORECASE)
    return m.group(1) + m.group(2).upper() if m else token


def substitute(prog: list, table: dict, rng: random.Random, keep_resolutions: bool = False) -> list:
    """Replace one inner chord (not the first or last) with a substitute that
    doesn't duplicate its neighbours. Returns the progression unchanged if no
    substitution is possible. keep_resolutions: the chord a secondary dominant
    resolves to keeps its root (E7 -> Am7 may become E7 -> A7, never E7 -> Fm7)."""
    options = []
    for i in range(1, len(prog) - 1):
        roman, bars = prog[i]
        resolves_here = keep_resolutions and "/" in prog[i - 1][0]
        for alt in table.get(roman, []):
            if resolves_here and _degree(alt) != _degree(roman):
                continue  # A7 -> Dm7 may become A7 -> D7, but not A7 -> something else
            if alt not in (prog[i - 1][0], prog[i + 1][0]):
                options.append((i, alt, bars))
    if not options:
        return list(prog)
    i, alt, bars = rng.choice(options)
    new = list(prog)
    new[i] = (alt, bars)
    return new


def is_tonic(token: str) -> bool:
    """'I', 'i7', 'Imaj9', 'Isus4' are the home chord; 'IV', 'iii', 'bII', 'V7/ii' are not."""
    return re.match(r"[Ii](?![IiVv])", token) is not None and "/" not in token


# Chords that lead convincingly into the home chord at the end of an answer phrase.
_CADENTIAL = {"V", "VII", "#VII", "bVII", "IV", "#IV", "II", "bII"}


def home_chords(verse: list, mode: str, rich: bool) -> tuple:
    """(tonic, dominant) tokens for answer phrases: the verse's own opening tonic
    (keeping its colour, e.g. i7 or Imaj9) unless it is a sus chord, and the chord
    that leads home: V or V7, or a mode's signature chord (MODE_CADENCE)."""
    first = verse[0][0]
    upper = mode in ("major", "lydian", "mixolydian")
    tonic = first if is_tonic(first) and "sus" not in first else ("I" if upper else "i")
    if mode in MODE_CADENCE:
        return tonic, MODE_CADENCE[mode][1 if rich else 0]
    return tonic, "V7" if rich else "V"


def answer_phrase(prog: list, tonic: str, dominant: str) -> list:
    """The 'answer' to a 4-bar progression: the same first two bars, the next
    chords squeezed into bar 3, and the home chord in bar 4.
        I vi IV V   ->  I vi IV:0.5 V:0.5 I
        IV V iii vi ->  IV V iii:0.5 V:0.5 I   (vi doesn't lead home, so V does)
    A progression that already ends on the home chord answers itself."""
    last = prog[-1][0]
    if is_tonic(last):
        return list(prog)
    pre = last if "/" not in last and _degree(last) in _CADENTIAL else dominant
    head, t, third = [], 0.0, None
    for roman, bars in prog:
        if t < 2 - 1e-9:
            head.append((roman, min(bars, 2 - t)))
        if third is None and t + bars > 2 + 1e-9:
            third = roman  # the chord sounding at the start of bar 3
        t += bars
    third = third or pre
    bar3 = [(pre, 1.0)] if third == pre else [(third, 0.5), (pre, 0.5)]
    return head + bar3 + [(tonic, 1.0)]


def fill_bars(prog: list, bars: float) -> list:
    """Repeat a progression until it covers `bars` bars (truncating the last chord)."""
    out, total = [], 0.0
    while total < bars - 1e-9:
        for roman, length in prog:
            if total >= bars - 1e-9:
                break
            length = min(length, bars - total)
            out.append((roman, length))
            total += length
    return out
