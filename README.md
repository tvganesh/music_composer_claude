# Melodic Chordal Sequencer

Generates a **chord sequence and a melody** for a whole song and writes them as a MIDI file
for Logic Pro. You choose the key, scale (major, minor or a **mode**: Dorian, Phrygian, Lydian,
Mixolydian), tempo, time signature, level and, if you like, a **mood** (happy, sad, angry, eerie, fleeting, mystery). The song form is Intro → Verse 1 → Chorus → Verse 2 → Ending
(Mystery adds Chorus 2).

You can also add **Bass and Drums guide tracks** to hear the groove while you write. They're
meant to be replaced: delete them in Logic and let the Session Players play bass and drums
from your chords. A **Riff** track adds a short guitar riff that follows the chords.

The only requirement is Python 3 (the version built into macOS works). There are no other dependencies.

## The app (recommended)

```bash
python3 -m music_composer.ui
```

This opens the composer in your browser at http://127.0.0.1:8765. Press **Ctrl+C** in the terminal to stop it.

- **Settings** (left): mood, key, scale, tempo, time signature, level, chord style, extra tracks,
  phrasing, verse and chorus length, song form and seed. Every change regenerates the song instantly. Picking a mood also sets its
  suggested scale and tempo (and, for Fleeting, 6/8 time; for Mystery, a form with Chorus 2), which you can then change.
- **Play** previews the song in the browser:
  - **Space** plays or pauses.
  - **Stop** (■, or **Esc**) returns to where you pressed Play. Press it again to go back to bar 1.
  - **Home** goes back to the start.
  - Click the piano roll or any bar in the chord sheet to jump there.
  - Turn on **Loop section** to repeat the part you're working on.
  - Mute a track (Melody, Chords, Bass, Drums, Riff) with its checkbox.
- **New song** rolls a fresh seed. Typing a seed brings back a song you liked.
- **Download MIDI** saves the `.mid` file for Logic Pro.

The browser preview uses a simple built-in synth (with a rough distorted guitar for Power chords and the
Riff). It's for judging the notes; the real sound comes from Logic.

### Online (Vercel)

The same app can run on Vercel. `api/index.py` reuses the local server's request handler, and
`vercel.json` sends every request to it.

1. On [vercel.com](https://vercel.com), choose **Add New › Project** and import this GitHub repository.
2. Leave the framework preset as **Other**, with no build command, and click **Deploy**.

Every push to `main` then redeploys automatically.

**Analytics:** in the project on Vercel, open **Analytics** and click **Enable**. The page
already loads Vercel's analytics script, but only on the deployed site, not when it runs locally.

### Levels

| Level | Chords you get | Example (C major / A minor) |
|---|---|---|
| **Basic** | Triads from the key; the major V in minor keys | C Am F G · Am F C G |
| **Intermediate** | Seventh chords, ii–V–I, sus chords, and modal colour: borrowed iv and ♭VII in major, the Dorian IV in minor | Cmaj7 Am7 Dm7 G7 · Fmaj7 **Fm** Cmaj7 · Fmaj7 Cmaj7 **B♭** F · Am7 **D** Fmaj7 E7 |
| **Advanced** | Modal interchange (♭VI, ♭VII, iv6), secondary dominants (V7/vi, V7/ii, V7/iv), diminished passing chords, 9ths and add9, the Neapolitan ♭II, the minor line cliché and the Picardy third | Cmaj7 **E7** Am7 Dm7 G7 · Cmaj7 **C♯dim7** Dm7 G7 · **A♭maj7 B♭** Cmaj9 · Am Am(maj7) Am7 Am6 · Am7 Dm7 **B♭** E7 · Dm6 E7 **A** |

The melody follows every chord, including borrowed and chromatic ones. Over E7 in A minor it
uses G♯, and over Fm in C major it uses A♭.

**Verse 2** repeats the verse, then changes one chord in its second half so it sounds familiar
but new:

- **Basic:** a close relative from the same key (Am → Em).
- **Intermediate and Advanced:** **modal interchange**, a chord borrowed from the parallel key with the same job.

| Key | Borrowed swaps (examples in C major / D minor) |
|---|---|
| Major, from the parallel minor | Am7 → A♭maj7 or Fm7 · Dm7 → Dm7♭5 · Em7 → E♭maj7 · Fmaj7 → Fm7 |
| Minor, from Dorian, harmonic minor and Phrygian | Gm7 → G7 · Em7♭5 → Em7 · Am7 → A7 · B♭maj7 → E♭maj7 |

The melody keeps its rhythm and shape. Only the notes over the borrowed chord, and the few
that follow on from them, change (E → E♭ over A♭maj7, for example). Everything after Verse 2
stays the same.

### Scales and modes

Besides **Major** (Ionian) and **Minor** (Aeolian) you can pick one of four modes. Each has one
note that sets it apart, and a chord built on that note that gives it its sound:

| Scale | Notes (in A or C) | Signature | Sounds | Phrases come home from |
|---|---|---|---|---|
| **Dorian** | A B C D E **F♯** G: minor with a raised 6th | i → **IV** (Am → D) | wistful, hopeful sadness | IV (D → Am) |
| **Phrygian** | A **B♭** C D E F G: minor with a flat 2nd | i → **♭II** (Am → B♭) | dark, Spanish, menacing | ♭II (B♭ → Am) |
| **Lydian** | C D E **F♯** G A B: major with a raised 4th | I → **II** (C → D) | dreamy, floating, wonder | II (D → C) |
| **Mixolydian** | C D E F G A **B♭**: major with a flat 7th | I → **♭VII** (C → B♭) | earthy, rock and folk | ♭VII (B♭ → C) |

In a mode every chord and every melody note belongs to the mode, and there is no V → I cadence
(that would pull the song back to plain major or minor). Question-and-answer phrases come home
from the mode's signature chord instead. Chords are named the way musicians name modal chords,
against the parallel minor (Dorian, Phrygian) or major (Lydian, Mixolydian): in A Phrygian, B♭ is
**♭II**. Basic uses triads; Intermediate and Advanced share the mode's richer chords (sevenths,
9ths, add9). With a mood, the chords come from the mode, and the mood shapes the melody, the
groove and the loudness (Angry in Phrygian, for example). The exceptions are Fleeting in Dorian
and Mystery in Lydian: they have their own chords for those modes. The MIDI file's key signature is the
parallel major or minor key (A Dorian is written as A minor), so Logic shows the right home note.

