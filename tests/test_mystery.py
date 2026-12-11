"""The Mystery mood: Lydian lift, chromatic mediants, and Chorus 2 reharmonized under the same melody."""
import contextlib
import io
import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

from music_composer.arranger import compose, fits
from music_composer.cli import main as cli_main
from music_composer.groove import FLOOR_TOM, KICK, LOW_TOM, drum_part
from music_composer.moods import MOODS
from music_composer.progressions import _degree, is_tonic, parse_progression, substitute
from music_composer.rhythm import TimeSig
from music_composer.theory import SCALES, Key, parse_roman
from music_composer.ui import OPTIONS, build_song
from music_composer.voicing import CHORD_HIGH, CHORD_LOW, voice_chord, voice_root_position

FULL = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
BODY = ("verse", "chorus", "verse2", "chorus2")
KEYS = ["C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B"]
MYSTERY = MOODS["mystery"]
EPS = 1e-6


def section(song, kind):
    return next(sec for sec in song.sections if sec.kind == kind)


def melody_in(song, sec):
    bq = song.timesig.bar_quarters
    return [n for n in song.track("Melody").notes if sec.start - EPS <= n.start < sec.start + sec.bars * bq - EPS]


def slot_notes(song, sl):
    mel = song.track("Melody").notes
    notes = [n for n in mel if sl.start - EPS <= n.start < sl.start + sl.length - EPS]
    held = [n for n in mel if n.start < sl.start - EPS and n.start + n.dur > sl.start + EPS]
    return notes, held


class MysteryLibraryTests(unittest.TestCase):
    def test_the_lydian_chord(self):
        chord = parse_roman("Imaj7#11", Key("C", "lydian"))
        self.assertEqual((chord.symbol, chord.pitch_classes), ("Cmaj7#11", (0, 4, 7, 11, 6)))
        self.assertEqual(parse_roman("IVmaj7#11", Key("Eb")).symbol, "Abmaj7#11")
        self.assertEqual(voice_root_position(chord), [48, 52, 59, 66])  # C E B F#: the fifth makes room

    def test_every_chord_chorus_2_may_use_builds_in_every_key(self):
        for (family, tiers), scale in itertools.product(MYSTERY["reharm_pool"].items(), SCALES):
            key0 = Key("C", scale)
            if key0.family != family:
                continue
            for tier, tokens in tiers.items():
                for tonic, token in itertools.product(KEYS, tokens):
                    notes = voice_chord(parse_roman(token, Key(tonic, scale)))
                    self.assertTrue(CHORD_LOW <= min(notes) and max(notes) <= CHORD_HIGH, (scale, token, tonic))

    def test_shapes(self):
        for mode, tiers in MYSTERY["progressions"].items():
            for tier, sections in tiers.items():
                case = (mode, tier)
                for spec in sections["verse"]:
                    prog = parse_progression(spec)
                    self.assertFalse(is_tonic(prog[-1][0]), (case, spec))  # the question ends open
                    self.assertNotEqual(substitute(prog, MYSTERY["substitutions"][mode], random.Random(0)), prog)
                for spec in sections["ending"]:  # unlike Fleeting, the song comes home
                    self.assertTrue(is_tonic(parse_progression(spec)[-1][0]), (case, spec))
                if mode != "minor":  # major chords a major third from home: E and Ab in C
                    chorus = {_degree(t) for spec in sections["chorus"] for t, _ in parse_progression(spec)}
                    self.assertTrue({"III", "bVI"} <= chorus, case)

    def test_verse_2_keeps_the_answer_s_shape(self):
        for mode, level, seed in itertools.product(("lydian", "major", "minor"), ("basic", "advanced"), range(12)):
            song = compose(Key("E", mode), 80, TimeSig.parse("4/4"), level, seed, FULL, mood="mystery")
            verse = [(sl.chord.roman, sl.length) for sl in section(song, "verse").slots]
            verse2 = [(sl.chord.roman, sl.length) for sl in section(song, "verse2").slots]
            self.assertEqual([b for _, b in verse], [b for _, b in verse2], (mode, level, seed))
            self.assertEqual(sum(a != b for a, b in zip(verse, verse2)), 1, (mode, level, seed))

    def test_suggestions(self):
        self.assertEqual((MYSTERY["scale"], MYSTERY["tempo"], MYSTERY["time"]), ("lydian", 80, "4/4"))
        mood = next(m for m in OPTIONS["moods"] if m["id"] == "mystery")
        self.assertEqual((mood["scale"], mood["time"], mood["own_modes"]), ("lydian", "4/4", ["lydian"]))
        self.assertEqual(mood["form"], list(FULL))
        self.assertTrue(all(m["form"] is None for m in OPTIONS["moods"] if m["id"] != "mystery"))


