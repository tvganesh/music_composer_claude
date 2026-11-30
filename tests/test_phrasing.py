"""Question-and-answer phrasing, 'loop' phrasing and 16-bar sections."""
import contextlib
import io
import itertools
import tempfile
import unittest
from pathlib import Path

from music_composer.arranger import compose
from music_composer.cli import main as cli_main
from music_composer.moods import MOOD_IDS
from music_composer.progressions import LEVELS, answer_phrase, is_tonic, parse_progression
from music_composer.rhythm import TimeSig
from music_composer.theory import Key
from music_composer.ui import OPTIONS, build_song

FULL = ("intro", "verse", "chorus", "verse2", "chorus2", "ending")
BODY = ("verse", "chorus", "verse2", "chorus2")
EPS = 1e-6


def phrase_end_notes(song, sec):
    """The last melody note of each 4-bar phrase in a section."""
    bq = song.timesig.bar_quarters
    mel = song.track("Melody").notes
    out = []
    for p in range(int(sec.bars // 4)):
        end = sec.start + (p + 1) * 4 * bq
        inside = [n for n in mel if end - 4 * bq - EPS <= n.start < end - EPS]
        out.append(inside[-1])
    return out


class AnswerPhraseTests(unittest.TestCase):
    def test_answer_keeps_the_start_and_lands_home(self):
        self.assertEqual(answer_phrase(parse_progression("I vi IV V"), "I", "V"),
                         [("I", 1.0), ("vi", 1.0), ("IV", 0.5), ("V", 0.5), ("I", 1.0)])

    def test_a_chord_that_doesnt_lead_home_is_replaced_by_the_dominant(self):
        self.assertEqual(answer_phrase(parse_progression("IV V iii vi"), "I", "V7"),
                         [("IV", 1.0), ("V", 1.0), ("iii", 0.5), ("V7", 0.5), ("I", 1.0)])

    def test_rock_and_phrygian_cadences_are_kept(self):
        self.assertEqual(answer_phrase(parse_progression("i VI III VII"), "i", "V")[-2:], [("VII", 0.5), ("i", 1.0)])
        self.assertEqual(answer_phrase(parse_progression("i bII i V"), "i", "V")[-3:],
                         [("i", 0.5), ("V", 0.5), ("i", 1.0)])

    def test_a_progression_ending_at_home_answers_itself(self):
        prog = parse_progression("I bVI bVII I")
        self.assertEqual(answer_phrase(prog, "I", "V"), prog)

    def test_answers_are_four_bars(self):
        prog = parse_progression("Imaj7 V7/vi vi7 ii7:0.5 V7:0.5")
        self.assertAlmostEqual(sum(b for _, b in answer_phrase(prog, "Imaj7", "V7")), 4)

    def test_is_tonic(self):
        for t in ("I", "i", "i7", "Imaj9", "Isus4", "imaj7"):
            self.assertTrue(is_tonic(t), t)
        for t in ("IV", "iv", "iii", "III+", "bII", "vi", "V7/ii", "#i°7"):
            self.assertFalse(is_tonic(t), t)


class QuestionAndAnswerSongTests(unittest.TestCase):
    def test_answer_is_the_default(self):
        song = compose(Key("C"), 100, TimeSig.parse("4/4"), seed=1)
        self.assertEqual((song.phrasing, song.section_bars), ("answer", 8))

    def test_every_verse_and_chorus_comes_home(self):
        for level, mode, mood, bars, seed in itertools.product(LEVELS, ("major", "minor"), MOOD_IDS, (8, 16),
                                                                range(2)):
            song = compose(Key("Eb", mode), 100, TimeSig.parse("4/4"), level, seed, FULL, mood=mood,
                           section_bars=bars)
            for sec in song.sections:
                if sec.kind in BODY:
                    case = (level, mode, mood, bars, seed, sec.label)
                    self.assertEqual(sec.bars, bars, case)
                    self.assertTrue(is_tonic(sec.slots[-1].chord.roman), case)
                    # The answer starts like the question: the same first two bars.
                    bq = song.timesig.bar_quarters
                    first = [(round(s.start - sec.start, 6), s.chord.roman) for s in sec.slots
                             if s.start < sec.start + 2 * bq - EPS]
                    answer = [(round(s.start - sec.start - 4 * bq, 6), s.chord.roman) for s in sec.slots
                              if sec.start + 4 * bq - EPS <= s.start < sec.start + 6 * bq - EPS]
                    if sec.kind != "verse2":  # Verse 2 may change a chord here
                        self.assertEqual(first, answer, case)

    def test_melody_asks_then_answers(self):
        for level, mode, sig, mood, bars, seed in itertools.product(
                LEVELS, ("major", "minor"), ("4/4", "3/4", "6/8", "5/4"), ("none", "sad", "eerie"), (8, 16), range(2)):
            song = compose(Key("A", mode), 100, TimeSig.parse(sig), level, seed, FULL, mood=mood, section_bars=bars)
            tonic = song.key.tonic_pc
            for sec in song.sections:
                if sec.kind not in BODY:
                    continue
                ends = [n.pitch % 12 for n in phrase_end_notes(song, sec)]
                case = (level, mode, sig, mood, bars, seed, sec.label, ends)
                self.assertEqual(ends[-1], tonic, case)               # the last answer lands home
                self.assertTrue(all(e != tonic for e in ends[:-1]), case)  # everything before stays open

    def test_sixteen_bar_sections(self):
        song = compose(Key("G"), 140, TimeSig.parse("4/4"), "basic", 5, FULL, section_bars=16)
        self.assertEqual([s.bars for s in song.sections], [4, 16, 16, 16, 16, song.sections[-1].bars])
        self.assertEqual(compose(Key("G"), 140, TimeSig.parse("4/4"), "basic", 5, FULL, section_bars=16)
                         .track("Melody").notes, song.track("Melody").notes)

    def test_verse2_still_changes_one_chord(self):
        for level, mode, bars, seed in itertools.product(LEVELS, ("major", "minor"), (8, 16), range(6)):
            song = compose(Key("D", mode), 100, TimeSig.parse("4/4"), level, seed, FULL, section_bars=bars)
            verse = [s.chord.roman for s in song.sections[1].slots]
            verse2 = [s.chord.roman for s in song.sections[3].slots]
            case = (level, mode, bars, seed)
            self.assertEqual(len(verse), len(verse2), case)
            changed = [i for i, (a, b) in enumerate(zip(verse, verse2)) if a != b]
            if bars == 8:
                self.assertEqual(len(changed), 1, case)
            else:  # the change sits in the second half, once in its question and once in its answer
                self.assertIn(len(changed), (1, 2), case)
                half = sum(1 for s in song.sections[3].slots if s.start < song.sections[3].start + 8 * 4 - EPS)
                self.assertTrue(all(i >= half for i in changed), case)

    def test_guide_tracks_and_chord_style_dont_change_the_melody(self):
        base = compose(Key("F"), 100, TimeSig.parse("4/4"), "advanced", 9, FULL, section_bars=16)
        other = compose(Key("F"), 100, TimeSig.parse("4/4"), "advanced", 9, FULL, "arpeggio",
                        bass=True, drums=True, section_bars=16)
        self.assertEqual(base.track("Melody").notes, other.track("Melody").notes)


class LoopPhrasingTests(unittest.TestCase):
    def test_loop_repeats_the_progression(self):
        song = compose(Key("C"), 100, TimeSig.parse("4/4"), "basic", 3, FULL, phrasing="loop")
        verse = [s.chord.roman for s in song.sections[1].slots]
        self.assertEqual(verse[:4], verse[4:])

    def test_phrasings_share_the_intro(self):
        a = compose(Key("C"), 100, TimeSig.parse("4/4"), "basic", 3, FULL, phrasing="loop")
        b = compose(Key("C"), 100, TimeSig.parse("4/4"), "basic", 3, FULL)
        intro = lambda s: [(sl.chord.roman, sl.start) for sl in s.sections[0].slots]
        self.assertEqual(intro(a), intro(b))

    def test_bad_values_are_rejected(self):
        with self.assertRaises(ValueError):
            compose(Key("C"), 100, TimeSig.parse("4/4"), phrasing="rondo")
        with self.assertRaises(ValueError):
            compose(Key("C"), 100, TimeSig.parse("4/4"), section_bars=12)


class InterfaceTests(unittest.TestCase):
    def test_ui_options_and_validation(self):
        self.assertEqual([p["id"] for p in OPTIONS["phrasings"]], ["answer", "loop"])
        self.assertEqual(OPTIONS["section_lengths"], [8, 16])
        song = build_song({"key": "C", "seed": 1, "phrasing": "loop", "section_bars": 16})
        self.assertEqual((song.phrasing, song.section_bars), ("loop", 16))
        for bad in ({"phrasing": "x"}, {"section_bars": 12}, {"section_bars": "16"}, {"section_bars": True},
                    {"section_bars": 16.0}):
            with self.assertRaises(ValueError, msg=str(bad)):
                build_song(bad)

    def test_cli_options_and_file_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["--key", "C", "--seed", "1", "--phrasing", "loop", "--section-bars", "16", "--out", tmp])
            names = [p.name for p in Path(tmp).glob("*.mid")]
            self.assertEqual(names, ["C_major_100bpm_4-4_basic_seed1_loop_16bars.mid"])
            sheet = (Path(tmp) / "C_major_100bpm_4-4_basic_seed1_loop_16bars.txt").read_text()
            self.assertIn("Phrasing: loop", sheet)
            self.assertIn("Verse 1 (16 bars)", sheet)


if __name__ == "__main__":
    unittest.main()