Picking a mood keeps a mode of the kind it suggests: Sad, Angry and Eerie suggest minor and keep
Dorian or Phrygian; Happy suggests major and keeps Lydian or Mixolydian. Fleeting always picks
Dorian, and Mystery always picks Lydian. Locrian isn't offered:
its home chord is diminished, so a song in it never settles.

Major and minor songs are exactly as before.

### Moods

A mood changes the chords, the melody and the guide tracks together. **None** is the original
generator; every seed still gives the same song as before.

| Mood | Suggested | Chords | Melody | Bass / Drums |
|---|---|---|---|---|
| **Happy** | major, 120 BPM | Bright major chords, add9 and maj7 colour; in minor keys the Dorian IV and a major final chord | Rising, bouncy, some leaps, detached notes | A note on every beat (root, fifth, octave) stepping into the next chord · pop beat with a pushed kick, claps and open hats in the chorus |
| **Sad** | minor, 72 BPM | vi-centred major, borrowed iv and iv6; in minor, iiø7–V7 and a quick line cliché (Am9 Am(maj7) Am7 Dm6 E7sus4) | Falling, stepwise, sparse, long and soft | Long roots and fifths walking down into the next chord · half-time: kick on 1, cross-stick (verse) or snare (chorus) on 3 |
| **Angry** | minor, 140 BPM | Phrygian ♭II (B♭ in A minor), ♭VI–♭VII–I, dominant 7ths; no major 7ths, which blur under distortion | Riff-like: repeated notes, leaps, short and loud | Driving eighth-note roots · kick on every beat (every eighth in the chorus), loud snare, tom fills |
| **Eerie** | minor, 64 BPM | Chromatic mediants (Am → Fm), augmented and minor-major chords, diminished 7ths | Thin, high, very sparse, quiet | Tonic pedal under the intro and verses · ritual pulse: floor tom, kick, pedal hi-hat, low toms and ride bell |
| **Fleeting** | Dorian, 72 BPM, 6/8 | Hovering sus, add9 and maj7 chords, with suspensions that resolve inside the bar (Dsus4 → D); deceptive moves (V → vi, V → VI, in Dorian IV → III); the song ends on a chord that isn't home (IV, vi, Vsus4) | A chorus that climbs, then falls away; mostly stepwise and legato; the last note isn't the home note | One long bass note per chord (lifting to the octave in the chorus) · brushes: soft ride and kick, cross-stick |
| **Mystery** | Lydian, 80 BPM, 4/4, with Chorus 2 | The Lydian II (C → D), maj7♯11 (C E G B F♯), and major chords a major third apart (C → E → A♭); **Chorus 2 keeps the chorus melody note for note over new chords** | Rising, wide leaps (4ths and 5ths), long notes, quiet | Tonic pedal under the intro and verses · orbit: soft ride, floor-tom pulse, low tom in the chorus, rising tom rolls |

