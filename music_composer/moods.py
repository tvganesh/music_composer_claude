"""Moods: a preset over the generator's musical choices.

A mood sets
  * the chord progressions (its own library, per key mode and level tier),
  * the Verse 2 substitutions that go with them,
  * the melody's shape, density, leaps, register, articulation and loudness,
  * how loud the chords are,
  * the patterns of the optional Bass and Drums guide tracks (see groove.py),
  * a suggested scale and tempo, and optionally a time signature and song form (the
    UI and CLI apply them; you can override),
  * optionally "reharmonize": Chorus 2 repeats the chorus melody over new chords
    drawn from the mood's "reharm_pool" (Mystery; see arranger.py).

Mood "none" is the original behaviour: the level's progressions and the default
melody style, so every existing seed gives exactly the same song.

Progressions follow the rules in progressions.py ("I:2" lasts two bars). They are
keyed by "major" and "minor", and a mood may add a mode ("dorian", "lydian"): in a mode it
has no chords for, a mood uses the mode's own library (MODE_PROGRESSIONS).
Level "basic" uses the mood's "basic" tier (triads); "intermediate" and
"advanced" use its "rich" tier (sevenths and colour chords).
"""
from __future__ import annotations

from .melody import DEFAULT_STYLE, MelodyStyle

NONE = "none"


def _tier(level: str) -> str:
    return "basic" if level == "basic" else "rich"


