"""The Fleeting mood: hovering chords, deceptive moves, and an ending that doesn't settle."""
import contextlib
import io
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from music_composer.arranger import compose
from music_composer.cli import main as cli_main
from music_composer.groove import KICK, bass_part, drum_part
from music_composer.moods import MOODS
from music_composer.progressions import _degree, is_tonic, parse_progression, substitute
from music_composer.rhythm import TimeSig
from music_composer.theory import MODES, Key, parse_roman
from music_composer.ui import OPTIONS, build_song

FULL = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
BODY = ("verse", "chorus", "verse2", "chorus2")
KEYS = ["C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B"]
FLEETING = MOODS["fleeting"]
# A deceptive move: the chord that leads home, followed by something else.
DECEPTIVE = {"major": ("V", {"VI", "III"}), "minor": ("V", {"VI"}), "dorian": ("IV", {"III"})}


def chords(song):
    return [sl.chord for sec in song.sections for sl in sec.slots]


class FleetingLibraryTests(unittest.TestCase):
    def test_dorian_chords_stay_in_the_mode(self):
        for tier, sections in FLEETING["progressions"]["dorian"].items():
            tokens = {t for specs in sections.values() for spec in specs for t, _ in parse_progression(spec)}
            tokens |= {a for alts in FLEETING["substitutions"]["dorian"].values() for a in alts}
            for tonic, token in itertools.product(KEYS, tokens):
                key = Key(tonic, "dorian")
                mode = {(key.tonic_pc + i) % 12 for i in key.scale}
                self.assertTrue(set(parse_roman(token, key).pitch_classes) <= mode, (tier, tonic, token))

    def test_shapes(self):
        for mode, tiers in FLEETING["progressions"].items():
            for tier, sections in tiers.items():
                case = (mode, tier)
                for spec in sections["verse"]:
                    prog = parse_progression(spec)
                    self.assertFalse(is_tonic(prog[-1][0]), (case, spec))  # the question ends open
                    self.assertNotEqual(substitute(prog, FLEETING["substitutions"][mode], random.Random(0)),
                                        prog, (case, spec))
                for spec in sections["ending"]:  # the last chord holds the home note but isn't home
                    last = parse_progression(spec)[-1][0]
                    self.assertFalse(is_tonic(last), (case, spec))
                    self.assertIn(0, parse_roman(last, Key("C", mode)).pitch_classes, (case, spec))
                # somewhere the chord that leads home goes elsewhere
                lead, away = DECEPTIVE[mode]
                pairs = {(_degree(a), _degree(b)) for specs in sections.values() for spec in specs
                         for (a, _), (b, _) in zip(parse_progression(spec), parse_progression(spec)[1:])}
                self.assertTrue(any(a == lead and b in away for a, b in pairs), case)

    def test_suggestions(self):
        self.assertEqual((FLEETING["scale"], FLEETING["tempo"], FLEETING["time"]), ("dorian", 72, "6/8"))
        mood = next(m for m in OPTIONS["moods"] if m["id"] == "fleeting")
        self.assertEqual((mood["scale"], mood["time"], mood["own_modes"]), ("dorian", "6/8", ["dorian"]))
        own = {"fleeting": ["dorian"], "mystery": ["lydian"]}
        self.assertTrue(all(m["own_modes"] == own.get(m["id"], []) for m in OPTIONS["moods"]))