class ReharmonizationTests(unittest.TestCase):
    def test_chorus_2_is_the_chorus_melody_over_new_chords(self):
        changed = total = 0
        for scale, level, sig, bars, phrasing, seed in itertools.product(
                ("lydian", "major", "minor", "dorian"), ("basic", "intermediate", "advanced"),
                ("4/4", "3/4", "6/8"), (8, 16), ("answer", "loop"), range(2)):
            key = Key("F", scale)
            song = compose(key, 80, TimeSig.parse(sig), level, seed, FULL, "arpeggio", "mystery",
                           section_bars=bars, phrasing=phrasing, bass=True)
            case = (scale, level, sig, bars, phrasing, seed)
            one, two = section(song, "chorus"), section(song, "chorus2")
            shift = two.start - one.start
            a, b = melody_in(song, one), melody_in(song, two)
            self.assertEqual([(round(n.start + shift, 6), n.dur, n.pitch) for n in a],
                             [(round(n.start, 6), n.dur, n.pitch) for n in b], case)  # note for note
            self.assertTrue(all(y.velocity == min(127, x.velocity + 3) for x, y in zip(a, b)), case)
            self.assertEqual([(round(s.start + shift, 6), s.length) for s in one.slots],
                             [(round(s.start, 6), s.length) for s in two.slots], case)
            diff = 0
            for x, y in zip(one.slots, two.slots):
                notes, held = slot_notes(song, y)
                if x.chord.symbol != y.chord.symbol:  # a new chord fits the melody (a kept one is the chorus's own)
                    self.assertTrue(fits(y.chord, notes, held, key, song.timesig), (case, y.chord.symbol))
                end = (y.start + y.length - two.start) / (4 * song.timesig.bar_quarters)
                if is_tonic(x.chord.roman) and abs(end - round(end)) < EPS:
                    self.assertEqual(x.chord, y.chord, case)  # every phrase still comes home
                elif x.chord.symbol != y.chord.symbol:
                    diff += 1
                    self.assertNotEqual(_degree(x.chord.roman), _degree(y.chord.roman), case)
                total += not (is_tonic(x.chord.roman) and abs(end - round(end)) < EPS)
            self.assertGreater(diff, 0, case)
            changed += diff
            if phrasing == "answer":  # the answer still starts like the question
                bq = song.timesig.bar_quarters
                head = [(round(s.start - two.start, 6), s.chord.symbol) for s in two.slots
                        if s.start < two.start + 2 * bq - EPS]
                answer = [(round(s.start - two.start - 4 * bq, 6), s.chord.symbol) for s in two.slots
                          if two.start + 4 * bq - EPS <= s.start < two.start + 6 * bq - EPS]
                self.assertEqual(head, answer, case)
            # the bass follows the new chords
            for sl in two.slots:
                first = [n for n in song.track("Bass").notes if abs(n.start - sl.start) < EPS]
                self.assertEqual(first[0].pitch % 12, sl.chord.root_pc, case)
        self.assertGreater(changed / total, 0.6)

    def test_other_worlds_are_heard(self):
        # Most new chords come from outside the key, like the chromatic mediants.
        outside = total = 0
        for seed in range(20):
            key = Key("C", "lydian")
            song = compose(key, 80, TimeSig.parse("4/4"), "intermediate", seed, FULL, mood="mystery")
            pcs = {(key.tonic_pc + i) % 12 for i in key.scale}
            for x, y in zip(section(song, "chorus").slots, section(song, "chorus2").slots):
                if x.chord.symbol != y.chord.symbol:
                    total += 1
                    outside += bool(set(y.chord.pitch_classes) - pcs)
        self.assertGreater(outside / total, 0.5)

    def test_forms_without_a_first_chorus_or_ending(self):
        ts = TimeSig.parse("4/4")
        song = compose(Key("D", "lydian"), 80, ts, "basic", 4, ("verse", "chorus2", "ending"), mood="mystery")
        self.assertTrue(melody_in(song, section(song, "chorus2")))  # nothing to repeat: a chorus of its own
        song = compose(Key("D", "lydian"), 80, ts, "basic", 4, ("chorus", "chorus2"), mood="mystery")
        last = song.track("Melody").notes[-1]
        self.assertAlmostEqual(last.start + last.dur, song.total_quarters)
        self.assertEqual(last.pitch % 12, song.key.tonic_pc)

    def test_same_seed_same_song(self):
        params = {"key": "A", "scale": "lydian", "tempo": 80, "mood": "mystery", "seed": 9, "level": "advanced",
                  "bass": True, "drums": True, "riff": True}
        a, b = build_song(dict(params)), build_song(dict(params))
        for name in ("Melody", "Chords", "Bass", "Drums", "Riff"):
            self.assertEqual(a.track(name).notes, b.track(name).notes)

    def test_chord_style_never_changes_the_new_chords(self):
        def chorus2(style):
            song = compose(Key("G", "lydian"), 80, TimeSig.parse("4/4"), "advanced", 6, FULL, style, "mystery")
            return [sl.chord.symbol for sl in section(song, "chorus2").slots], song.track("Melody").notes
        self.assertEqual(chorus2("chords"), chorus2("power"))