MOODS = {
    NONE: {
        "label": "None",
        "hint": "No mood: the level's own chord library and the standard melody.",
        "scale": None, "tempo": None,
        "melody": DEFAULT_STYLE,
        "chord_velocity": 0,
        "bass": "root-fifth",
        "riff_program": 29,  # GM 30: Overdriven Guitar
        "drums": "straight",
    },

    # Bright major chords, rising lines with some leaps, detached notes, brisk tempo.
    "happy": {
        "label": "Happy",
        "hint": "Bright major harmony, rising and bouncy melody, brisk tempo. In minor keys it "
                "leans on the Dorian IV and ends on a major tonic.",
        "scale": "major", "tempo": 120,
        "progressions": {
            "major": {
                "basic": {
                    "intro":  ["I IV I V", "I V IV V", "I IV V IV"],
                    "verse":  ["I V vi IV", "I IV V IV", "I vi IV V", "I IV ii V"],
                    "chorus": ["IV V I vi", "I V IV V", "IV I V I"],
                    "ending": ["IV V I:2", "ii V I:2", "IV I V I"],
                },
                "rich": {
                    "intro":  ["Iadd9 IVadd9 Iadd9 V7sus4", "Imaj7 IVmaj7 Imaj7 V7"],
                    "verse":  ["Iadd9 V vi7 IVadd9", "Imaj7 IVmaj7 ii7 V7", "Imaj7 V7/vi vi7 IVmaj7",
                               "Iadd9 iii7 IVmaj7 V7sus4"],
                    "chorus": ["IVmaj7 V7 iii7 vi7", "IVadd9 V Iadd9 vi7", "ii7 V7 Imaj7 IVmaj7"],
                    "ending": ["ii7 V7 Iadd9:2", "IVmaj7 V7sus4 Imaj7:2", "IVadd9 V7 Imaj9:2"],
                },
            },
            "minor": {
                "basic": {
                    "intro":  ["i IV i IV", "III VII i IV"],
                    "verse":  ["i IV VII III", "i VII VI VII", "i IV III VII", "III VII i IV"],
                    "chorus": ["III VII IV i", "VI VII III IV", "III VII VI VII"],
                    "ending": ["VI VII I:2", "IV V I:2", "VII IV i:2"],
                },
                "rich": {
                    "intro":  ["i7 IV i7 IV", "IIImaj7 VII i7 IV"],
                    "verse":  ["i7 IV VII IIImaj7", "i9 IV9 VIIadd9 IIImaj7", "i7 v7 IV VII",
                               "IIImaj7 VII7 i7 IV"],
                    "chorus": ["IIImaj7 VII IV7 i7", "VImaj7 VII7 IIImaj7 IV", "IIIadd9 VII IV i7"],
                    "ending": ["VImaj7 VII7 Imaj7:2", "iv7 V7 I:2", "IV7 VII Iadd9:2"],
                },
            },
        },
        "substitutions": {
            "major": {"V": ["iii"], "vi": ["IV", "iii"], "IV": ["ii", "vi"], "ii": ["IV"],
                      "vi7": ["iii7"], "IVadd9": ["ii7"], "IVmaj7": ["ii7", "IVadd9"], "ii7": ["IVmaj7"],
                      "iii7": ["V7/vi"], "V7/vi": ["iii7"]},
            "minor": {"IV": ["VI"], "VII": ["v"], "VI": ["IV"], "i": ["III"],
                      "IV9": ["IV7"], "VIIadd9": ["VII7"], "v7": ["VII7"], "VII7": ["v7"], "i7": ["IIImaj7"]},
        },
        "melody": MelodyStyle(
            density={"A": "medium", "B": ("busy",), "H": "busy", "C": "medium"},
            shapes={"A": "arch", "B": "rise", "H": "rise", "C": "arch"},
            step_weights=(0.10, 0.44, 0.28, 0.13, 0.05),
            register_shift=2, velocity_shift=4, gate=0.82, hook_repeat=0.7,
        ),
        "chord_velocity": 2,
        "bass": "bounce",
        "riff_program": 27,  # GM 28: Electric Guitar (clean)
        "drums": "pop",
    },

    # Minor colour, falling stepwise lines, sparse and legato, slow and soft. The minor line
    # cliché (i imaj7 i7 i6) only passes through, inside bar 2 of a verse: as a bare 4-bar intro
    # in 3/4 it sounds like a quote of "Chim Chim Cher-ee", which upload checks may flag.
    "sad": {
        "label": "Sad",
        "hint": "Minor colour (vi, borrowed iv in major), falling stepwise melody, long soft notes, "
                "slow half-time feel.",
        "scale": "minor", "tempo": 72,
        "progressions": {
            "major": {
                "basic": {
                    "intro":  ["vi IV I V", "I iii vi IV", "IV iv I V"],
                    "verse":  ["vi IV I V", "I iii vi IV", "vi iii IV I", "I V vi iii"],
                    "chorus": ["IV I V vi", "IV iv I vi", "ii V vi IV"],
                    "ending": ["IV iv I:2", "vi IV I:2", "ii iv I:2"],
                },
                "rich": {
                    "intro":  ["vi7 IVmaj7 Imaj7 V7sus4", "IVmaj7 iv6 Imaj7 V7sus4"],
                    "verse":  ["vi7 IVmaj7 Imaj7 V7sus4", "Imaj7 iii7 vi7 IVmaj7", "vi7 iii7 IVmaj7 Imaj7",
                               "Imaj7 V7/vi vi7 iv6"],
                    "chorus": ["IVmaj7 Imaj7 V7 vi7", "IVmaj7 iv6 iii7 vi7", "ii7 V7 vi7 IVmaj7"],
                    "ending": ["IVmaj7 iv6 Imaj7:2", "ii7 iv6 Imaj7:2", "vi7 IVmaj7 iv6 Imaj7"],
                },
            },
            "minor": {
                "basic": {
                    "intro":  ["i VI iv V", "i iv VI V"],
                    "verse":  ["i VI III VII", "i iv VI V", "i VII VI V", "i v iv V"],
                    "chorus": ["VI III VII i", "iv i VI V", "VI iv i V"],
                    "ending": ["iv V i:2", "VI iv V i", "iv VI i:2"],
                },
                "rich": {
                    "intro":  ["i9 VImaj7 iiø7 V7", "i7 VImaj7 iv7 V7sus4"],
                    "verse":  ["i7 VImaj7 IIImaj7 VII7", "i9 imaj7:0.5 i7:0.5 iv6 V7sus4", "i7 iv7 VImaj7 V7",
                               "i9 iv7 VII7 IIImaj7"],
                    "chorus": ["VImaj7 IIImaj7 VII7 i7", "iv7 i7 VImaj7 V7", "VImaj7 iv7 i9 V7sus4"],
                    "ending": ["iv6 V7 i:2", "iiø7 V7 i:2", "VImaj7 iv6 i:2"],
                },
            },
        },
        "substitutions": {
            "major": {"IV": ["ii", "iv"], "I": ["vi"], "iii": ["V"], "vi": ["iii"], "V": ["iii"],
                      "IVmaj7": ["ii7", "iv6"], "Imaj7": ["vi7"], "iii7": ["V7/vi"], "vi7": ["iii7"],
                      "V7/vi": ["iii7"]},
            "minor": {"VI": ["iv", "III"], "III": ["VI"], "iv": ["VI"], "VII": ["v"], "v": ["VII"],
                      "VImaj7": ["iv7"], "IIImaj7": ["VImaj7"], "imaj7": ["i"], "i7": ["imaj7", "VImaj7"],
                      "iv7": ["iiø7", "VImaj7"]},
        },
        "melody": MelodyStyle(
            density={"A": "medium", "B": ("sparse",), "H": "medium", "C": "sparse"},
            shapes={"A": "fall", "B": "arch", "H": "arch", "C": "fall"},
            step_weights=(0.10, 0.62, 0.20, 0.06, 0.02),
            register_shift=-3, velocity_shift=-10, gate=0.99, hook_repeat=0.5,
        ),
        "chord_velocity": -8,
        "bass": "walk",
        "riff_program": 27,  # GM 28: Electric Guitar (clean)
        "drums": "halftime",
    },

    # Phrygian bII, rock bVI-bVII-I, repeated notes and leaps, short loud notes, fast. No major
    # sevenths: they sound lush, and turn to mush under a distorted guitar.
    "angry": {
        "label": "Angry",
        "hint": "Dark, driving harmony (Phrygian ♭II, ♭VI–♭VII–I), riff-like melody with repeated notes "
                "and leaps, short loud notes, fast tempo.",
        "scale": "minor", "tempo": 140,
        "progressions": {
            "major": {
                "basic": {
                    "intro":  ["I bVII I bVII", "I bVI bVII I", "I bIII IV I"],
                    "verse":  ["I bVII IV I", "I bVI bVII I", "I bIII bVII IV", "I bII I bVII"],
                    "chorus": ["bVI bVII I bVII", "IV bVII I bIII", "bIII IV bVI bVII"],
                    "ending": ["IV bVII I:2", "bVI bVII I:2", "bIII IV I:2"],
                },
                "rich": {
                    "intro":  ["I7 bVII I7 bVII", "I7 bVI bVII I7"],
                    "verse":  ["I7 bVII IV7 I7", "I7 bVI bVII7 I7", "Isus4 bIII bVII IV7", "I7 bII I7 bVII"],
                    "chorus": ["bVI bVII7 I7 bVII", "IV7 bVII I7 bIII", "bIII IV7 bVI bVII7"],
                    "ending": ["bVI bVII7 I7:2", "IV7 bVII7 I:2", "bII bVII Isus4 I"],
                },
            },
            "minor": {
                "basic": {
                    "intro":  ["i bII i bII", "i VI VII i", "i iv V i"],
                    "verse":  ["i bII i VII", "i VI VII i", "i iv bII V", "i VII VI V"],
                    "chorus": ["VI VII i V", "i bII VI V", "iv VI bII V"],
                    "ending": ["bII V i:2", "VI VII i:2", "iv bII i:2"],
                },
                "rich": {
                    "intro":  ["i7 bII i7 bII", "i VI VII7 i", "i iv7 V7 i"],
                    "verse":  ["i7 bII i7 VII7", "i VI VII7 i7", "i7 iv7 bII V7", "i V7/iv iv7 V7"],
                    "chorus": ["VI VII7 i7 V7", "i7 bII VI V7", "iv7 VI bII V7"],
                    "ending": ["bII V7 i:2", "VI VII7 i:2", "iv7 bII V7 i"],
                },
            },
        },
        "substitutions": {
            "major": {"bVII": ["bIII"], "IV": ["bVI"], "bVI": ["IV"], "bIII": ["bVI"], "bII": ["bVII"],
                      "I": ["bVI"],
                      "IV7": ["bVI"], "bVII7": ["bIII"], "I7": ["bVI"]},
            "minor": {"bII": ["VI"], "i": ["VI"], "VI": ["iv", "bII"], "VII": ["v"], "iv": ["bII"],
                      "VII7": ["bII"], "i7": ["VI"], "iv7": ["bII"], "V7/iv": ["VII7"]},
        },
        "melody": MelodyStyle(
            density={"A": "busy", "B": ("busy",), "H": "busy", "C": "medium"},
            shapes={"A": "arch", "B": "rise", "H": "arch", "C": "fall"},
            step_weights=(0.28, 0.30, 0.20, 0.14, 0.08),
            register_shift=0, velocity_shift=14, gate=0.6, hook_repeat=0.9,
        ),
        "chord_velocity": 12,
        "bass": "drive",
        "riff_program": 30,  # GM 31: Distortion Guitar
        "plain_chords": True,  # in a mode too: Cmaj7 -> C, Bbmaj7 -> Bb
        "drums": "drive",
    },

    # Chromatic mediants, augmented and minor-major chords, high sparse lines, slow and very soft.
    "eerie": {
        "label": "Eerie",
        "hint": "Haunting chromatic harmony (chromatic mediants, augmented and minor-major chords), "
                "a thin, sparse melody, a low pedal bass and ritual-like percussion, slow and quiet.",
        "scale": "minor", "tempo": 64,
        "progressions": {
            "major": {
                "basic": {
                    "intro":  ["I bVI I bVI", "I bIII bVI I"],
                    "verse":  ["I bVI iv I", "I I+ vi bVI", "I bIII bVI iv", "I bII bVI iv"],
                    "chorus": ["bVI iv I I+", "bIII bVI iv I", "iv bVI bIII I+"],
                    "ending": ["iv bVI I:2", "bVI bII I:2", "iv bII I:2"],
                },
                "rich": {
                    "intro":  ["I bVImaj7 I bVImaj7", "I #iv° iv6 I"],
                    "verse":  ["I bVImaj7 iv6 I", "I I+ vi7 bVImaj7", "Imaj7 bIIImaj7 bVImaj7 iv6",
                               "I #iv°7 iv6 I"],
                    "chorus": ["bVImaj7 iv6 I I+", "bIIImaj7 bVImaj7 iv6 I", "iv6 bVImaj7 bII I+"],
                    "ending": ["bVImaj7 bII I:2", "iv6 bII I:2", "iv6 #iv°7 I:2"],
                },
            },
            "minor": {
                "basic": {
                    "intro":  ["i vi i vi", "i iv i bII"],
                    "verse":  ["i III+ VI iv", "i vi iv i", "i bII i V", "i iv vi V"],
                    "chorus": ["VI vi i V", "iv vi bII V", "i III+ iv V"],
                    "ending": ["iv vi i:2", "bII V i:2", "VI vi i:2"],
                },
                "rich": {
                    "intro":  ["i imaj7 i6 imaj7", "imaj9 VImaj7 imaj9 bII"],
                    "verse":  ["i imaj7 VImaj7 iv6", "imaj7 III+ vi iiø7", "i9 vi iv6 V7", "i bII imaj7 #vii°7"],
                    "chorus": ["VImaj7 vi imaj7 V7", "iv6 vi bII V7", "iiø7 III+ imaj7 #vii°7"],
                    "ending": ["vi bII i:2", "iiø7 V7 imaj7:2", "iv6 #vii°7 i:2"],
                },
            },
        },
        "substitutions": {
            "major": {"bVI": ["bIII", "bII"], "iv": ["bVI", "bII"], "I+": ["bIII"], "vi": ["iv"], "bIII": ["bVI"],
                      "bII": ["bIII"],
                      "bVImaj7": ["bIIImaj7", "bII"], "iv6": ["bVImaj7"], "vi7": ["bIIImaj7"],
                      "bIIImaj7": ["bVImaj7"], "#iv°7": ["bII"]},
            "minor": {"III+": ["vi"], "VI": ["vi"], "vi": ["VI", "bII"], "iv": ["vi"], "bII": ["vi"],
                      "i": ["vi"],
                      "imaj7": ["i6"], "VImaj7": ["vi"], "iv6": ["bII"],
                      "iiø7": ["iv6"], "#vii°7": ["V7"]},
        },
        "melody": MelodyStyle(
            density={"A": "sparse", "B": ("sparse",), "H": "medium", "C": "sparse"},
            shapes={"A": "fall", "B": "fall", "H": "arch", "C": "fall"},
            step_weights=(0.20, 0.60, 0.12, 0.06, 0.02),
            register_shift=5, velocity_shift=-16, gate=0.99, hook_repeat=0.8,
        ),
        "chord_velocity": -14,
        "bass": "pedal",
        "riff_program": 29,  # GM 30: Overdriven Guitar
        "drums": "ritual",
    },
}

