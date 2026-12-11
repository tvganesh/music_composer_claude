"""Song form: picks progressions for each section, lays them out in time and
renders the parts:

  Melody  motif-based phrases for every section (see melody.py)
  Chords  one voiced chord per change (held chords, with bass, or arpeggio;
          see _chords_part)
  Bass    optional guide track (see groove.py)
  Drums   optional guide track, General MIDI drum map on channel 10
  Riff    optional 2-bar guitar riff in the intro, verses and ending (see groove.py)

A mood (moods.py) swaps in its own progressions, melody style and groove;
mood "none" is the original behaviour. In a mode (Dorian, Phrygian, Lydian,
Mixolydian) the chords come from the mode's library (progressions.py), and a mood
shapes only the melody, groove and loudness, unless the mood has its own chords
for that mode (Fleeting in Dorian, Mystery in Lydian).

Reharmonization (the Mystery mood): Chorus 2 repeats the chorus melody note for
note, and new chords are found that fit it (see reharmonize).

Phrasing: "answer" (default) builds verses and choruses from 4-bar question and
answer phrases: the question keeps its progression and ends open, the answer
starts the same way and lands on the home chord. "loop" repeats each 4-bar
progression, as songs did before (same seed, same song).

Times are in quarter notes from the start of the song.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from .groove import bass_part, drum_part, riff_part
from .melody import chord_scale, generate_melody
from .moods import MOODS, NONE, check_mood, mood_progressions, mood_substitutions
from .progressions import (MODAL_LEVELS, MODAL_SUBSTITUTIONS, MODE_PROGRESSIONS, MODE_SUBSTITUTIONS, PROGRESSIONS,
                           SUBSTITUTIONS, _degree, answer_phrase, fill_bars, home_chords, is_tonic,
                           parse_progression, substitute)
from .rhythm import TimeSig, arpeggio_pattern
from .theory import Chord, Key, parse_roman
from .voicing import left_hand_root, voice_chord, voice_root_position

SECTION_KINDS = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
SECTION_BARS = {"intro": 4, "verse": 8, "chorus": 8, "verse2": 8, "chorus2": 8}  # ending: its progression
SECTION_LENGTHS = (8, 16)  # bars in each verse and chorus
PHRASINGS = ("answer", "loop")
DEFAULT_PHRASING = "answer"
LABELS = {"intro": "Intro", "verse": "Verse 1", "chorus": "Chorus", "verse2": "Verse 2",
          "chorus2": "Chorus 2", "ending": "Ending"}
DEFAULT_FORM = ("intro", "verse", "chorus", "verse2", "ending")
CHORD_VELOCITY = {"intro": 60, "verse": 66, "verse2": 68, "chorus": 78, "chorus2": 80, "ending": 70}
CHORD_STYLES = ("chords", "block", "arpeggio", "power")
POWER_LOW = 40  # power chord roots sit in E2..D#3, where a guitar plays them
DEFAULT_CHORD_STYLE = "chords"
STYLE_ALIASES = {"block-no-root": "chords"}  # older name for "chords"
EPS = 1e-6


@dataclass
class ChordSlot:
    chord: Chord
    start: float
    length: float


@dataclass
class Section:
    kind: str
    label: str
    start: float
    bars: float
    slots: list = field(default_factory=list)


@dataclass
class Note:
    start: float
    dur: float
    pitch: int
    velocity: int


@dataclass
class Track:
    name: str
    channel: int
    program: int
    notes: list


@dataclass
class Song:
    key: Key
    tempo: int
    timesig: TimeSig
    level: str
    seed: int
    sections: list
    tracks: list
    chord_style: str = DEFAULT_CHORD_STYLE
    mood: str = NONE
    phrasing: str = DEFAULT_PHRASING
    section_bars: int = 8

    @property
    def total_quarters(self) -> float:
        last = self.sections[-1]
        return last.start + last.bars * self.timesig.bar_quarters

    def track(self, name: str) -> Track:
        return next(t for t in self.tracks if t.name == name)

    def has_track(self, name: str) -> bool:
        return any(t.name == name for t in self.tracks)


def _plain(token: str) -> str:
    """Drop a major seventh for moods that want plain chords ('VImaj7' -> 'VI',
    'Imaj9' -> 'Iadd9'); minor-major chords ('imaj7') keep their colour."""
    if re.match(r"[b#]?[iv]", token):
        return token
    return token.replace("maj9", "add9").replace("maj7", "")


def _section_plan(kind: str, progs: dict, subs: dict, rng: random.Random, modal: dict = None,
                  modal_rng: random.Random = None, phrasing: str = "loop", bars: int = 8,
                  home: tuple = ("I", "V")) -> list:
    if kind == "intro":
        return fill_bars(progs["intro"], SECTION_BARS["intro"])
    if kind == "ending":
        return list(progs["ending"])
    if kind == "verse2":
        # The second half changes one chord, so it sounds familiar but not identical.
        varied = substitute(progs["verse"], subs, rng)  # always drawn, so the song's random stream stays put
        if modal:
            borrowed = substitute(progs["verse"], modal, modal_rng, keep_resolutions=True)
            if borrowed != progs["verse"]:
                varied = borrowed
        base, alt = progs["verse"], varied
    else:
        base = alt = progs["verse" if kind == "verse" else "chorus"]
    if phrasing == "loop":
        if kind == "verse2":
            return fill_bars(base, bars / 2) + fill_bars(alt, bars / 2)
        return fill_bars(base, bars)
    # Question and answer: 4-bar phrases, alternately open and closed.
    phrases = bars // 4
    if phrases == 2 and alt != base and answer_phrase(alt, *home) == answer_phrase(base, *home):
        return list(alt) + answer_phrase(base, *home)  # the changed chord isn't in the answer: vary the question
    out = []
    for i in range(phrases):
        prog = alt if i >= phrases // 2 else base
        out += list(prog) if i % 2 == 0 else answer_phrase(prog, *home)
    return out


def compose(key: Key, tempo: int, timesig: TimeSig, level: str = "basic", seed: int = None,
            form=DEFAULT_FORM, chord_style: str = DEFAULT_CHORD_STYLE, mood: str = NONE,
            bass: bool = False, drums: bool = False, phrasing: str = DEFAULT_PHRASING,
            section_bars: int = 8, riff: bool = False) -> Song:
    chord_style = STYLE_ALIASES.get(chord_style, chord_style)
    mood = check_mood(mood)
    if phrasing not in PHRASINGS:
        raise ValueError(f"Unknown phrasing {phrasing!r}; use one of {', '.join(PHRASINGS)}")
    if section_bars not in SECTION_LENGTHS:
        raise ValueError(f"Verses and choruses can be {' or '.join(map(str, SECTION_LENGTHS))} bars long")
    if level not in PROGRESSIONS:
        raise ValueError(f"Level {level!r} is not available yet; choose from {', '.join(PROGRESSIONS)}")
    if chord_style not in CHORD_STYLES:
        raise ValueError(f"Unknown chord style {chord_style!r}; use one of {', '.join(CHORD_STYLES)}")
    if not form:
        raise ValueError("The song form is empty")
    for kind in form:
        if kind not in SECTION_KINDS:
            raise ValueError(f"Unknown section {kind!r}; use any of {', '.join(SECTION_KINDS)}")
    if seed is None:
        seed = random.randrange(1_000_000)
    rng = random.Random(seed)

    plain = _plain if MOODS[mood].get("plain_chords") else (lambda token: token)
    # A mode uses its own library, unless the mood has chords for that mode (Fleeting in Dorian).
    mode_lib = key.mode in MODE_PROGRESSIONS and key.mode not in MOODS[mood].get("progressions", {})
    if mode_lib:
        mood_lib = None
        lib = {sec: [" ".join(plain(t) for t in spec.split()) for spec in specs]
               for sec, specs in MODE_PROGRESSIONS[key.mode]["basic" if level == "basic" else "rich"].items()}
    else:
        mood_lib = mood_progressions(mood, level, key.mode)
        lib = mood_lib or PROGRESSIONS[level][key.mode]
    progs = {k: parse_progression(rng.choice(lib[k])) for k in ("intro", "verse", "chorus", "ending")}
    if mode_lib:
        subs, modal = {plain(k): [plain(a) for a in alts]  # changes within the mode
                       for k, alts in MODE_SUBSTITUTIONS[key.mode].items()}, None
    elif mood_lib:
        subs, modal = mood_substitutions(mood, key.mode), None  # the mood's own Verse 2 changes
    else:
        subs = SUBSTITUTIONS[level][key.mode]
        # Modal interchange uses its own random stream, so adding it didn't change any song's melody.
        modal = MODAL_SUBSTITUTIONS[key.mode] if level in MODAL_LEVELS else None
    modal_rng = random.Random(f"modal-{seed}")
    home = tuple(plain(t) for t in home_chords(progs["verse"], key.mode, level != "basic"))

    bar_q = timesig.bar_quarters
    sections, t = [], 0.0
    for kind in form:
        plan = _section_plan(kind, progs, subs, rng, modal, modal_rng, phrasing, section_bars, home)
        section = Section(kind, LABELS[kind], t, sum(b for _, b in plan))
        for roman, bars in plan:
            section.slots.append(ChordSlot(parse_roman(roman, key), t, bars * bar_q))
            t += bars * bar_q
        sections.append(section)

    # Separate random streams, so changing the chord style never changes the melody, and
    # adding the guide tracks or the riff never changes the melody or the chords.
    melody_rng, chords_rng = random.Random(rng.randrange(2**32)), random.Random(rng.randrange(2**32))
    m = MOODS[mood]
    melody = [Note(*n) for n in generate_melody(sections, key, timesig, melody_rng, m["melody"], phrasing)]
    if m.get("reharmonize"):  # its own random stream, drawn after everything else
        pool = m["reharm_pool"][key.family]["basic" if level == "basic" else "rich"]
        melody = reharmonize(sections, melody, key, timesig, pool, random.Random(f"reharm-{seed}"))
    chords = _chords_part(sections, timesig, chord_style, chords_rng, m["chord_velocity"])
    tracks = [Track("Melody", 0, 0, melody), Track("Chords", 1, 0, chords)]
    if bass:
        notes = bass_part(sections, key, timesig, m["bass"], random.Random(f"bass-{seed}"), m["chord_velocity"])
        tracks.append(Track("Bass", 2, 33, [Note(*n) for n in notes]))  # GM 34: Electric Bass (finger)
    if drums:
        notes = drum_part(sections, timesig, m["drums"], random.Random(f"drums-{seed}"))
        tracks.append(Track("Drums", 9, 0, [Note(*n) for n in notes]))  # channel 10: GM drums
    if riff:
        notes = riff_part(sections, key, timesig, random.Random(f"riff-{seed}"), m["chord_velocity"])
        tracks.append(Track("Riff", 3, m["riff_program"], [Note(*n) for n in notes]))
    return Song(key, tempo, timesig, level, seed, sections, tracks, chord_style, mood, phrasing, section_bars)


def _is_strong(note: Note, ts: TimeSig) -> bool:
    """A note the harmony must contain: on a strong beat, or long."""
    pos = note.start % ts.bar_quarters
    return any(abs(pos - sp) < EPS for sp in ts.strong_positions) or note.dur >= 0.9 * ts.group_quarters


def fits(chord: Chord, notes: list, held: list, key: Key, ts: TimeSig) -> bool:
    """Whether a chord can sit under these melody notes: every strong or long note is a
    chord tone, and every note (including one held over from before) is in the scale
    that goes with the chord, so nothing clashes."""
    tones, scale = set(chord.pitch_classes), chord_scale(key, chord)
    return (all(n.pitch % 12 in tones for n in notes if _is_strong(n, ts))
            and all(n.pitch % 12 in scale for n in notes + held))


def reharmonize(sections: list, melody: list, key: Key, ts: TimeSig, pool: list, rng: random.Random) -> list:
    """Chorus 2 as the same moment in another world: it repeats the chorus melody note for
    note (a little louder), and each of its chords is replaced by one from the pool that
    fits those notes (see fits), with a different root from the chord it replaces and
    the chord before it, preferring chords from outside
    the key. The tonic that ends each 4-bar phrase stays, so every answer still comes
    home. A chord with no fitting replacement keeps its own. Returns the new melody."""
    chorus = next((sec for sec in sections if sec.kind == "chorus"), None)
    if chorus is None:
        return melody
    bar = ts.bar_quarters
    pcs_in_key = {(key.tonic_pc + i) % 12 for i in key.scale}
    candidates = [parse_roman(t, key) for t in pool]

    def within(sec, n):
        return sec.start - EPS <= n.start < sec.start + sec.bars * bar - EPS

    source = [n for n in melody if within(chorus, n)]
    phrase = 4 * bar
    for sec in sections:
        if sec.kind != "chorus2" or abs(sec.bars - chorus.bars) > EPS:
            continue
        shift = sec.start - chorus.start
        copied = [Note(n.start + shift, n.dur, n.pitch, min(127, n.velocity + 3)) for n in source]
        melody = sorted([n for n in melody if not within(sec, n)] + copied, key=lambda n: n.start)

        def group(i, sl):
            # Each answer starts like its question, so a chord in a phrase's first two bars is
            # chosen once for every phrase that has it there; any other chord on its own.
            at = round((sl.start - sec.start) % phrase, 6)
            return (at, sl.chord.roman, round(sl.length, 6)) if at < 2 * bar - EPS else i

        groups = {}
        for i, sl in enumerate(sec.slots):
            groups.setdefault(group(i, sl), []).append(sl)
        decided, previous = {}, None
        for i, sl in enumerate(sec.slots):
            end = sl.start + sl.length - sec.start
            if is_tonic(sl.chord.roman) and abs(end / phrase - round(end / phrase)) < EPS:
                previous = sl.chord
                continue  # the phrase comes home as before
            g = group(i, sl)
            if g not in decided:
                members = groups[g]
                notes = [n for m in members for n in copied if m.start - EPS <= n.start < m.start + m.length - EPS]
                held = [n for m in members for n in copied
                        if n.start < m.start - EPS and n.start + n.dur > m.start + EPS]
                options = [c for c in candidates
                           if _degree(c.roman) != _degree(sl.chord.roman)
                           and (previous is None or _degree(c.roman) != _degree(previous.roman))
                           and fits(c, notes, held, key, ts)]
                weights = [3 if set(c.pitch_classes) - pcs_in_key else 1 for c in options]
                decided[g] = rng.choices(options, weights)[0] if options else sl.chord
            sl.chord = decided[g]
            previous = sl.chord
    last = sections[-1]
    if melody and last.kind == "chorus2":  # the final note rings to the end of the song
        melody[-1].dur = last.start + last.bars * bar - melody[-1].start
    return melody


def _chords_part(sections: list, ts: TimeSig, style: str, rng: random.Random, velocity_shift: int = 0) -> list:
    """chords    held root-position chords only, steady velocity: the layout Logic's
                 Arpeggiator and chord detection handle best (default)
       block     root in the left hand + a voice-led right-hand chord
       arpeggio  root held in the left hand + the right-hand chord broken into eighths
       power     root, fifth and octave (no third) in eighth-note rhythm (see _power_part)
    The final chord is always a held chord so the song ends cleanly."""
    if style == "power":
        return _power_part(sections, ts, rng, velocity_shift)
    notes, previous = [], None
    all_slots = [(sec, slot) for sec in sections for slot in sec.slots]

    def add(start, dur, pitch, vel):
        notes.append(Note(start, dur, pitch, max(1, min(127, vel + rng.randint(-3, 3)))))

    for i, (sec, slot) in enumerate(all_slots):
        last = i == len(all_slots) - 1
        dur = slot.length if last else slot.length * 0.98  # tiny gap so repeated notes re-strike
        base = CHORD_VELOCITY[sec.kind] + velocity_shift
        end = slot.start + slot.length

        if style == "chords":
            for pitch in voice_root_position(slot.chord):
                notes.append(Note(slot.start, dur, pitch, base))
            continue

        voicing = voice_chord(slot.chord, previous, rootless=True)
        previous = voicing
        add(slot.start, dur, left_hand_root(slot.chord), base)
        if style == "arpeggio" and not last:
            tones = voicing + [voicing[0] + 12]
            step, order = arpeggio_pattern(ts, len(tones))
            t, k = slot.start, 0
            while t < end - EPS:
                ring = min(2 * step, end - t)  # each note rings into the next one
                accent = 8 if k == 0 else 0
                add(t, ring * 0.98, tones[order[k % len(order)] % len(tones)], base - 4 + accent)
                t += step
                k += 1
        else:
            for pitch in voicing:
                add(slot.start, dur, pitch, base)
    return notes


def power_chord(chord: Chord) -> list:
    """Root, fifth and octave: the chord a distorted guitar plays. Without the third
    it stays clear under distortion (a diminished chord keeps its flat fifth)."""
    root = POWER_LOW + (chord.root_pc - POWER_LOW) % 12
    return [root, root + chord.fifth_interval, root + 12]


def _power_part(sections: list, ts: TimeSig, rng: random.Random, velocity_shift: int) -> list:
    """Power chords on an eighth-note grid, like a rock rhythm guitar:
       intro    one ringing hit on each beat
       verses   palm-muted chugs: short notes on every beat and most off-beats, in a
                pattern drawn once per song so it repeats like a riff
       choruses and ending  open eighths, accented on the beat
    Every chord change is struck, and the final chord rings."""
    step = ts.group_quarters / (3 if ts.compound else 2)
    per_bar = max(1, int(round(ts.bar_quarters / step)))
    per_group = max(1, int(round(ts.group_quarters / step)))
    chug = [k % per_group == 0 or rng.random() < 0.75 for k in range(per_bar)]
    notes = []
    all_slots = [(sec, slot) for sec in sections for slot in sec.slots]

    def hit(start, dur, chord, vel):
        vel = max(1, min(127, vel + rng.randint(-3, 3)))
        notes.extend(Note(start, dur, p, vel) for p in power_chord(chord))

    for i, (sec, slot) in enumerate(all_slots):
        base = CHORD_VELOCITY[sec.kind] + velocity_shift
        end = slot.start + slot.length
        if i == len(all_slots) - 1:
            hit(slot.start, slot.length, slot.chord, base + 10)
            continue
        t = slot.start
        while t < end - EPS:
            k = int(round(t / step)) % per_bar
            on_beat = k % per_group == 0
            first = t < slot.start + EPS
            if sec.kind == "intro":
                if on_beat or first:
                    ring = min(per_group * step - (k % per_group) * step, end - t)
                    hit(t, ring * 0.96, slot.chord, base + (8 if k == 0 else 0))
            elif sec.kind in ("verse", "verse2"):
                if chug[k] or first:
                    hit(t, min(step, end - t) * 0.45, slot.chord, base - 6 + (14 if on_beat else 0))
            else:
                hit(t, min(step, end - t) * 0.85, slot.chord, base + (10 if on_beat else -2))
            t += step
    return notes