Moods use their own chord library, so the **Level** only chooses between triads (Basic) and
sevenths and colour chords (Intermediate and Advanced). Verse 2 still changes one chord.

**Fleeting** is about impermanence. Its phrases reach for home and slip sideways first: the
question goes V → vi (G → Am in C), and only the answer comes home (G → C). Every verse and
chorus still lands, but the song itself doesn't: it stops on a chord that holds the home note
without being home, and the melody stops on another note. In Dorian it ends on IV, the chord
every phrase came home from, often left suspended (Dsus4). It sounds best with the **Arpeggio** chord style.

**Mystery** is about wonder at a vast open question. Lydian's raised 4th makes it float. The
chorus jumps between major chords a major third apart (C → E → A♭ → C), each one like another
world that shares a note with the last. Its signature is **reharmonization**: Chorus 2 brings back
the chorus melody note for note, and the app finds new chords that hold those exact notes, so you
hear the same moment in a different light ("the chorus melody over new chords" on the chord
sheet). The chord that ends each phrase stays home. A chord is kept only when no other chord
fits the melody without a clash. Picking Mystery turns on Chorus 2 in the song form; without
a first Chorus, Chorus 2 is a chorus of its own.

### Phrasing: question and answer

Each verse and chorus is built from 4-bar phrases that work like a question and its answer:

- The **question** (bars 1–4) plays the progression and ends open, usually on the V chord.
- The **answer** (bars 5–8) starts the same way, squeezes the next chords into bar 7, and lands
  on the home chord in bar 8. The melody does the same: same opening, then it ends on the tonic.

```
Question   | C     | Am    | F     | G       |      ends open
Answer     | C     | Am    | F  G  | C       |      comes home
```

**Verse and chorus length** can be **8 bars** (one question and answer) or **16 bars** (two).
In a 16-bar section the first answer lands softly (the melody ends on the 3rd or 5th), the
second question climbs a little higher, and only the last answer lands fully on the tonic.
16 bars suits faster tempos; at 140 BPM an 8-bar verse is over in 14 seconds.

**Loop** is how songs were made before this was added: each 4-bar progression simply repeats,
so a section never comes home until the Ending. Choose Loop to get back a song you made earlier
from its seed; it gives exactly the same notes as before.

### Guide tracks: Bass and Drums

Turn on **Bass** and/or **Drums** under *Guide tracks*. They follow the song's chords and
sections: a lighter intro, a fuller chorus, a fill in the last bar of each section, a crash
where the next one starts, and one hit on the final chord. Their style comes from the mood
(see the table above; with no mood you get root–fifth bass and a straight rock beat).

Adding or removing them never changes the melody or the chords.

### Riff

Turn on **Riff** under *Extra tracks* for a 2-bar guitar riff in the Intro, the verses and
the Ending (the chorus drops it, so the chorus stands out). Each bar chugs on the chord's
root and ends with a short figure, such as the third and fourth or a drop to the seventh;
the second bar answers the first with a different figure. The riff follows the chords,
counting its notes in scale steps from each chord's root, so it moves with the harmony the
way a guitarist's hand moves up the neck. It sits in the guitar's low register (from E2).

The Riff track is on MIDI channel 4 with a General MIDI guitar for the mood (distortion guitar
for Angry, overdriven for None and Eerie, clean for Happy, Sad and Mystery, nylon-string for Fleeting). In Logic, put an amp on
it, for example a guitar instrument into **Amp Designer**. Adding the riff never changes the
other tracks.

### Chord styles

| Style | What's in the Chords track | Use it when |
|---|---|---|
| **Chords only** (default) | Held chords in root position (A C E, E G♯ B D), steady velocity, nothing else | Almost always: Logic's Arpeggiator, the Chord track and Session Players all read these directly |
| **With bass** | A voice-led chord plus a low root note in the left hand | You want a fuller piano part to play as it is |
| **Arpeggio** | The low root plus the chord broken into eighth notes, written into the MIDI | You want a simple arpeggio without any Logic setup |
| **Power chords** | Root, fifth and octave (no third) from E2, in rock rhythm: ringing hits in the intro, palm-muted eighth-note chugs in the verses, open eighths in the chorus | Rock and the Angry mood: put a distorted guitar or amp on the Chords track |

Changing the chord style never changes the melody.