# Fleeting: life's impermanence. Every chord hovers (sus, add9, maj7), phrases reach for home and
# slip sideways first (deceptive moves: V -> vi, V -> VI, and in Dorian IV -> III), and while
# each answer still comes home, the song's last chord doesn't: it ends on a chord that
# contains the home note but isn't home (vi, IV, Vsus4), with the melody on another note.
# Dorian by default: in it the ending stops on IV, the chord that always led home.
MOODS["fleeting"] = {
    "label": "Fleeting",
    "hint": "Life's impermanence: hovering sus and add9 chords, phrases that reach for home and slip "
            "sideways, a climbing then falling chorus, and an ending that never quite settles. "
            "Dorian, unhurried, in 6/8. Try the Arpeggio chord style.",
    "scale": "dorian", "tempo": 72, "time": "6/8",
    # Suspensions throughout: most resolve inside the bar ("IVsus4:0.5 IV:0.5", one beat each in
    # 6/8; in Dorian the F# arrives as the resolution), some hang (Esus4, Csus2), and the last
    # chord of the song may stay suspended.
    "progressions": {
        "major": {
            "basic": {
                "intro":  ["Isus2 IV vi IVsus2", "Isus4:0.5 I:0.5 Vsus4 vi IVsus2", "vi IV I Vsus4:0.5 V:0.5"],
                "verse":  ["I Vsus4:0.5 V:0.5 vi IV", "Isus2 iii IV Vsus4", "I IV Vsus4:0.5 V:0.5 vi",
                           "I Vsus4 vi V"],
                "chorus": ["IVsus2 V vi IV", "ii IV Vsus4:0.5 V:0.5 vi", "IV V iii vi"],
                "ending": ["IV Vsus4:0.5 V:0.5 vi:2", "vi V IVsus2:2", "IV I Vsus4:2"],
            },
            "rich": {
                "intro":  ["Imaj7 Vsus4 vi7 IVadd9", "IVmaj7 Iadd9 vi7 V7sus4", "Isus2 IVmaj7 Isus2 IVsus2"],
                "verse":  ["Iadd9 V7sus4:0.5 V7:0.5 vi7 IVmaj7", "Imaj7 IVsus2 V7 vi7", "Imaj7 iii7 IVsus2 V7sus4",
                           "Iadd9 IVmaj7 V7sus4:0.5 V7:0.5 vi7"],
                "chorus": ["IVmaj7 V7sus4:0.5 V7:0.5 vi7 IVadd9", "ii7 V7sus4 iii7 vi7", "IVadd9 V7 iii7 vi7"],
                "ending": ["IVmaj7 V7sus4 vi7:2", "vi7 IVmaj7 V7sus4:2", "ii7 Iadd9 IVsus2:2"],
            },
        },
        "minor": {
            "basic": {
                "intro":  ["isus2 VI III VII", "i ivsus4:0.5 iv:0.5 VI Vsus4:0.5 V:0.5", "VI III iv Vsus4"],
                "verse":  ["i iv Vsus4:0.5 V:0.5 VI", "isus2 VII VI V", "i III VIIsus4:0.5 VII:0.5 iv",
                           "i v VIsus2 iv"],
                "chorus": ["VI III VIIsus4:0.5 VII:0.5 V", "iv Vsus4:0.5 V:0.5 VI VII", "III VII ivsus2 V"],
                "ending": ["iv Vsus4:0.5 V:0.5 VI:2", "VI VII ivsus4:2", "i VI iv:2"],
            },
            "rich": {
                "intro":  ["i9 VImaj7 IIImaj7 VIIsus4", "i7 iv7 VImaj7 V7sus4",
                           "VImaj7 IIIadd9 VIIsus4:0.5 VII:0.5 iv7"],
                "verse":  ["i7 iv7 V7sus4:0.5 V7:0.5 VImaj7", "i9 VIIadd9 VImaj7 V7sus4",
                           "i7 IIImaj7 VIIsus4:0.5 VIIadd9:0.5 iv7", "i7 v7 VIsus2 iv7"],
                "chorus": ["VImaj7 IIImaj7 VIIadd9 V7sus4", "iv7 V7sus4:0.5 V7:0.5 VImaj7 VIIadd9",
                           "IIImaj7 VIIsus4 iv7 V7"],
                "ending": ["iv7 V7sus4:0.5 V7:0.5 VImaj7:2", "VImaj7 VIIsus4 iv7:2", "i9 VImaj7 ivsus2:2"],
            },
        },
        "dorian": {  # every chord in the mode (A B C D E F# G in A); answers come home from IV
            "basic": {
                "intro":  ["isus2 IV isus2 IVsus2", "isus4:0.5 i:0.5 VII IIIsus2 IVsus4:0.5 IV:0.5",
                           "i vsus4:0.5 v:0.5 IVsus2 VII"],
                "verse":  ["i IVsus4:0.5 IV:0.5 III IV", "isus2 v IV III", "i VIIsus4:0.5 VII:0.5 ii IV",
                           "isus4:0.5 i:0.5 III VII IVsus4:0.5 IV:0.5"],
                "chorus": ["III VIIsus4:0.5 VII:0.5 ii IV", "IVsus2 III VII IVsus4:0.5 IV:0.5",
                           "v IV III VIIsus4:0.5 VII:0.5"],
                "ending": ["v VII IVsus4:2", "III VII IVsus2:2", "ii III IV:2"],
            },
            "rich": {
                "intro":  ["i9 IVadd9 i9 IVsus2", "i7 VIIadd9 IIImaj7 IV7sus4:0.5 IV7:0.5", "isus2 IV9 IIImaj7 IVsus2"],
                "verse":  ["i7 IV7sus4:0.5 IV7:0.5 IIImaj7 IVadd9", "i9 v7 IVsus2 IIImaj7",
                           "i7 VIIsus4:0.5 VIIadd9:0.5 ii7 IV7", "i9 IIImaj7 VIImaj7 IV7sus4:0.5 IV7:0.5"],
                "chorus": ["IIImaj7 VIIsus4:0.5 VIIadd9:0.5 ii7 IV9", "IVadd9 IIImaj7 VIImaj7 IV7sus4:0.5 IV7:0.5",
                           "v7 IVsus2 IIImaj7 VIIadd9"],
                "ending": ["v7 VIIadd9 IV7sus4:2", "IIImaj7 VIImaj7 IVsus2:2", "ii7 IIImaj7 IV9:2"],
            },
        },
    },
    # Verse 2 never replaces the chord that leads home (any V, or IV in Dorian): the deceptive
    # moves depend on it, and so does the answer's bar 3.
    "substitutions": {
        "major": {"vi": ["ii", "IV"], "IV": ["ii"], "iii": ["vi"], "IVsus2": ["ii7"],
                  "vi7": ["iii7", "ii7"], "IVmaj7": ["ii7", "IVadd9"], "IVadd9": ["ii7"], "iii7": ["vi7"]},
        "minor": {"iv": ["VI"], "VII": ["v", "III"], "VI": ["iv"], "III": ["VI"], "v": ["VII"],
                  "iv7": ["iiø7", "VImaj7"], "VIIadd9": ["v7"], "VImaj7": ["iv7"], "IIImaj7": ["VImaj7"],
                  "v7": ["VIIadd9"]},
        "dorian": {"III": ["v"], "VII": ["v", "III"], "v": ["VII"], "ii": ["IV"], "IIImaj7": ["v7"],
                   "v7": ["VIImaj7"], "VIIadd9": ["v7"], "VIImaj7": ["v7"], "ii7": ["IV7"]},
    },
    "melody": MelodyStyle(
        density={"A": "medium", "B": ("sparse",), "H": "medium", "C": "sparse"},
        shapes={"A": "arch", "B": "fall", "H": "rise", "C": "fall"},  # the chorus climbs, then falls away
        step_weights=(0.08, 0.52, 0.24, 0.12, 0.04),
        register_shift=2, velocity_shift=-6, gate=0.97, hook_repeat=0.5, open_end=True,
    ),
    "chord_velocity": -6,
    "bass": "float",
    "riff_program": 24,  # GM 25: Acoustic Guitar (nylon)
    "drums": "brush",
}

