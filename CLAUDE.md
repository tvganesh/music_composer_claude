# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Melodic Chordal Sequencer: generates a chord sequence and a melody for a whole song (Intro → Verse 1 → Chorus → Verse 2 → Ending by default) and writes a MIDI file (Melody, Chords) for Logic Pro. An optional mood (happy, sad, angry, eerie, fleeting, mystery) reshapes chords, melody and groove. Optional Bass and Drums tracks are *guide* parts only: the user replaces them with Logic's Session Players. An optional Riff track adds a 2-bar guitar riff.

**Pure Python 3 standard library, with no third-party dependencies** (it must run on the Python that ships with macOS). The MIDI writer, HTTP server and in-browser synth are all hand-written. Don't add packages.

## Commands

```bash
python3 -m music_composer.ui                    # web app at http://127.0.0.1:8765 (tries the next 19 ports if busy)
python3 -m music_composer.ui --port 9000 --no-browser
python3 -m music_composer --key D --scale minor --tempo 92 --time 6/8 --level advanced --seed 7   # CLI → output/*.mid/.txt/.json
python3 -m music_composer --key A --mood eerie --bass --drums

python3 -m unittest discover -s tests -t .                                      # all tests
python3 -m unittest tests.test_song                                             # one file
python3 -m unittest tests.test_song.SongTests.test_same_seed_same_song          # one test
```

There is no build step, linter config or packaging.

## Architecture

The pipeline is driven by `arranger.compose()`, which the CLI (`cli.py`) and the web server (`ui.py`) both call:

1. **`progressions.py`**: `PROGRESSIONS[level][mode][section]` lists Roman-numeral strings (major and minor). Modes have their own `MODE_PROGRESSIONS[mode][tier][section]` (tier `basic` or `rich`), `MODE_SUBSTITUTIONS` and `MODE_CADENCE` (the chord answers come home from: IV, bII, II, bVII), and every chord in them must be diatonic to the mode (`tests/test_modes.py`). In a mode, `compose()` uses the mode's library and a mood shapes only melody, groove and loudness, unless the mood has its own progressions for that mode (Fleeting has `dorian`, Mystery has `lydian`). A chord lasts one bar unless it has a `:bars` suffix (`"IV V I:2"`, `"V:0.5"`). `SUBSTITUTIONS` (diatonic, per level) and `MODAL_SUBSTITUTIONS` (modal interchange, Intermediate and Advanced only) drive the one-chord change in Verse 2's second half.
2. **`theory.py`**: `parse_roman(token, key)` turns a numeral into a correctly spelled `Chord`. Keys can be `major`, `minor` or a mode (`dorian`, `phrygian`, `lydian`, `mixolydian`; `ionian`/`aeolian` are aliases). Numerals are counted against `key.numeral_scale`, the parallel major or minor (`FAMILY`), so A Phrygian's Bb is `bII`; the melody uses `key.scale`, the mode's own notes. It handles accidentals (`bVI`, `#i°7`), qualities (`maj7`, `ø7`, `sus4`, `add9`, `6` …) and secondary dominants (`V7/vi`). Any new chord token used in a progression has to parse here in every key; `test_every_progression_chord_builds_in_every_key` checks this.
3. **`arranger.py`** lays out `Section`s of `ChordSlot`s in time, where **all times are in quarter notes** from the start of the song. With `phrasing="answer"` (default) verses and choruses alternate 4-bar questions (the progression as written) and answers (`progressions.answer_phrase`: same first two bars, then the home chord in bar 4); `section_bars` is 8 or 16. `phrasing="loop"` repeats the progression with `fill_bars`, as before. It then renders the Chords track in one of three styles (`chords`, `block`, `arpeggio`) using `voicing.py`, and the Melody track using `melody.py`.
4. **`melody.py`** builds each section from 2-bar units with phrase plans out of rhythm cells from `rhythm.py`: verse `A B | A B′` and chorus `H C | H C′` with answer phrasing (the last unit lands on the tonic), `A A′ B A′` and `H H′ C H′` with loop phrasing. Pitch rules: chord tones on strong beats and long notes, and stepwise motion otherwise. The scale is adjusted per chord (`chord_scale`), so borrowed or chromatic chords get the right accidentals.
5. **Moods** (`moods.py`): mood `none` means the level's own library and `DEFAULT_STYLE`. Any other mood replaces the progressions (tier `basic` for the Basic level, `rich` for Intermediate and Advanced) and the Verse 2 substitutions (no modal interchange). It also supplies a `MelodyStyle` (`melody.py`), a chord velocity offset, bass and drum style names, and a suggested scale, tempo and (optionally) `time` and `form`. Every verse progression must have a valid substitution; `tests/test_moods.py` checks this. Fleeting (`tests/test_fleeting.py`) is the one mood whose song doesn't end on the tonic: its endings stop on a chord that contains the tonic, and `MelodyStyle(open_end=True)` keeps the last melody note off it. Its Verse 2 substitutions never touch the chord that leads home, because swapping it reshapes the answer's bar 3 (the same rule holds for Mystery). Mystery (`tests/test_mystery.py`) has `reharmonize: True`: after the melody is generated, `arranger.reharmonize()` copies the Chorus melody into Chorus 2 note for note and swaps Chorus 2's chords for ones from the mood's `reharm_pool` that `fits()` the notes (strong or long notes are chord tones, every note is in `chord_scale`), keeping the tonic that ends each 4-bar phrase and choosing a phrase's first two bars once so answers still start like questions. Its chorus chords are deliberately chromatic (III, bVI, bVII), so `test_modes`' diatonic rule doesn't apply to it. `maj7#11` is a chord quality (interval 18 = the #11).
6. **Guide tracks and riff** (`groove.py`): `bass_part`, `drum_part` and `riff_part` work from the same sections and slots. Bass is on channel 3, Drums on channel 10 (index 9, GM drum notes, no program change) and Riff on channel 4 (index 3, GM guitar from the mood's `riff_program`). The riff plays in the intro, verses and ending (`RIFF_SECTIONS`), with notes counted in scale steps from each chord's root via `chord_scale`. The `power` chord style (`_power_part` in `arranger.py`) uses root, fifth and octave from E2, with a rhythm per section kind.
7. **Output**: `midi_export.py` writes format 1 MIDI at 480 PPQ (conductor track with tempo, time signature, key and section markers). `sheet.py` writes the chord sheet, JSON and file stem.

### Determinism (important invariant)

The same seed and options must always give the same song, and the tests check this. `compose()` deliberately uses **separate random streams**:
- the main `rng` picks the progressions and always draws the diatonic Verse 2 substitution, even when a modal substitution replaces it, so that later draws don't shift;
- `modal_rng` (seeded `f"modal-{seed}"`) is used only for modal interchange, so adding it didn't change existing songs;
- `melody_rng` and `chords_rng` are split off so that changing the chord style never changes the melody.
- Bass, Drums and Riff use string-seeded streams (`f"bass-{seed}"`, `f"drums-{seed}"`, `f"riff-{seed}"`), so turning them on never changes the melody or the chords. Mystery's Chorus 2 chords come from `f"reharm-{seed}"`, drawn after the melody. The `power` chord style draws only from `chords_rng`.
- `MelodyStyle()` defaults reproduce the original draws exactly. When changing `melody.py`, check that a song with no mood still matches the earlier version byte for byte.
- `phrasing="loop"` reproduces every song made before question-and-answer phrasing existed, byte for byte (melody, chords, bass and drums). Answer phrasing adds no draws to the main `rng`; its extra melody draws (the varied motifs for 16-bar sections) happen only when `phrasing == "answer"`. Keep it that way: songs users have already recorded rely on `loop`.
- Modes only change songs whose key is a mode: major and minor keep their libraries, numerals and draws, so they stay byte for byte the same.

When adding randomness, give it its own stream or append draws after the existing ones. Don't insert draws into an existing stream.

### Web app and deployment

- `ui.py` is a stdlib `BaseHTTPRequestHandler`. Endpoints: `GET /api/options` (the `OPTIONS` dict that populates the UI), `POST /api/compose` (JSON song payload for the piano roll and chord sheet), `POST /api/midi` (the `.mid` file). `build_song()` validates the UI parameters and raises `ValueError`, which becomes an HTTP 400.
- Static files are served only if they're listed in `STATIC_FILES` in `ui.py`. A new file in `static/` must be added there too.
- `static/app.js` is plain JS with no build step. It handles settings, piano roll, chord sheet and a Web Audio preview synth.
- **Vercel**: `api/index.py` subclasses `ui.Handler` as `handler`, and `vercel.json` rewrites every path except `/_vercel/*` to it. Local and deployed behaviour therefore come from the same code. `.vercelignore` excludes `output/` and `tests/`. Vercel Analytics is loaded in `index.html` only when the host isn't localhost.

### Option lists live in several places

Scales (`SCALES`, `MODES` in `theory.py`, with labels and hints in `progressions.SCALE_INFO`), levels, chord styles, section kinds, the default form and moods are defined in `arranger.py`, `progressions.py` and `moods.py`. They are re-exposed by `cli.py` (argparse choices; `--level` choices are hardcoded) and by `ui.py`'s `OPTIONS` (which also hardcodes the keys, time signatures, chord style labels and the phrasing labels and hints). Phrasing (`PHRASINGS`) and section length (`SECTION_LENGTHS`) live in `arranger.py`; the web app reads them from `OPTIONS` and accepts them in links as `phrasing=` and `bars=` (and the riff as `riff=1`). A mood's `form` is applied by the CLI when `--form` is omitted, by `build_song()` when the payload has no `form`, and by `app.js` on the mood button and in links without `form=`. Adding a new option means updating all of these. `STYLE_ALIASES` keeps the old `block-no-root` name working as `chords`. The front end (`app.js`) has its own lists too: `TRACKS` and the `track<Name>` checkboxes in `index.html`, and the drum synth and `DRUM_LANE`, which are keyed by GM note number. A new drum note or track needs changes there as well.

## Repo notes

- `output/` holds committed example outputs generated by the CLI. `output/*.logicx/` and `output/video/` are gitignored.
- `README.md` is the user-facing documentation (levels, chord styles, Logic Pro workflow). Update it when user-visible behaviour changes.