class MysteryGrooveTests(unittest.TestCase):
    def test_orbit_drums_are_soft_and_spacious(self):
        song = compose(Key("C"), 80, TimeSig.parse("4/4"), seed=1, form=FULL)
        def hits(style):
            return drum_part(song.sections, song.timesig, style, random.Random(0))
        orbit, straight = hits("orbit"), hits("straight")
        self.assertLess(len(orbit), len(straight) / 2)
        self.assertLess(sum(h[3] for h in orbit) / len(orbit), 64)
        self.assertLess(sum(h[2] == KICK for h in orbit), sum(h[2] == KICK for h in straight) / 2)
        self.assertTrue({FLOOR_TOM, LOW_TOM} <= {h[2] for h in orbit})

    def test_pedal_bass_and_clean_guitar(self):
        song = compose(Key("D", "lydian"), 80, TimeSig.parse("4/4"), seed=2, form=FULL, mood="mystery",
                       bass=True, riff=True)
        verse = section(song, "verse")
        bass = [n for n in song.track("Bass").notes if verse.start <= n.start < verse.start + verse.bars * 4]
        self.assertEqual({n.pitch % 12 for n in bass}, {song.key.tonic_pc})  # the one constant
        self.assertEqual(song.track("Riff").program, 27)


class MysteryInterfaceTests(unittest.TestCase):
    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "C", "--mood", "mystery", "--seed", "3", "--out", tmp, *args])
            [path] = Path(tmp).glob("*.json")
            return path.stem, [s["kind"] for s in json.loads(path.read_text())["sections"]]

    def test_cli_suggests_lydian_and_a_second_chorus(self):
        self.assertEqual(self.run_cli(), ("C_lydian_80bpm_4-4_basic_mystery_seed3", list(FULL)))
        self.assertEqual(self.run_cli("--form", "intro,verse,chorus,ending")[1], ["intro", "verse", "chorus", "ending"])

    def test_web_app_uses_the_mood_s_form_unless_given_one(self):
        self.assertEqual([s.kind for s in build_song({"mood": "mystery", "seed": 1}).sections], list(FULL))
        song = build_song({"mood": "mystery", "seed": 1, "form": ["verse", "chorus"]})
        self.assertEqual([s.kind for s in song.sections], ["verse", "chorus"])
        self.assertNotIn("chorus2", [s.kind for s in build_song({"mood": "sad", "seed": 1}).sections])


if __name__ == "__main__":
    unittest.main()