# Mystery: awe at a vast open question (life trying every possibility, each one weighed in its own
# reality). Lydian's raised 4th floats; the Lydian II (C -> D) lifts off over a tonic pedal; major
# chromatic mediants (C -> E -> Ab, a major third apart) step into other worlds that share a note
# with this one. Its signature is the reharmonized Chorus 2 ("reharmonize"): the chorus melody comes
# back note for note over different chords, the same moment in another reality (arranger.py).
MOODS["mystery"] = {
    "label": "Mystery",
    "hint": "Awe at a vast question: Lydian's floating raised 4th, the bright II chord over a held "
            "tonic, and major chords a third apart (C, E, A♭) like other worlds. Chorus 2 brings back "
            "the chorus melody note for note over new chords: the same moment in another reality.",
    "scale": "lydian", "tempo": 80, "time": "4/4",
    "form": ("intro", "verse", "chorus", "verse2", "chorus2", "ending"),  # Chorus 2 is the point
    "reharmonize": True,
    "progressions": {
        "lydian": {  # numerals count against major: in C, II = D (the F#), III = E, bVI = Ab, bVII = Bb
            "basic": {
                "intro":  ["I II I II", "I III I II", "I bVI I II"],
                "verse":  ["I II iii II", "I vii II vi", "I III vi II", "I II V vi"],
                "chorus": ["I III bVI bVII", "vi III bVI II", "bVI bVII I III", "vi II bVI bVII"],
                "ending": ["bVI bVII I:2", "II bVI I:2", "III bVI I:2"],
            },
            "rich": {
                "intro":  ["Imaj7#11 IIadd9 Imaj7#11 IIadd9", "Imaj9 bVImaj7 Imaj9 IIadd9",
                           "Isus2 II7 iii7 IIadd9"],
                "verse":  ["Imaj7 IIadd9 iii7 II7", "Imaj7#11 vii7 IIadd9 vi7", "Imaj9 III7 vi7 II7",
                           "Imaj7 IIadd9 Vmaj7 iii7"],
                "chorus": ["Imaj7 III7sus4:0.5 III7:0.5 bVImaj7 bVIIadd9", "vi7 III7 bVImaj7 IIadd9",
                           "bVImaj7 bVIIadd9 Imaj7 III7sus4", "iii7 bVImaj7 bIIImaj7 IIsus2"],
                "ending": ["bVImaj7 bVIIadd9 Imaj7#11:2", "IIadd9 bVImaj7 Imaj9:2", "III7sus4 bVImaj7 Imaj7#11:2"],
            },
        },
        "major": {  # the same worlds, with the Lydian II borrowed into major
            "basic": {
                "intro":  ["I II IV I", "I bVI I II", "I III IV II"],
                "verse":  ["I II IV II", "I III vi IV", "I vi II IV", "I iii II V"],
                "chorus": ["IV III bVI bVII", "vi III bVI II", "bVI bVII I III", "vi IV bVI bVII"],
                "ending": ["bVI bVII I:2", "IV bVI I:2", "III bVI I:2"],
            },
            "rich": {
                "intro":  ["Imaj7#11 IIadd9 Imaj7#11 IIadd9", "Imaj9 bVImaj7 Imaj9 IVmaj7"],
                "verse":  ["Imaj7 IIadd9 IVmaj7 II7", "Imaj7#11 III7 vi7 IVmaj7", "Imaj9 vi7 IIadd9 IVmaj7#11",
                           "Imaj7 iii7 IIadd9 V7sus4"],
                "chorus": ["IVmaj7#11 III7sus4 bVImaj7 IIsus2", "vi7 III7 bVImaj7 bVIIadd9",
                           "bVImaj7 bVIIadd9 Imaj7 III7sus4"],
                "ending": ["bVImaj7 bVIIadd9 Imaj7#11:2", "IVmaj7#11 bVImaj7 Imaj9:2", "III7sus4 bVImaj7 Imaj7#11:2"],
            },
        },
        "minor": {  # wonder rather than sorrow: the Dorian IV, major VI and III, and a major home at the end
            "basic": {
                "intro":  ["i IV i IV", "i VI III IV"],
                "verse":  ["i IV VI IV", "i III VII IV", "i VI III VII", "i IV III VII"],
                "chorus": ["VI III VII IV", "III VII VI IV", "VI IV III VII"],
                "ending": ["VI VII I:2", "IV VII i:2", "VI III I:2"],
            },
            "rich": {
                "intro":  ["i9 IVadd9 i9 IVadd9", "i7 VImaj7 IIImaj7 IV7"],
                "verse":  ["i9 IV7 VImaj7 IVadd9", "i7 IIImaj7 VIIadd9 IV7", "i9 VImaj7 IIImaj7 VIIadd9",
                           "i7 IVadd9 IIImaj7 VII7sus4"],
                "chorus": ["VImaj7 IIImaj7 VIIadd9 IV7", "IIImaj7 VIIadd9 VImaj7 IV9", "VImaj7 IVadd9 IIImaj7 VII7sus4"],
                "ending": ["VImaj7 VIIadd9 Iadd9:2", "IV9 VImaj7 Iadd9:2", "IIImaj7 VII7sus4 Imaj7:2"],
            },
        },
    },
    # Verse 2 never swaps in or out the chord an answer comes home from (II in Lydian, V in major
    # and minor), so the answer keeps its shape.
    "substitutions": {
        "lydian": {"iii": ["vi"], "vi": ["iii"], "vii": ["iii"], "III": ["bVI"], "V": ["iii"],
                   "iii7": ["vi7"], "vi7": ["iii7"], "vii7": ["iii7"], "III7": ["bVImaj7"], "Vmaj7": ["iii7"],
                   "IIadd9": ["vii7"]},
        "major": {"II": ["vi"], "IV": ["vi"], "iii": ["vi"], "vi": ["iii"], "III": ["bVI"],
                  "IIadd9": ["vi7"], "IVmaj7": ["vi7"], "iii7": ["vi7"], "vi7": ["iii7"], "III7": ["bVImaj7"],
                  "IVmaj7#11": ["vi7"]},
        "minor": {"IV": ["VI"], "VI": ["III", "IV"], "III": ["VI"], "IV7": ["VImaj7"], "VImaj7": ["IIImaj7", "IV7"],
                  "IIImaj7": ["VImaj7"], "VIIadd9": ["v7"], "IVadd9": ["VImaj7"]},
    },
    # Chorus 2's other worlds: chords it may put under the chorus melody (by key family; see arranger.py).
    "reharm_pool": {
        "major": {"basic": ["bVI", "bIII", "III", "VI", "bVII", "bII", "II", "iii", "vi", "vii", "V", "IV", "iv",
                            "ii", "I", "Isus2", "IIsus4", "Vsus4", "bVIIsus2", "bVIsus2", "IVsus2"],
                  "rich": ["bVImaj7", "bIIImaj7", "bVIIadd9", "III7", "III7sus4", "VI7", "IIadd9", "II7", "IIsus4",
                           "iii7", "vi7", "vii7", "Vmaj7", "Vsus4", "bIImaj7", "IVmaj7#11", "IVmaj7", "IVadd9",
                           "iv7", "ii7", "Imaj7", "Iadd9", "bVIIsus2", "bVIsus2"]},
        "minor": {"basic": ["VI", "III", "VII", "IV", "I", "bII", "v", "iv", "ii", "isus2", "VIsus2", "IVsus2",
                            "VIIsus4", "vsus4"],
                  "rich": ["VImaj7", "IIImaj7", "VIIadd9", "IV7", "IVadd9", "Iadd9", "bIImaj7", "v7", "iv7",
                           "VII7sus4", "ii7", "i9", "VIsus2", "IVsus2", "IIIadd9"]},
    },
    "melody": MelodyStyle(
        density={"A": "sparse", "B": ("medium",), "H": "medium", "C": "sparse"},
        shapes={"A": "rise", "B": "arch", "H": "rise", "C": "arch"},  # looking up
        step_weights=(0.06, 0.34, 0.26, 0.22, 0.12),  # more 4ths and 5ths: wide, open leaps
        register_shift=3, velocity_shift=-8, gate=0.98, hook_repeat=0.4,
    ),
    "chord_velocity": -8,
    "bass": "pedal",     # the tonic held under the intro and verses: the one constant
    "riff_program": 27,  # GM 28: Electric Guitar (clean)
    "drums": "orbit",
}

MOOD_IDS = tuple(MOODS)


def check_mood(mood) -> str:
    mood = NONE if mood in (None, "") else str(mood)
    if mood not in MOODS:
        raise ValueError(f"Unknown mood {mood!r}; use one of {', '.join(MOOD_IDS)}")
    return mood


def mood_progressions(mood: str, level: str, mode: str):
    """The mood's section -> progressions table, or None to use the level's own."""
    m = MOODS[mood]
    return m["progressions"][mode][_tier(level)] if "progressions" in m else None


def mood_substitutions(mood: str, mode: str) -> dict:
    return MOODS[mood]["substitutions"][mode]
