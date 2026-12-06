"""The Power chord style, the Riff track and the angry mood's plainer chords."""
import contextlib
import io
import itertools
import tempfile
import unittest
from pathlib import Path

from music_composer.arranger import compose, power_chord
from music_composer.cli import main as cli_main
from music_composer.groove import RIFF_SECTIONS
from music_composer.melody import chord_scale
from music_composer.moods import MOOD_IDS, MOODS
from music_composer.progressions import parse_progression
from music_composer.rhythm import TimeSig
from music_composer.theory import Key
from music_composer.ui import OPTIONS, build_song, song_payload

FULL = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
SIGS = ("4/4", "3/4", "6/8", "5/4", "12/8", "2/4")
EPS = 1e-6


def slot_at(song, t):
    for sec in song.sections:
        for sl in sec.slots:
            if sl.start - EPS <= t < sl.start + sl.length - EPS:
                return sec, sl
    raise AssertionError(f"no chord at {t}")


def overlaps(notes):
    by_pitch = {}
    for n in notes:
        by_pitch.setdefault(n.pitch, []).append((n.start, n.start + n.dur))
    return any(e1 > s2 + EPS for spans in by_pitch.values()
               for (_, e1), (s2, _) in zip(sorted(spans), sorted(spans)[1:]))


class AngryChordTests(unittest.TestCase):
    def test_angry_has_no_major_sevenths(self):
        for mode, tiers in MOODS["angry"]["progressions"].items():
            tokens = {t for sections in tiers.values() for specs in sections.values() for spec in specs
                      for t, _ in parse_progression(spec)}
            tokens |= {alt for alts in MOODS["angry"]["substitutions"][mode].values() for alt in alts}
            self.assertFalse([t for t in tokens if "maj7" in t], mode)

    def test_other_moods_keep_theirs(self):
        def has_maj7(mood):
            return any("maj7" in spec for tiers in MOODS[mood]["progressions"].values()
                       for sections in tiers.values() for specs in sections.values() for spec in specs)
        self.assertTrue(has_maj7("sad"))
        self.assertTrue(has_maj7("happy"))


class PowerChordTests(unittest.TestCase):
    def test_power_chords_are_root_fifth_octave(self):
        for mood, mode, sig, level, seed in itertools.product(("none", "angry", "eerie"), ("major", "minor"), SIGS,
                                                              ("basic", "advanced"), range(2)):
            song = compose(Key("E", mode), 140, TimeSig.parse(sig), level, seed, FULL, "power", mood)
            notes = song.track("Chords").notes
            case = (mood, mode, sig, level, seed)
            self.assertFalse(overlaps(notes), case)
            for n in notes:
                _, sl = slot_at(song, n.start)
                self.assertIn(n.pitch, power_chord(sl.chord), case)
                self.assertTrue(40 <= n.pitch <= 63, case)  # E2 .. D#4
            for sec in song.sections:  # every chord change is struck
                for sl in sec.slots:
                    self.assertTrue(any(abs(n.start - sl.start) < EPS for n in notes), (case, sl.start))
            last = song.sections[-1].slots[-1]
            final = [n for n in notes if abs(n.start - last.start) < EPS]
            self.assertEqual(len(final), 3, case)
            self.assertTrue(all(abs(n.start + n.dur - song.total_quarters) < EPS for n in final), case)

    def test_verses_chug_and_choruses_ring(self):
        song = compose(Key("E", "minor"), 140, TimeSig.parse("4/4"), "basic", 4, FULL, "power", "angry")
        def mean_dur(kind):
            durs = [n.dur for n in song.track("Chords").notes if slot_at(song, n.start)[0].kind == kind]
            return sum(durs) / len(durs)
        self.assertLess(mean_dur("verse"), mean_dur("chorus"))
        self.assertLess(mean_dur("chorus"), mean_dur("intro"))

    def test_power_chords_dont_change_the_melody(self):
        for seed in range(4):
            a = compose(Key("E", "minor"), 140, TimeSig.parse("4/4"), "advanced", seed, FULL, "chords", "angry")
            b = compose(Key("E", "minor"), 140, TimeSig.parse("4/4"), "advanced", seed, FULL, "power", "angry")
            self.assertEqual(a.track("Melody").notes, b.track("Melody").notes)

    def test_diminished_chords_keep_their_flat_fifth(self):
        song = compose(Key("C"), 100, TimeSig.parse("4/4"), "advanced", 0, FULL, "power")
        for sec in song.sections:
            for sl in sec.slots:
                root, fifth, octave = power_chord(sl.chord)
                self.assertEqual(fifth - root, sl.chord.fifth_interval)
                self.assertEqual(octave - root, 12)