For Logic's own arpeggio styles, use **Chords only** and put Logic's Arpeggiator on the track
(step 4 under *In Logic Pro*). With Bass, the low root note would be arpeggiated along with the
chord. The built-in Arpeggio style is one fixed pattern.

## Command line

```bash
python3 -m music_composer --key C --scale major --tempo 100 --time 4/4 --level basic
python3 -m music_composer --key D --scale minor --tempo 92 --time 6/8 --seed 7
python3 -m music_composer --key A --scale dorian --tempo 72 --time 6/8 --level intermediate
python3 -m music_composer --key Bb --time 3/4 --form intro,verse,chorus,verse2,chorus2,ending
python3 -m music_composer --key A --mood eerie --bass --drums
python3 -m music_composer --key E --mood angry --chord-style power --riff --bass --drums
python3 -m music_composer --key A --mood fleeting --chord-style arpeggio --bass --drums
python3 -m music_composer --key C --mood mystery --chord-style arpeggio --bass --drums
python3 -m music_composer --help
```

| Option | Meaning |
|---|---|
| `--key` | Tonic: C, F#, Bb … |
| `--scale` | `major`, `minor`, `dorian`, `phrygian`, `lydian` or `mixolydian` (`ionian` and `aeolian` also work). Minor uses natural minor plus a major V chord (with the leading tone) at cadences; the modes never use V → I. |
| `--tempo` | BPM (30–300) |
| `--time` | `4/4`, `3/4` and `6/8` have hand-picked melody rhythms. Others (5/4, 12/8 …) use rhythms built from their beats. Default: the mood's suggested time (6/8 for Fleeting), otherwise 4/4. |
| `--level` | `basic`, `intermediate` or `advanced`; see Levels above |
| `--seed` | Same seed and options give the same song. Every run prints the seed it used. |
| `--form` | Comma-separated list of sections: `intro, verse, chorus, verse2, chorus2, ending`. Default: the mood's suggested form (all six for Mystery), otherwise `intro,verse,chorus,verse2,ending`. |
| `--chord-style` | `chords` (default; Chords only), `block` (With bass), `arpeggio` or `power` (Power chords). The older name `block-no-root` still works and means `chords`. |
| `--mood` | `none` (default), `happy`, `sad`, `angry`, `eerie`, `fleeting` or `mystery`. Without `--scale`, `--tempo`, `--time` or `--form`, the mood's suggested ones are used. |
| `--phrasing` | `answer` (default): 4-bar questions and answers that land on the home chord. `loop`: repeat each progression, as before; use it to reproduce an older song from its seed. |
| `--section-bars` | `8` (default) or `16` bars per verse and chorus |
| `--bass`, `--drums` | Add the Bass and/or Drums guide track |
| `--riff` | Add the Riff track |
| `--out` | Output folder (default `./output`) |

Each run writes three files to the output folder:

- `.mid` containing:
  - a conductor track with tempo, time signature, key signature and section markers
  - **Melody** (channel 1)
  - **Chords** (channel 2): one chord per change, in the chosen style (see Chord styles above)
  - **Bass** (channel 3), if `--bass`
  - **Drums** (channel 10, General MIDI drum map), if `--drums`
  - **Riff** (channel 4), if `--riff`
- `.txt`: a chord sheet with chord symbols and Roman numerals, bar by bar
- `.json`: the same structure in machine-readable form

## How the melody is written

Each section is made of 2-bar phrases. With question-and-answer phrasing (the default):

| Section | Phrase plan |
|---|---|
| Intro | A sparse preview of the chorus hook's shape, ending open |
| Verse | **A B ‖ A B′**. The question (A B) ends on an open note; the answer starts with the same A and B′ lands on the tonic. |
| Chorus | **H C ‖ H C′**. H is the hook: higher, busier, often repeating its rhythm. It opens both halves. |
| Verse 2 | The verse phrases with small ornaments, over the Verse 2 chords (one borrowed chord at Intermediate and Advanced) |
| Chorus 2 | The chorus again, unchanged, so the hook sticks |
| Ending | The hook, then a cadence that lands on the tonic and rings out |

With **Loop** phrasing the verse is **A A′ B A′** and the chorus **H H′ C H′**, as before.

Pitch rules:

- Strong beats and long notes are chord tones.
- In-between notes move by scale step. A non-chord tone is always left by step.
- After a leap, the line steps back the other way.
- Phrase endings land on stable notes: an open chord tone after a question, the tonic at the end
  of an answer.
- The scale follows each chord, so you get G♯ rather than G over E major in A minor.

## In Logic Pro (11 or later)

1. **File › Open…** and choose the `.mid` file. You get the **Melody** and **Chords** tracks, plus
   the tempo, time signature and section markers.
