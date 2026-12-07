"""Modes: Dorian, Phrygian, Lydian and Mixolydian beside major and minor."""
import contextlib
import io
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from music_composer.arranger import compose
from music_composer.cli import main as cli_main
from music_composer.melody import chord_scale
from music_composer.midi_export import song_to_midi
from music_composer.moods import MOOD_IDS
from music_composer.progressions import (MODE_CADENCE, MODE_PROGRESSIONS, MODE_SUBSTITUTIONS, _degree, is_tonic,
                                         parse_progression, substitute)
from music_composer.rhythm import TimeSig
from music_composer.theory import MODES, SCALES, Key, parse_roman
from music_composer.ui import OPTIONS, build_song
from music_composer.voicing import CHORD_HIGH, CHORD_LOW, voice_chord
from tests.test_phrasing import phrase_end_notes

KEYS = ["C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B"]
FULL = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
BODY = ("verse", "chorus", "verse2", "chorus2")
SIGNATURE = {"dorian": 9, "phrygian": 1, "lydian": 6, "mixolydian": 10}  # semitones above the tonic
EPS = 1e-6


def mode_pcs(key):
    return {(key.tonic_pc + i) % 12 for i in key.scale}


def tokens(mode):
    out = {alt for alts in MODE_SUBSTITUTIONS[mode].values() for alt in alts} | set(MODE_CADENCE[mode])
    for sections in MODE_PROGRESSIONS[mode].values():
        out |= {t for specs in sections.values() for spec in specs for t, _ in parse_progression(spec)}
    return out


class ModeTheoryTests(unittest.TestCase):
    def test_scales(self):
        self.assertEqual(SCALES["dorian"], (0, 2, 3, 5, 7, 9, 10))
        self.assertEqual(set(MODES), set(MODE_PROGRESSIONS))
        self.assertEqual(Key("D", "ionian"), Key("D", "major"))
        self.assertEqual(Key("D", "aeolian").mode, "minor")
        with self.assertRaises(ValueError):
            Key("C", "locrian")

    def test_numerals_name_modal_chords_as_musicians_do(self):
        def symbols(tonic, mode, spec):
            return [parse_roman(t, Key(tonic, mode)).symbol for t in spec.split()]
        self.assertEqual(symbols("A", "dorian", "i IV ii #vi° VII"), ["Am", "D", "Bm", "F#dim", "G"])
        self.assertEqual(symbols("A", "phrygian", "i bII III iv vii"), ["Am", "Bb", "C", "Dm", "Gm"])
        self.assertEqual(symbols("C", "lydian", "I II vii #iv°"), ["C", "D", "Bm", "F#dim"])
        self.assertEqual(symbols("C", "mixolydian", "I bVII v IV"), ["C", "Bb", "Gm", "F"])

    def test_key_signature_follows_the_parallel_major_or_minor(self):
        self.assertEqual(Key("A", "dorian").key_signature(), Key("A", "minor").key_signature())
        self.assertEqual(Key("E", "phrygian").key_signature(), 1)
        self.assertEqual(Key("F", "lydian").key_signature(), -1)
        song = compose(Key("A", "dorian"), 80, TimeSig.parse("4/4"), seed=1)
        self.assertIn(bytes([0xFF, 0x59, 0x02, 0x00, 0x01]), song_to_midi(song, "t"))  # 0 sharps, minor


class ModeLibraryTests(unittest.TestCase):
    def test_every_chord_belongs_to_the_mode_in_every_key(self):
        for mode in MODES:
            for tonic, token in itertools.product(KEYS, sorted(tokens(mode))):
                key = Key(tonic, mode)
                chord = parse_roman(token, key)
                self.assertTrue(set(chord.pitch_classes) <= mode_pcs(key), (mode, tonic, token, chord.symbol))
                notes = voice_chord(chord)
                self.assertTrue(CHORD_LOW <= min(notes) and max(notes) <= CHORD_HIGH, (mode, tonic, token))

    def test_sections_are_shaped_for_question_and_answer(self):
        for mode, tiers in MODE_PROGRESSIONS.items():
            for tier, sections in tiers.items():
                for spec in sections["verse"]:  # Verse 2 can vary it, and the question ends open
                    prog = parse_progression(spec)
                    self.assertNotEqual(substitute(prog, MODE_SUBSTITUTIONS[mode], random.Random(0)), prog, spec)
                    self.assertFalse(is_tonic(prog[-1][0]), spec)
                    self.assertAlmostEqual(sum(b for _, b in prog), 4, msg=spec)
                for spec in sections["chorus"]:
                    self.assertAlmostEqual(sum(b for _, b in parse_progression(spec)), 4, msg=spec)
                for spec in sections["ending"]:
                    self.assertTrue(is_tonic(parse_progression(spec)[-1][0]), spec)


