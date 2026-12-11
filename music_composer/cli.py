"""Command-line entry point.

    python3 -m music_composer --key D --scale minor --tempo 92 --time 6/8 --level basic
    python3 -m music_composer --key A --scale dorian --tempo 72 --time 6/8 --level intermediate
    python3 -m music_composer --key A --mood eerie --bass --drums
    python3 -m music_composer --key E --mood angry --chord-style power --riff --bass --drums
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .arranger import (CHORD_STYLES, DEFAULT_CHORD_STYLE, DEFAULT_FORM, DEFAULT_PHRASING, PHRASINGS, SECTION_KINDS,
                       SECTION_LENGTHS, STYLE_ALIASES, compose)
from .midi_export import write_midi
from .moods import MOOD_IDS, MOODS, NONE
from .progressions import LEVELS
from .rhythm import TimeSig
from .sheet import chord_sheet, file_stem, song_json, song_title
from .theory import MODE_ALIASES, SCALES, Key


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python3 -m music_composer",
        description="Generate a song (chord sequence + melody, optionally bass, drums and a riff) as a MIDI file "
                    "for Logic Pro.",
    )
    p.add_argument("--key", default="C", help="tonic note, e.g. C, F#, Bb (default C)")
    p.add_argument("--scale", choices=list(SCALES) + list(MODE_ALIASES),
                   help="major, minor or a mode: dorian, phrygian, lydian, mixolydian (ionian and aeolian "
                        "mean major and minor). Default: the mood's suggested scale, otherwise major")
    p.add_argument("--tempo", type=int, help="BPM (default: the mood's suggested tempo, otherwise 100)")
    p.add_argument("--time", help="time signature: 4/4, 3/4, 6/8 (others use a generic feel). "
                                  "Default: the mood's suggested one, otherwise 4/4")
    p.add_argument("--level", choices=["basic", "intermediate", "advanced"], default="basic",
                   help="basic: triads; intermediate: sevenths, ii-V-I, sus, borrowed iv/bVII; "
                        "advanced: modal interchange, secondary dominants, diminished, Neapolitan, Picardy")
    p.add_argument("--seed", type=int, help="repeatable result; omit for a random song")
    p.add_argument("--form",
                   help=f"comma-separated sections from: {', '.join(SECTION_KINDS)} "
                        f"(default: the mood's suggested form, otherwise {','.join(DEFAULT_FORM)})")
    p.add_argument("--chord-style", choices=CHORD_STYLES + tuple(STYLE_ALIASES), default=DEFAULT_CHORD_STYLE,
                   help="chords: held root-position chords only, best for Logic's Arpeggiator (default); "
                        "block: held chords with a low root in the left hand; "
                        "arpeggio: broken chords written into the MIDI; "
                        "power: root, fifth and octave in eighth-note rock rhythm, for a distorted guitar")
    p.add_argument("--mood", choices=MOOD_IDS, default=NONE,
                   help="shapes chords, melody and groove: " + "; ".join(
                       f"{k}: {MOODS[k]['scale'] or 'any'} scale, {MOODS[k]['tempo'] or 100} BPM"
                       + (f", {MOODS[k]['time']}" if MOODS[k].get("time") else "")
                       for k in MOOD_IDS if k != NONE) + " (default none)")
    p.add_argument("--phrasing", choices=PHRASINGS, default=DEFAULT_PHRASING,
                   help="answer: verses and choruses as 4-bar questions and answers that land on the home "
                        "chord (default); loop: repeat each 4-bar progression, as songs were made before "
                        "(use it to reproduce an older song from its seed)")
    p.add_argument("--section-bars", type=int, choices=SECTION_LENGTHS, default=8,
                   help="bars in each verse and chorus (default 8; 16 suits faster tempos)")
    p.add_argument("--bass", action="store_true", help="add a Bass guide track")
    p.add_argument("--drums", action="store_true", help="add a Drums guide track (GM drum map, channel 10)")
    p.add_argument("--riff", action="store_true",
                   help="add a Riff track: a 2-bar guitar riff in the intro, verses and ending")
    p.add_argument("--out", default="output", help="output folder (default ./output)")
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    mood = MOODS[args.mood]
    if args.scale is None:
        args.scale = mood["scale"] or "major"
    if args.tempo is None:
        args.tempo = mood["tempo"] or 100
    if args.time is None:
        args.time = mood.get("time") or "4/4"
    if args.form is None:
        args.form = ",".join(mood.get("form") or DEFAULT_FORM)
    if args.level not in LEVELS:
        parser.error(f"level '{args.level}' isn't built yet; available now: {', '.join(LEVELS)}")
    if not 30 <= args.tempo <= 300:
        parser.error("tempo must be between 30 and 300 BPM")
    try:
        key = Key(args.key, args.scale)
        ts = TimeSig.parse(args.time)
        form = tuple(s.strip().lower() for s in args.form.split(",") if s.strip())
        song = compose(key, args.tempo, ts, args.level, args.seed, form, args.chord_style, args.mood,
                       args.bass, args.drums, args.phrasing, args.section_bars, args.riff)
    except ValueError as e:
        parser.error(str(e))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = file_stem(song)
    sheet = chord_sheet(song)
    mid = write_midi(song, out / f"{stem}.mid", song_title(song))
    (out / f"{stem}.txt").write_text(sheet + "\n", encoding="utf-8")
    (out / f"{stem}.json").write_text(song_json(song) + "\n", encoding="utf-8")

    print(sheet)
    print(f"MIDI:        {mid}")
    print(f"Chord sheet: {out / (stem + '.txt')}")
    print(f"JSON:        {out / (stem + '.json')}")
    return 0