2. Pick instruments in the Library, for example a piano or pad for Chords and a lead, strings or
   flute for Melody. If you added guide tracks, give Bass a bass instrument and Drums a
   **Drum Kit Designer** kit (it reads the General MIDI drum notes). For a rock sound, put
   Power chords and the Riff on electric guitars through **Amp Designer** (a high-gain amp
   for Angry).
3. **Give the Session Players the chords.** Show the Chord track
   (**Track › Global Tracks › Chord**), then drag the **Chords** region onto it. Logic detects
   the chords from the region. With Chords only or With bass, the root is the lowest note, so
   Logic reads them as the right chords. You can also type the chords in from the `.txt` chord sheet.
4. **Arpeggiate the chords with Logic** (optional). Use a file made with the **Chords only** style.
   On the Chords track's channel strip, click the **MIDI FX** slot (above the instrument slot)
   and choose **Arpeggiator**. It now arpeggiates the chords in the region on playback, so you
   don't need to play anything live. Choose a preset or set the style yourself:
   - note order: up, down, up/down, outside-in, random, as played
   - rate (1/8, 1/16, triplets)
   - octave range
   - gate and swing
   - Latch mode

   The Play Surface's arpeggiator only acts on notes you play live, not on a region. Files made
   with the With bass style also arpeggiate the low root note, which breaks up the pattern;
   Chords only avoids that.
5. **Add bass and drums:** **Track › New Track › Session Player**. Choose Bass Player and
   Drummer (and Keyboard Player if you want comping). They follow the Chord track automatically.
   Choose a style per section using the markers.
6. You can then mute the Chords track if the Keyboard Player covers it. Delete (or mute) the
   Bass and Drums guide tracks once the Session Players are in.
7. Mix and master:
   - Channel EQ and compression per track, plus shared reverb and delay sends
   - Mastering Assistant on the Stereo Out, aiming for about −14 LUFS integrated and −1 dBTP true peak

## Code layout

| Module | Role |
|---|---|
| `theory.py` | Keys, scales and modes, and correct note spelling. Builds chords from Roman numerals (`I`, `vi`, `V7`, `bVI`, `V7/vi`, `#iv°7`, `Isus4`, `Imaj7#11` …). |
| `progressions.py` | Progression library by level, major/minor and section, and by mode (Dorian, Phrygian, Lydian, Mixolydian), the Verse 2 substitution rules (diatonic and modal interchange), and the answer phrase built from a progression |
| `moods.py` | Moods: each mood's progressions and Verse 2 substitutions, melody style, chord loudness, bass and drum styles, and suggested scale, tempo, time and form; Mystery's pool of Chorus 2 chords |
| `groove.py` | Bass and Drums guide tracks, and the Riff |
| `voicing.py` | Picks the close-position voicing that moves least from the previous chord, and adds the left-hand root. 9th chords leave the root to the left hand (Am9 → A + C E G B). |
| `rhythm.py` | Time signatures and the melody rhythm cells (sparse, medium, busy, cadence) |
| `melody.py` | Motifs, contours, phrase plans and cadences, shaped by a `MelodyStyle` |
| `arranger.py` | Song form, timing, the Chords part (including power chords) and Chorus 2's reharmonization |
| `midi_export.py` | MIDI file writer (format 1, 480 PPQ) |
| `sheet.py` | Chord sheet and JSON output |
| `ui.py`, `static/` | Local web app: HTTP server, page, piano roll and preview synth |

Run the tests with:

```bash
python3 -m unittest discover -s tests -t .
```

## Roadmap

1. ✅ Theory core, Basic level, MIDI export
2. ✅ Melody generator
3. ✅ Intermediate level: sevenths, ii–V–I, sus chords, borrowed iv and ♭VII
4. ✅ Advanced level: modal interchange, secondary dominants, diminished passing chords, Neapolitan, Picardy third
5. ✅ Web UI with preview playback
6. ✅ Moods, and Bass and Drums guide tracks
7. ✅ Question-and-answer phrasing; 8- or 16-bar verses and choruses
8. ✅ Power chords and a Riff track
9. ✅ Modes: Dorian, Phrygian, Lydian, Mixolydian
10. ✅ A "Fleeting" mood (impermanence: Dorian, deceptive cadences, an unresolved ending)
11. ✅ A "Mystery" mood (wonder: Lydian, chromatic mediants, a reharmonized Chorus 2)
12. A chorus that contrasts with the verse: its own rhythm, range, chords and accompaniment
13. Polish: more melody rhythms and an optional bridge