class RiffTests(unittest.TestCase):
    def test_riff_follows_the_chords(self):
        for mood, mode, sig, level, phrasing, seed in itertools.product(
                MOOD_IDS, ("major", "minor"), SIGS, ("basic", "advanced"), ("answer", "loop"), range(1)):
            song = compose(Key("A", mode), 120, TimeSig.parse(sig), level, seed, FULL, mood=mood,
                           phrasing=phrasing, riff=True)
            notes = song.track("Riff").notes
            case = (mood, mode, sig, level, phrasing, seed)
            self.assertTrue(notes, case)
            self.assertFalse(overlaps(notes), case)
            for n in notes:
                sec, sl = slot_at(song, n.start)
                self.assertIn(sec.kind, RIFF_SECTIONS, case)          # the chorus has no riff
                self.assertIn(n.pitch % 12, chord_scale(song.key, sl.chord), case)
                self.assertTrue(28 <= n.pitch <= 76, case)
                self.assertLessEqual(n.start + n.dur, sl.start + sl.length + EPS, case)

    def test_riff_repeats_every_two_bars(self):
        song = compose(Key("E", "minor"), 140, TimeSig.parse("4/4"), "basic", 2, FULL, mood="angry", riff=True)
        intro = song.sections[0]
        def rhythm(bar):
            s = intro.start + bar * 4
            return [round(n.start - s, 6) for n in song.track("Riff").notes if s - EPS <= n.start < s + 4 - EPS]
        self.assertEqual(rhythm(0), rhythm(2))
        self.assertEqual(rhythm(1), rhythm(3))

    def test_riff_changes_nothing_else(self):
        for mood, seed in itertools.product(MOOD_IDS, range(3)):
            a = compose(Key("D", "minor"), 120, TimeSig.parse("4/4"), "advanced", seed, FULL, "power", mood,
                        bass=True, drums=True)
            b = compose(Key("D", "minor"), 120, TimeSig.parse("4/4"), "advanced", seed, FULL, "power", mood,
                        bass=True, drums=True, riff=True)
            for name in ("Melody", "Chords", "Bass", "Drums"):
                self.assertEqual(a.track(name).notes, b.track(name).notes, (mood, seed, name))
            self.assertFalse(a.has_track("Riff"))
            again = compose(Key("D", "minor"), 120, TimeSig.parse("4/4"), "advanced", seed, FULL, "power", mood,
                            riff=True)
            self.assertEqual(again.track("Riff").notes, b.track("Riff").notes)

    def test_riff_track_and_instrument(self):
        song = compose(Key("E", "minor"), 140, TimeSig.parse("4/4"), seed=1, mood="angry", riff=True)
        riff = song.track("Riff")
        self.assertEqual((riff.channel, riff.program), (3, 30))  # GM 31: Distortion Guitar
        clean = compose(Key("C"), 100, TimeSig.parse("4/4"), seed=1, mood="happy", riff=True).track("Riff")
        self.assertEqual(clean.program, 27)

    def test_form_without_riff_sections(self):
        song = compose(Key("C"), 100, TimeSig.parse("4/4"), seed=1, form=("chorus",), riff=True)
        self.assertEqual(song.track("Riff").notes, [])


class InterfaceTests(unittest.TestCase):
    def test_ui_options_and_payload(self):
        self.assertIn("power", [s["id"] for s in OPTIONS["chord_styles"]])
        self.assertIn("riff", [g["id"] for g in OPTIONS["guide_tracks"]])
        song = build_song({"key": "E", "scale": "minor", "seed": 3, "mood": "angry", "chord_style": "power",
                           "riff": True})
        payload = song_payload(song)
        self.assertEqual(payload["chord_style"], "power")
        self.assertIn("Riff", [t["name"] for t in payload["tracks"]])
        self.assertTrue(payload["filename"].endswith("_power_riff.mid"))
        with self.assertRaises(ValueError):
            build_song({"riff": "yes"})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "E", "--mood", "angry", "--seed", "1", "--chord-style", "power", "--riff",
                          "--drums", "--out", tmp])
            self.assertEqual([p.name for p in Path(tmp).glob("*.mid")],
                             ["E_minor_140bpm_4-4_basic_angry_seed1_power_drums_riff.mid"])


if __name__ == "__main__":
    unittest.main()