class FleetingSongTests(unittest.TestCase):
    def test_answers_come_home_but_the_song_does_not(self):
        for scale, level, sig, bars, seed in itertools.product(
                ("major", "minor", "dorian"), ("basic", "intermediate", "advanced"), ("6/8", "4/4", "3/4"),
                (8, 16), range(3)):
            key = Key("A", scale)
            song = compose(key, 72, TimeSig.parse(sig), level, seed, FULL, "arpeggio", "fleeting",
                           section_bars=bars, bass=True, drums=True, riff=True)
            case = (scale, level, sig, bars, seed)
            for sec in song.sections:
                if sec.kind in BODY:
                    self.assertTrue(is_tonic(sec.slots[-1].chord.roman), (case, sec.label))
            last = song.sections[-1].slots[-1].chord
            self.assertFalse(is_tonic(last.roman), case)
            mel = song.track("Melody").notes
            self.assertNotEqual(mel[-1].pitch % 12, key.tonic_pc, case)
            self.assertIn(mel[-1].pitch % 12, last.pitch_classes, case)
            self.assertAlmostEqual(mel[-1].start + mel[-1].dur, song.total_quarters)
            if scale == "dorian":
                mode = {(key.tonic_pc + i) % 12 for i in key.scale}
                for name in ("Melody", "Chords", "Bass", "Riff"):
                    self.assertTrue(all(n.pitch % 12 in mode for n in song.track(name).notes), (case, name))
                answers = [_degree(sec.slots[-2].chord.roman) for sec in song.sections if sec.kind in BODY]
                self.assertTrue(set(answers) <= {"IV", "VII"}, (case, answers))  # never V -> i

    def test_sus_chords_are_heard(self):
        # Hovering chords are the point of the mood: every song has suspensions, about a fifth of its chords.
        for scale, level in itertools.product(("major", "minor", "dorian"), ("basic", "intermediate", "advanced")):
            total = sus = 0
            for seed in range(15):
                song = compose(Key("A", scale), 72, TimeSig.parse("6/8"), level, seed, FULL, mood="fleeting")
                n = sum("sus" in c.roman for c in chords(song))
                self.assertGreater(n, 0, (scale, level, seed))
                total, sus = total + len(chords(song)), sus + n
            self.assertGreater(sus / total, 0.15, (scale, level))

    def test_deceptive_moves_are_heard(self):
        for scale in ("major", "minor", "dorian"):
            lead, away = DECEPTIVE[scale]
            found = 0
            for seed in range(20):
                song = compose(Key("D", scale), 72, TimeSig.parse("6/8"), "basic", seed, FULL, mood="fleeting")
                degs = [_degree(c.roman) for c in chords(song)]
                found += sum(a == lead and b in away for a, b in zip(degs, degs[1:]))
            self.assertGreater(found, 5, scale)

    def test_verse2_changes_one_chord(self):
        for scale, level, seed in itertools.product(("major", "minor", "dorian"), ("basic", "advanced"), range(12)):
            song = compose(Key("E", scale), 72, TimeSig.parse("6/8"), level, seed, FULL, mood="fleeting")
            verse = [(sl.chord.roman, sl.length) for sl in song.sections[1].slots]
            verse2 = [(sl.chord.roman, sl.length) for sl in song.sections[3].slots]
            self.assertEqual([b for _, b in verse], [b for _, b in verse2], (scale, level, seed))
            self.assertEqual(sum(a != b for a, b in zip(verse, verse2)), 1, (scale, level, seed))

    def test_a_mode_without_its_own_chords_uses_the_mode_s(self):
        for mode in set(MODES) - {"dorian"}:
            a = compose(Key("E", mode), 72, TimeSig.parse("6/8"), "intermediate", 2, FULL, mood="fleeting")
            b = compose(Key("E", mode), 72, TimeSig.parse("6/8"), "intermediate", 2, FULL)
            self.assertEqual([c.symbol for c in chords(a)], [c.symbol for c in chords(b)], mode)
            self.assertNotEqual(a.track("Melody").notes[-1].pitch % 12, a.key.tonic_pc, mode)

    def test_same_seed_same_song(self):
        a = build_song({"key": "A", "scale": "dorian", "time": "6/8", "tempo": 72, "mood": "fleeting", "seed": 5,
                        "level": "advanced", "bass": True, "drums": True})
        b = build_song({"key": "A", "scale": "dorian", "time": "6/8", "tempo": 72, "mood": "fleeting", "seed": 5,
                        "level": "advanced", "bass": True, "drums": True})
        for name in ("Melody", "Chords", "Bass", "Drums"):
            self.assertEqual(a.track(name).notes, b.track(name).notes)


class FleetingGrooveTests(unittest.TestCase):
    def test_float_bass_holds_one_note_per_chord_until_the_chorus(self):
        song = compose(Key("A", "dorian"), 72, TimeSig.parse("6/8"), "basic", 1, FULL, mood="fleeting")
        bass = bass_part(song.sections, song.key, song.timesig, "float", random.Random(0))
        for sec in song.sections:
            for sl in sec.slots:
                inside = [b for b in bass if sl.start - 1e-6 <= b[0] < sl.start + sl.length - 1e-6]
                bars = sl.length / song.timesig.bar_quarters
                if sec.kind in ("intro", "verse", "verse2"):
                    self.assertEqual(len(inside), max(1, round(bars)), (sec.kind, sl.chord.symbol))
                    self.assertTrue(all(b[2] % 12 == sl.chord.root_pc for b in inside))

    def test_brush_drums_are_the_softest(self):
        song = compose(Key("C"), 72, TimeSig.parse("6/8"), seed=1, form=FULL)
        def loudness(style):
            hits = drum_part(song.sections, song.timesig, style, random.Random(0))
            return sum(v for *_, v in hits) / len(hits), sum(1 for h in hits if h[2] == KICK)
        brush, halftime, straight = loudness("brush"), loudness("halftime"), loudness("straight")
        self.assertLess(brush[0], halftime[0])
        self.assertLess(brush[1], straight[1])

    def test_riff_is_a_nylon_guitar(self):
        song = compose(Key("A", "dorian"), 72, TimeSig.parse("6/8"), seed=1, mood="fleeting", riff=True)
        self.assertEqual(song.track("Riff").program, 24)


class FleetingInterfaceTests(unittest.TestCase):
    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "A", "--mood", "fleeting", "--seed", "3", "--out", tmp, *args])
            return [p.name for p in Path(tmp).glob("*.mid")]

    def test_cli_uses_the_suggested_scale_tempo_and_time(self):
        self.assertEqual(self.run_cli(), ["A_dorian_72bpm_6-8_basic_fleeting_seed3.mid"])
        self.assertEqual(self.run_cli("--time", "4/4", "--scale", "minor"),
                         ["A_minor_72bpm_4-4_basic_fleeting_seed3.mid"])

    def test_other_moods_keep_4_4_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "A", "--mood", "sad", "--seed", "3", "--out", tmp])
            self.assertEqual([p.name for p in Path(tmp).glob("*.mid")], ["A_minor_72bpm_4-4_basic_sad_seed3.mid"])


if __name__ == "__main__":
    unittest.main()