class ModeSongTests(unittest.TestCase):
    def test_songs_stay_in_the_mode_and_come_home(self):
        for mode, level, sig, mood, bars, seed in itertools.product(
                MODES, ("basic", "intermediate", "advanced"), ("4/4", "6/8", "3/4"), ("none", "sad", "angry"),
                (8, 16), range(2)):
            key = Key("D", mode)
            song = compose(key, 90, TimeSig.parse(sig), level, seed, FULL, "arpeggio", mood, section_bars=bars,
                           riff=True)
            case = (mode, level, sig, mood, bars, seed)
            pcs = mode_pcs(key)
            for name in ("Melody", "Chords", "Riff"):
                self.assertTrue(all(n.pitch % 12 in pcs for n in song.track(name).notes), (case, name))
            mel = [n.pitch % 12 for n in song.track("Melody").notes]
            self.assertIn((key.tonic_pc + SIGNATURE[mode]) % 12, mel, case)  # the mode's colour note is heard
            for sec in song.sections:
                if sec.kind in BODY:
                    self.assertTrue(is_tonic(sec.slots[-1].chord.roman), (case, sec.label))
                    ends = [n.pitch % 12 for n in phrase_end_notes(song, sec)]
                    self.assertEqual(ends[-1], key.tonic_pc, (case, sec.label))      # the last answer lands home
                    self.assertTrue(all(e != key.tonic_pc for e in ends[:-1]), (case, sec.label, ends))
            self.assertTrue(is_tonic(song.sections[-1].slots[-1].chord.roman), case)

    def test_answers_come_home_from_the_mode_s_own_chords(self):
        # Never V -> I: Dorian and Phrygian have no major V, Lydian and Mixolydian come home from II and bVII.
        allowed = {"dorian": {"IV", "VII"}, "phrygian": {"bII", "VII"}, "lydian": {"II"},
                   "mixolydian": {"bVII", "IV"}}
        for mode, level, seed in itertools.product(MODES, ("basic", "advanced"), range(12)):
            song = compose(Key("A", mode), 90, TimeSig.parse("4/4"), level, seed, FULL, section_bars=16)
            for sec in song.sections:
                if sec.kind in BODY:
                    self.assertIn(_degree(sec.slots[-2].chord.roman), allowed[mode], (mode, level, seed, sec.label))

    def test_same_seed_same_song_and_moods_keep_their_melody_style(self):
        a = compose(Key("E", "phrygian"), 140, TimeSig.parse("4/4"), "intermediate", 7, FULL, mood="angry")
        b = compose(Key("E", "phrygian"), 140, TimeSig.parse("4/4"), "intermediate", 7, FULL, mood="angry")
        self.assertEqual(a.track("Melody").notes, b.track("Melody").notes)
        # A mood doesn't change a mode's chords (except Angry's plain chords), only the melody,
        # groove and loudness.
        c = compose(Key("E", "phrygian"), 140, TimeSig.parse("4/4"), "intermediate", 7, FULL, mood="sad")
        d = compose(Key("E", "phrygian"), 140, TimeSig.parse("4/4"), "intermediate", 7, FULL)
        chords = lambda s: [sl.chord.symbol for sec in s.sections for sl in sec.slots]
        self.assertEqual(chords(c), chords(d))
        self.assertEqual(chords(a), [sym.replace("maj7", "") for sym in chords(d)])
        self.assertNotEqual(c.track("Melody").notes, d.track("Melody").notes)

    def test_angry_drops_major_sevenths_in_modes_too(self):
        for mode, level, seed in itertools.product(MODES, ("intermediate", "advanced"), range(6)):
            song = compose(Key("E", mode), 140, TimeSig.parse("4/4"), level, seed, FULL, mood="angry")
            for sec in song.sections:
                for sl in sec.slots:
                    self.assertNotIn(11, sl.chord.intervals, (mode, seed, sl.chord.symbol))
            verse = [sl.chord.roman for sl in song.sections[1].slots]
            verse2 = [sl.chord.roman for sl in song.sections[3].slots]
            self.assertNotEqual(verse, verse2, (mode, level, seed))  # Verse 2 still changes a chord

    def test_every_mood_works_in_every_mode(self):
        for mode, mood in itertools.product(MODES, MOOD_IDS):
            song = compose(Key("G", mode), 100, TimeSig.parse("4/4"), "advanced", 3, FULL, mood=mood,
                           bass=True, drums=True)
            self.assertTrue(song.track("Melody").notes, (mode, mood))


class ModeInterfaceTests(unittest.TestCase):
    def test_ui(self):
        self.assertEqual(OPTIONS["scales"], ["major", "minor", "dorian", "phrygian", "lydian", "mixolydian"])
        self.assertEqual(OPTIONS["scale_info"]["dorian"]["family"], "minor")
        self.assertEqual(build_song({"key": "A", "scale": "dorian", "seed": 2}).key.name, "A dorian")
        self.assertEqual(build_song({"key": "A", "scale": "aeolian", "seed": 2}).key.mode, "minor")
        with self.assertRaises(ValueError):
            build_song({"scale": "locrian"})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "A", "--scale", "dorian", "--seed", "4", "--out", tmp])
            name = "A_dorian_100bpm_4-4_basic_seed4"
            self.assertEqual([p.name for p in Path(tmp).glob("*.mid")], [name + ".mid"])
            self.assertIn("Key: A dorian", (Path(tmp) / f"{name}.txt").read_text())


if __name__ == "__main__":
    unittest.main()
