# Melodic Chordal Sequencer: Design Notes

This document explains how the app writes a song: the chords, the melody, the three levels,
the moods (including Fleeting and Mystery), the modes, and the extra tracks. It covers both **what** the app does and **why**,
in musical terms. Every chord chart shown here is real output from the app.

You don't need to read the code to follow it. The last section says where each idea lives in
the code, for when you want to look.

---

## Contents

1. [The big picture](#1-the-big-picture)
2. [A few music terms used here](#2-a-few-music-terms-used-here)
3. [The song form](#3-the-song-form)
4. [The three levels](#4-the-three-levels)
5. [Verse 2: familiar but new](#5-verse-2-familiar-but-new)
6. [Phrasing: question and answer](#6-phrasing-question-and-answer)
7. [How the melody is written](#7-how-the-melody-is-written)
8. [Chord styles](#8-chord-styles)
9. [Moods](#9-moods)
10. [Modes](#10-modes)
11. [Bass, Drums and Riff](#11-bass-drums-and-riff)
12. [Seeds: why your songs never change](#12-seeds-why-your-songs-never-change)
13. [What comes out, and Logic Pro](#13-what-comes-out-and-logic-pro)
14. [History: what was built, in order](#14-history-what-was-built-in-order)
15. [What's next](#15-whats-next)
16. [Where things live in the code](#16-where-things-live-in-the-code)

---

## 1. The big picture

You choose a key, a scale, a tempo, a time signature, a level and, if you like, a mood. The
app then writes a whole song and saves it as a MIDI file for Logic Pro.

It works in five steps, always in this order:

```
 1. Pick chord progressions    from a library chosen by level, scale and mood
 2. Lay them out in time       sections, phrases, bars (question and answer)
 3. Write the Chords track     in the chosen style: held, with bass, arpeggio or power
 4. Write the Melody           motifs that follow the chords
 5. Add optional tracks        Bass, Drums (guides) and Riff
                     ↓
              MIDI file + chord sheet
```

Two promises hold everywhere:

- **Same settings and seed, same song.** A song you liked can always be brought back from its
  seed (section 12).
- **Adding a feature never changes old songs.** Your recorded songs (Flight of Fancy, the eerie
  song, Beneath the Sky) still come out exactly as before, note for note.

The app is plain Python with no add-ons, so it runs on the Python that comes with macOS.

---

## 2. A few music terms used here

**Roman numerals.** Chords are written as numbers counted up the scale, so the same
progression works in any key:

| Numeral | In C major | In A minor | Meaning |
|---|---|---|---|
| I / i | C | Am | the home chord (tonic) |
| ii | Dm | Bdim | 2nd degree |
| IV / iv | F | Dm | 4th degree |
| V | G | E (borrowed, see below) | 5th degree, the "dominant" |
| vi / VI | Am | F | 6th degree |

Upper case means a major chord and lower case a minor one. A **♭** or **♯** in front moves the
root: in C major, **♭VII** is B♭ and **♭VI** is A♭.

**Chord extras:**

| Symbol | Notes (on C) | Sound |
|---|---|---|
| maj7 | C E G B | soft, lush |
| 7 | C E G B♭ | bluesy, wants to move |
| m7 | C E♭ G B♭ | mellow minor |
| sus4 / sus2 | C F G / C D G | open, undecided |
| add9 | C E G D | bright, shimmering |
| ø7 (m7♭5) | C E♭ G♭ B♭ | tense, sad |
| dim7 (°7) | C E♭ G♭ A | very tense, a "passing" chord |
| + (aug) | C E G♯ | strange, unresolved |

**Cadence.** The chords that end a phrase. **V → I** (G → C) is the strongest way to say
"we're home".

**Minor keys borrow their V.** A minor's own 5th chord is Em (E G B). Songs usually raise the
G to G♯ to get **E major** (E G♯ B), because G♯ pulls strongly up to A. That's why minor
progressions here use upper-case **V**.

**Modal interchange (borrowing).** Taking a chord from the parallel key, the major or minor key
on the same home note. In C major, borrowing from C minor gives Fm, A♭ and B♭. It's an easy way
to add colour.

**Secondary dominant.** A "V of" another chord. **V7/vi** in C is E7, the chord that leads to Am.

**Chromatic mediant.** A chord whose root is a 3rd away and from outside the key, such as C → E
or C → A♭. The two chords share a note, so the jump sounds magical rather than wrong.

**Pedal.** A bass note held while the chords above it change.

**Reharmonization.** Keeping a melody and putting different chords under it. A note sounds
different depending on the chord: G is the solid 5th of C, the warm 3rd of E♭, the dreamy 7th
of A♭maj7.

---

## 3. The song form

The default form is **Intro → Verse 1 → Chorus → Verse 2 → Ending**. You can add **Chorus 2**
or reorder sections.

Each section gets its own chord progression from the library:

| Section | Its job | Chords |
|---|---|---|
| Intro | Sets the mood, 4 bars | intro progression, ends open |
| Verse | Tells the story, quieter, lower | verse progression |
| Chorus | The hook, louder, higher | chorus progression |
| Verse 2 | The verse again, with one chord changed (section 5) | verse progression, varied |
| Chorus 2 | The chorus again, unchanged, so the hook sticks | chorus progression |
| Ending | Comes home and rings out | ending progression, always ends on the home chord |

A chord normally lasts one bar. Some last longer or shorter: `I:2` is two bars, and `V:0.5` is
half a bar.

The melody also changes level by section: the chorus sits higher and louder than the verse,
and the intro is the softest.

---

## 4. The three levels

The level decides **how sophisticated the chords are**. Each level has its own library of
progressions for each section, separately for major and minor keys. A song picks one
progression per section at random, based on the seed.

### Basic: triads from the key

Only three-note chords from the key, plus the borrowed major V in minor keys.

- **Major:** I, ii, iii, IV, V, vi, the chords of nearly every pop song.
- **Minor:** i, iv, VI, III, VII and the major V.

Real output, **C major, Basic**:

```
Intro    Am  F   C   G
Verse    C   F   Am  G  | C   F   Am G  C
Chorus   Am  F   C   G  | Am  F   C  G  C
Ending   Am  F   G   C
```

Real output, **A minor, Basic**:

```
Verse    Am  Dm  G   C  | Am  Dm  G  E  Am
Ending   F   Dm  E   Am
```

### Intermediate: sevenths, ii–V–I and simple colour

- **Seventh chords** everywhere: Cmaj7, Am7, Dm7, G7. They sound warmer and more "grown up".
- **ii–V–I** (Dm7 → G7 → Cmaj7): the classic jazz and pop way home.
- **Sus chords** (G7sus4): a moment of suspense before the resolution.
- **Simple borrowing:**
  - in major, **iv** (Fm in C) and **♭VII** (B♭ in C), the "Mixolydian" rock colour;
  - in minor, the **Dorian IV** (D major in A minor), a ray of light.

Real output, **C major, Intermediate**:

```
Verse    Cmaj7  Em7  Fmaj7  G7sus4 | Cmaj7  Em7  Fmaj7 G7sus4  Cmaj7
Chorus   Dm7    G7   Cmaj7  Am7    | Dm7    G7   Cmaj7 G7      Cmaj7
Ending   Dm7    G7sus4   G7    Cmaj7 (2 bars)
```

### Advanced: the full toolbox

Everything from Intermediate, plus:

| Technique | Example in C major / A minor | What it does |
|---|---|---|
| Modal interchange | A♭maj7, B♭, Fm6 in C | darker, cinematic colour |
| Secondary dominants | E7 → Am, A7 → Dm | a strong pull towards the next chord |
| Diminished passing chords | C → **C♯dim7** → Dm | a chromatic step between two chords |
| 9ths and add9 | Cmaj9, Am9 | richer, more open sound |
| Neapolitan ♭II | **B♭** → E7 → Am | a dramatic, dark approach to V |
| Line cliché | Am → Am(maj7) → Am7 → Am6 | one note sinks by half steps inside a held chord |
| Picardy third | minor song ends on **A major** | a surprise of light at the very end |

Real output, **C major, Advanced**:

```
Verse    Cmaj7  C#dim7  Dm7  G7 | Cmaj7  C#dim7  Dm7 G7  Cmaj7
Chorus   Dm7    G7      Em7  A7 | Dm7    G7      Em7 G7  Cmaj7
Ending   D7     G7sus4  G7   Cmaj9 (2 bars)
```

Real output, **A minor, Advanced** (note the Picardy ending on A major):

```
Verse    Am7  A7  Dm7  E7 | Am7  A7  Dm7 E7  Am7
Ending   Bm7♭5  E7  A (2 bars)
```

### The melody follows every chord

Even a borrowed or chromatic chord gets the right melody notes. Over E7 in A minor the melody
uses G♯, not G. Over Fm in C major it uses A♭, not A. The app works out a **scale for each
chord** (the key's scale, adjusted to that chord's notes) and the melody uses it.

---

## 5. Verse 2: familiar but new

If Verse 2 repeated Verse 1 exactly, the song would feel like it was going round in circles.
If it were completely different, it would feel like a new song. So Verse 2 **keeps the verse
progression but changes one chord in its second half**.

The kind of change depends on the level:

- **Basic:** a close relative from the same key, a chord that shares notes with the original or
  does the same job (F → Dm, Am → Em).
- **Intermediate and Advanced:** **modal interchange**. The chord is replaced by its borrowed
  twin from the parallel key, with the same job:

| Key | Original → borrowed (in C major / D minor) |
|---|---|
| Major, borrowing from minor | Am7 → A♭maj7 or Fm7 · Dm7 → Dm7♭5 · Em7 → E♭maj7 · Fmaj7 → Fm7 |
| Minor, borrowing from Dorian, harmonic minor or Phrygian | Gm7 → G7 · Em7♭5 → Em7 · Am7 → A7 · B♭maj7 → E♭maj7 |

From the C major, Intermediate song above:

```
Verse 1  Cmaj7 Em7 Fmaj7 G7sus4 | Cmaj7 Em7 Fmaj7 G7sus4 Cmaj7
Verse 2  Cmaj7 Em7 Fmaj7 G7sus4 | Cmaj7 Em7 Fm7   G7sus4 Cmaj7
                                            ^^^ borrowed from C minor
```

The melody keeps its rhythm and shape. Only the notes over the changed chord, and the few that
follow, adjust (E becomes E♭ over Fm7, for example). Everything after Verse 2 stays the same.

---

## 6. Phrasing: question and answer

Good tunes are built from **phrases that ask and answer**, like a conversation. Think of
"Twinkle, twinkle, little star / How I wonder what you are": the first line hangs in the air,
and the second line brings it home.

### How the app does it

Every verse and chorus is made of 4-bar phrases:

- **The question** (bars 1–4) plays the progression as written and ends **open**, usually on V.
- **The answer** (bars 5–8) **starts the same way** (bars 1–2 repeat), squeezes the next two
  chords into bar 3 at half a bar each, and **lands on the home chord in bar 4**.

```
Question   | C     | F     | Am    | G       |    ends open
Answer     | C     | F     | Am  G | C       |    comes home
```

If the progression's last chord doesn't lead home well (vi, for example), the app puts V there
instead. If the progression already ends on the home chord, it answers itself.

The **melody** does the same: the same opening, then the answer ends on the home note.

### 8 or 16 bars

- **8 bars:** one question and one answer.
- **16 bars:** two pairs. The first answer lands **softly** (on the 3rd or 5th of the chord,
  not the home note), the second question **climbs a little higher**, and only the final answer
  lands fully on the home note. This builds a longer arc.

16 bars suits fast tempos. At 140 BPM an 8-bar verse is over in about 14 seconds.

### Loop phrasing

Before question and answer existed, each 4-bar progression just repeated, and a section never
came home until the Ending:

```
Loop:      C  F  Am  G | C  F  Am  G       (never lands)
```

**Loop** is kept as an option so that any song made before the change can be reproduced from
its seed, note for note.

---

## 7. How the melody is written

### Motifs and phrase plans

The melody is built from **2-bar units**. Each unit is a small **motif**: a rhythm (from a
library of one-bar rhythm "cells") and a **contour** (its up-and-down shape). Repeating and
varying motifs is what makes a tune memorable.

| Section | Plan | What the letters mean |
|---|---|---|
| Intro | I I′ | a sparse preview of the chorus hook, ending open |
| Verse | **A B ‖ A B′** | question A B; the answer repeats A, then B′ lands home |
| Chorus | **H C ‖ H C′** | H is the **hook**: higher, busier, often repeats its first bar |
| Verse 2 | as the verse, with small ornaments | over the Verse 2 chords |
| Chorus 2 | the chorus unchanged | repetition makes the hook stick |
| Ending | H, then a final cadence | lands on the home note and rings |

(With Loop phrasing the plans are A A′ B A′ and H H′ C H′, as before.)

### Rhythm cells

Cells are grouped by how busy they are:

- **sparse:** long notes (intros, quiet phrases)
- **medium:** verse-like
- **busy:** chorus hooks
- **cadence:** the last bar of a phrase, settling on a long note

4/4, 3/4 and 6/8 have hand-picked cells. Other time signatures (5/4, 12/8 and so on) get cells
built from their beats.

### Pitch rules

These are the classic rules of good melody writing:

1. **Strong beats and long notes are chord tones.** That keeps the tune and the chords agreeing.
2. **Other notes move by step** along the motif's contour.
3. **A note outside the chord always moves on by step.** That's how passing notes sound natural
   rather than wrong.
4. **After a leap, step back the other way.** A big jump up is followed by a step down.
5. **Phrase ends land on stable notes:** an open chord tone after a question, the home note at
   the end of an answer.
6. **The scale follows the chord:** G♯ over E7 in A minor (section 4).

---

## 8. Chord styles

The Chords track can be written four ways. **Changing the style never changes the melody.**

| Style | What's in the track | Best for |
|---|---|---|
| **Chords only** (default) | Held chords in root position | Almost always. Logic's Chord track, Arpeggiator and Session Players read them directly. |
| **With bass** | A smooth piano voicing plus a low root in the left hand | A fuller piano part to use as it is |
| **Arpeggio** | The low root plus the chord broken into eighth notes | A simple arpeggio with no Logic setup |
| **Power chords** | Root + fifth + octave, no third, from low E (E2) | Rock and the Angry mood, with a distorted guitar |

**Voice leading (With bass):** from all the ways to stack a chord, the app picks the one that
moves the least from the previous chord, so the right hand glides rather than jumps. 9th
chords leave the root to the left hand (Am9 → A below, C E G B above), as pianists do.

**Power chords** play a different rhythm in each section, like a rock guitarist would:

- **Intro:** big ringing hits on the beats
- **Verses:** palm-muted eighth-note chugs (tight, choppy)
- **Chorus and Ending:** open, ringing eighth notes
- **The final chord** is held to the end

A power chord has no third, so it is neither major nor minor. That's why it sounds so heavy and
clean under distortion.

---

## 9. Moods

### The idea

A **mood** is a preset that changes several things at once, so that they all agree:

| What the mood sets | Example (Sad) |
|---|---|
| Its own chord library (for major and minor) | minor colour, borrowed iv |
| Its own Verse 2 substitutions | relatives within that library |
| The melody's style | falling, stepwise, sparse, long, soft |
| How loud the chords are | quieter |
| The Bass and Drums style | walking bass, half-time drums |
| The Riff's guitar sound | clean guitar |
| A suggested scale and tempo | minor, 72 BPM |

**None** means no mood: the level's own library and the standard melody, exactly as the app
worked before moods existed.

With a mood, the **level** only chooses between two tiers of the mood's library:

- **Basic** → the mood's **triads**
- **Intermediate and Advanced** → the mood's **sevenths and colour chords**

### How a mood shapes the melody

Each mood adjusts the same melody engine with a few dials:

| Dial | What it means | Happy | Sad | Angry | Eerie | Fleeting | Mystery |
|---|---|---|---|---|---|---|---|
| Busyness | how many notes per bar | medium to busy | sparse | busy | very sparse | medium, sparse answers | sparse to medium |
| Shape | the line's direction | rising | falling | arch, riff-like | falling | chorus climbs, then falls | rising |
| Step sizes | repeated notes / steps / leaps | some leaps | mostly steps | many repeats and leaps | mostly steps | mostly steps, a few reaching leaps | **wide leaps** (4ths, 5ths) |
| Register | higher or lower than normal | a bit higher | lower | normal | high and thin | a bit higher | higher |
| Loudness | | a bit louder | softer | much louder | very soft | a little softer | softer |
| Note length | | detached (bouncy) | fully legato | short and punchy | fully legato | legato | legato |
| Hook repeats | how often the hook repeats its first bar | often | sometimes | almost always | often | sometimes | sometimes |
| Last note | | home | home | home | home | **not home** | home |

### Happy

- **Suggested:** major, 120 BPM.
- **Chords:** bright major chords with **add9** and **maj7** sparkle. The classic I–V–vi–IV
  (C G Am F) is in its library.
- **In a minor key:** it leans on the **Dorian IV** (D major in A minor), the "hopeful" chord,
  and **ends on a major home chord** (A major: a Picardy third).
- **Melody:** rising, bouncy, some leaps, detached notes.
- **Groove:** bass plays on every beat (root, fifth, octave); pop beat with a pushed kick, claps
  and open hi-hats in the chorus.

A minor, Intermediate, Happy:

```
Verse    Am9  D9  Gadd9  Cmaj7 | Am9  D9  Gadd9 E7  Am9
Ending   D7   G   Aadd9 (2 bars)            ← ends on A major
```

### Sad

- **Suggested:** minor, 72 BPM.
- **Chords:**
  - in major, centred on **vi** (the relative minor) with the borrowed **iv** and **iv6** (Fm in
    C), the most heartbreaking borrowed chord;
  - in minor, **iiø7 → V7** (Bm7♭5 → E7) and a quick **line cliché**
    (Am9 → Am(maj7) → Am7 → Dm6 → E7sus4), with one note sinking by half steps.
- **Melody:** falling, mostly stepwise, sparse, long and soft notes.
- **Groove:** long bass notes walking down into the next chord; half-time drums (kick on 1,
  cross-stick or snare on 3).

A minor, Intermediate, Sad:

```
Intro    Am9  Fmaj7  Bm7♭5  E7
Verse    Am9  Am(maj7) Am7  Dm6  E7sus4 | …  Am9
Ending   Fmaj7  Dm6  Am (2 bars)
```

**Why the line cliché only passes through.** Originally the sad intro could play the line cliché
on its own for 4 bars (Am → Am(maj7) → Am7 → Am6). In 3/4 with an arpeggio, that is almost
exactly the opening of **"Chim Chim Cher-ee"** from Mary Poppins, which is probably why Suno
said the bounced song "matches an existing recording". The intro now uses Am9 Fmaj7 Bm7♭5 E7,
and the cliché only passes through quickly, inside a verse bar.

### Angry

- **Suggested:** minor, 140 BPM.
- **Chords:**
  - the **Phrygian ♭II** (B♭ in A minor, a half step above home): the darkest, most menacing
    chord move there is;
  - rock's **♭VI–♭VII–I** (F G A in A, used in major keys);
  - plain **dominant 7ths**.
- **No major 7ths.** Maj7 chords sound lush and dreamy, and under a distorted guitar they turn
  to mush. Angry is the only mood that removes them. Sad, Eerie and Happy keep theirs.
- **Melody:** riff-like: repeated notes, leaps, short and loud.
- **Groove:** driving eighth-note bass; kick on every beat (every eighth in the chorus), loud
  snare, tom fills.
- **Best with:** the **Power chords** style and the **Riff**, through a distorted amp in Logic.

A minor, Intermediate, Angry:

```
Intro    Am7  B♭  Am7  B♭              ← the Phrygian ♭II
Chorus   Am7  B♭  F    E7 | Am7  B♭  F  E7  Am
```

### Eerie

- **Suggested:** minor, 64 BPM.
- **Chords:**
  - **Chromatic mediants:** chords a third apart that share only one note, like **Am → Fm**
    (only C in common). The ear can't predict them, which feels uncanny.
  - **Augmented chords** (C+ = C E G♯): they have no clear direction.
  - **Minor-major 7th** (Am(maj7) = A C E G♯): the "spy film" or "horror" chord.
  - **Diminished 7ths** (G♯dim7): suspense.
- **Melody:** thin, high, very sparse and very quiet.
- **Groove:** a **tonic pedal**, the bass holding the home note under the intro and verses while
  the chords drift above it; ritual-like drums (floor tom, kick, pedal hi-hat, low toms, ride
  bell).

A minor, Intermediate, Eerie:

```
Intro    Am  Am(maj7)  Am6  Am(maj7)
Verse    Am(maj7)  Caug  Fm  Bm7♭5 | …  Am(maj7)
Ending   Dm6  G#dim7  Am (2 bars)
```

### Fleeting

The idea: life is impermanent. We reach for permanence (heaven, rebirth, something that lasts),
and it slips away; there is a quiet futility in the reaching. The mood is **not** angry or
tragic. It's wistful and calm, like watching something you love drift past.

- **Suggested:** Dorian, 72 BPM, **6/8** (the only mood that also sets the time signature). 6/8
  gives a gentle rocking, like waves or breathing.
- **Why Dorian:** it is minor, but its raised 6th (F♯ in A) lets light in. Sadness with
  acceptance, rather than despair.
- **Hovering chords:** sus2, sus4, add9 and maj7. These chords don't lean strongly anywhere;
  they float. About one chord in five is a **sus chord**, and every song has them:
  - most resolve inside the bar: **Dsus4 → D**, one beat each in 6/8. A suspension is a note
    held over from before that then sinks into place. In Dorian the note it sinks to is F♯, the
    mode's signature note, so the colour arrives *as* the resolution;
  - some just hang (Gsus4, Csus2), never resolving;
  - and the song's very last chord is often left suspended.
- **Deceptive moves.** A **deceptive cadence** sets up the home chord and then lands somewhere
  else. The ear expects home, and it slips away:
  - major: **V → vi** (G → Am instead of G → C);
  - minor: **V → VI** (E → F instead of E → Am);
  - Dorian: **IV → III** (D → C instead of D → Am).

  These happen inside the **questions**. The **answers still come home**, so each verse and
  chorus feels complete. This is the "gentle" version: the song doesn't keep denying you home;
  it lets you arrive, phrase by phrase.
- **The ending never settles.** Only the very last chord is unresolved. It stops on a chord that
  *contains* the home note but isn't the home chord (IV, IVsus2, vi or Vsus4 in major; iv, ivsus4
  or VI in minor; **IV**, often suspended, in Dorian), and the melody's last note is another note
  of that chord, not the home note.
  In Dorian there's a particular irony: the song ends on IV, **the chord that led home every
  time**, and this time home never comes.
- **Melody:** mostly stepwise and legato. The chorus hook **climbs**, and its answer **falls
  away**: reaching, then letting go.
- **Groove:**
  - bass: one long note per chord, lifting to the octave halfway through each chorus bar;
  - drums: "brushes", the softest kit in the app (a quiet ride and kick, a cross-stick in the
    middle of the bar, a soft pickup instead of a fill).
- **Riff:** a nylon-string acoustic guitar.
- **Best with:** the **Arpeggio** chord style.

**Verse 2** changes one chord as usual, but never the chord that leads home (V, or IV in
Dorian). The deceptive moves depend on that chord, so it always stays.

C major, Intermediate, Fleeting (the question slips to Am7; the answer comes home):

```
Verse    Cmaj7  Fsus2  G7  Am7 | Cmaj7  Fsus2  G7  Cmaj7
                       ^^^^^^ deceptive        ^^^^^^^^ home
Ending   Dm7  Cadd9  Fsus2 (2 bars)            ← stops on IV, suspended; the melody ends on F
```

A Dorian, Basic, Fleeting:

```
Intro    Asus2  D  Asus2  Dsus2
Verse    Am  Dsus4→D  C  D | Am  Dsus4→D  C D  Am   ← D → C slips; the answer's D → Am comes home
Ending   Em  G  Dsus4 (2 bars)                       ← stops on IV, still suspended; the melody ends on G
```

In **Phrygian, Lydian and Mixolydian**, Fleeting has no chords of its own. The chords come
from the mode, as for other moods, and end on the home chord. Its melody still ends on an
open note, though, so the ending still hangs a little.

### Mystery

The idea: wonder at a vast, open question. Life trying out its possibilities and weighing
itself in the long run, perhaps across parallel realities. The mood is **not** dark or
frightening (that's Eerie). It's awe: bright, spacious and unresolved in a hopeful way.

- **Suggested:** Lydian, 80 BPM, 4/4, and a song form **with Chorus 2** (the only mood that
  sets the form, because Chorus 2 is where its main idea lives).
- **Why Lydian:** it's major with a **raised 4th** (F♯ in C). That one note makes the music
  float, as if it had left the ground. Film composers use it for space and discovery.
- **The Lydian II:** C → **D**. The D major chord holds the F♯, and it's the chord every phrase
  comes home from (section 10). Under the intro and verses the bass holds C (a **pedal**), so
  you hear D over C: the lift-off sound. The held C is the one thing that never changes: the
  "algorithm" underneath, while the chords move around it.
- **maj7♯11:** C E G B F♯, a major 7th chord with the Lydian note on top. It shimmers without
  pulling anywhere. The app learned this chord for Mystery.
- **Chromatic mediants, the bright kind.** Major chords a major third apart: **C → E → A♭ → C**.
  Each shares one note with the one before (C and E share E; E and A♭ share G♯/A♭), so each step
  feels like walking into another world that still touches this one. Three steps of a major third
  divide the octave equally and arrive back where they started: three realities, one home.
  Eerie uses the *minor* kind (Am → Fm), which sounds uncanny; the major kind sounds luminous.
- **Reharmonization (the signature).** Chorus 2 brings back the chorus melody **note for note**
  (a little louder), and the app finds **new chords that hold those exact notes**. You hear the
  same moment again, placed somewhere else. How the new chords are chosen:
  - every note on a strong beat, and every long note, must be **a note of the new chord**;
  - every other note must belong to **the scale that goes with the new chord**, so nothing clashes;
  - the new chord has **a different root** from the old one and from the chord before it;
  - chords from **outside the key** (like A♭ or E in C) are three times as likely as chords inside it;
  - the **home chord that ends each 4-bar phrase stays**, so every answer still comes home;
  - a phrase's first two bars are chosen once, so the answer still starts like the question;
  - if no chord fits without a clash, **the old chord stays**. Chorus 1 is already full of
    chromatic chords, and their melody notes (E♭, A♭) don't fit many others. So at Basic about
    half the chords change; at Intermediate and Advanced, which have more chords to choose from,
    most of them do.

  The chord sheet marks it: *"Chorus 2 (the Chorus melody, note for note, over new chords)"*.
- **Melody:** rising, with more **wide leaps** (4ths and 5ths, like looking up), long notes,
  quiet and legato. It still ends on the home note: the song does come home.
- **Groove:**
  - bass: the tonic pedal (as in Eerie): one held C under the intro and verses, the chord
    roots in the chorus;
  - drums: "orbit": a soft ride on each beat (the bell on beat 1), a floor-tom pulse, a low
    tom in the middle of each chorus bar, and a tom roll rising from low to high into each
    section.
- **Riff:** a clean electric guitar.
- **Best with:** the **Arpeggio** chord style.

**Verse 2** changes one chord as usual, never the chord an answer comes home from (II in
Lydian, V in major and minor), for the same reason as Fleeting.

C Lydian, Intermediate, Mystery. The notes in brackets are the melody's strong notes in each
bar; they're the same in both choruses:

```
Verse     Cmaj7♯11  Bm7  Dadd9  Am7 | Cmaj7♯11  Bm7  Dadd9 D7  Cmaj7♯11
Chorus    Em7     A♭maj7    E♭maj7  Dsus2 | …     ← melody  B D B | G A♭ G | E♭ | E D
Chorus 2  Bm7     A♭maj7    Fm7     E7    | …     ← the same notes, another world
Ending    E7sus4  A♭maj7  Cmaj7♯11 (2 bars)
```

B and D are in Em7 and also in Bm7. E♭ is in E♭maj7 and also in Fm7. E and D are in Dsus2 and
also in E7. A♭maj7 stays, because nothing else holds both G and A♭.

C Lydian, Basic, Mystery:

```
Chorus    A♭   B♭   C    E  | A♭   B♭   C   D   C
Chorus 2  A♭   Dm   Am   E  | A♭   Dm   Am  F   C      ← D F under B♭ becomes Dm; E C under C becomes Am
```

In major keys Mystery borrows the Lydian II (D in C major). In minor keys it leans on bright
chords instead: the Dorian IV (D in A minor), the major VI and III, and a major home chord at
the end. In Dorian, Phrygian and Mixolydian it uses the mode's own chords, but Chorus 2 is
still reharmonized.

### Picking a mood in the app

Choosing a mood also sets its **suggested scale and tempo** (and, for Fleeting, 6/8; for
Mystery, 4/4 and a song form with Chorus 2). You can
change them afterwards. If you've already picked a mode that suits the mood, it is kept
(section 10).

---

## 10. Modes

### What a mode is

Major and minor are two of seven **modes**: seven-note scales that use the same pattern of
steps but start on a different note. Each mode differs from plain major or minor by **one
note**, and that note gives it its character:

| Mode | Its notes | The one different note | Sounds |
|---|---|---|---|
| **Major** (Ionian) | C D E F G A B | (reference) | bright, settled |
| **Minor** (Aeolian) | A B C D E F G | (reference) | sad, serious |
| **Dorian** | A B C D E **F♯** G | minor with a **raised 6th** | wistful, hopeful sadness |
| **Phrygian** | A **B♭** C D E F G | minor with a **flat 2nd** | dark, Spanish, menacing |
| **Lydian** | C D E **F♯** G A B | major with a **raised 4th** | dreamy, floating, wonder |
| **Mixolydian** | C D E F G A **B♭** | major with a **flat 7th** | earthy, rock and folk |

Famous sounds: Dorian is the Am7 → D groove of "Oye Como Va"; Phrygian is flamenco and metal;
Lydian is The Simpsons theme and many film scores; Mixolydian is classic rock ("Hey Jude"'s
coda).

**Locrian** (the seventh mode) is left out. Its home chord is diminished, so a song in it never
settles.

### The signature chord

Each mode has a chord, built on or containing its special note, that sums up its sound:

| Mode | Signature move | In A or C |
|---|---|---|
| Dorian | i → **IV** | Am → **D** (D major has the F♯) |
| Phrygian | i → **♭II** | Am → **B♭** |
| Lydian | I → **II** | C → **D** (D major has the F♯) |
| Mixolydian | I → **♭VII** | C → **B♭** |

### No V → I

In major and minor, phrases come home with **V → I** (G → C, or E → Am). In a mode, a true
major V usually needs a note the mode doesn't have:

- **Dorian / Phrygian:** E major needs **G♯**, but the mode has G. The song would turn into
  plain A minor.
- **Mixolydian:** G major needs **B**, but the mode has B♭. The song would turn into plain
  C major.
- **Lydian:** G → C fits the notes, but it skips the F♯, so it sounds like plain C major.

So in a mode **every phrase comes home from the signature chord instead**, and the special note
is heard right as the music lands:

| Mode | Answers come home with |
|---|---|
| Dorian | **IV → i** (D → Am) |
| Phrygian | **♭II → i** (B♭ → Am) |
| Lydian | **II → I** (D → C) |
| Mixolydian | **♭VII → I** (B♭ → C) |

These landings are gentler than V → I. They say "home" without the classical snap, which is
much of why modes sound different.

### Every note stays in the mode

Each mode has its own chord library, and **every chord in it is built only from the mode's
notes**. The melody uses the mode's own scale too. A check over 384 songs found no melody
note outside the mode, and every song uses the mode's special note.

### How the chords are named

Musicians name modal chords against the **parallel** minor (for Dorian and Phrygian) or major
(for Lydian and Mixolydian). So in A Phrygian, B♭ is written **♭II** (one step above A, then
flattened), not II. The chord sheet follows this convention.

### Levels in a mode

- **Basic:** triads only.
- **Intermediate and Advanced:** share the mode's richer chords (sevenths, 9ths, add9).

Verse 2 still changes one chord, always for another chord of the same mode (D → Bm in Dorian,
for example).

Real output, **A Dorian, Basic**:

```
Intro    Am  D   Am  D                  ← the Dorian i → IV
Verse    Am  C   G   D | Am  C  G  D  Am      ← D → Am: home from IV
Ending   Bm  D   Am (2 bars)
```

Real output, **A Phrygian, Intermediate**:

```
Intro    Am7  B♭maj7  Am7  B♭maj7
Verse    Am7  Gm7  Fmaj7  B♭maj7 | Am7  Gm7  Fmaj7 B♭maj7  Am7   ← home from ♭II
Ending   Fmaj7  B♭maj7  Asus4  Am
```

Real output, **C Lydian, Basic**:

```
Verse    C   Am  Bm  D | C  Am  Bm  D  C     ← home from II (D → C)
```

Real output, **C Mixolydian, Intermediate**:

```
Verse    C7  Gm7  Fadd9  B♭maj7 | C7  Gm7  Fadd9 B♭maj7  C7   ← home from ♭VII
Ending   B♭maj7  Fadd9  C9 (2 bars)
```

### Modes with moods

In a mode, **the chords come from the mode**, and the mood shapes everything else: the
melody, the groove and the loudness. For example, A Dorian + Sad gives Dorian chords with
Sad's falling, soft melody and half-time drums.

Three exceptions:

- **Angry still drops major 7ths** in a mode (E Phrygian: Fmaj7 becomes F), for the same reason
  as before.
- **Fleeting has its own Dorian chords** (section 9), because hovering chords and deceptive moves
  are the heart of that mood.
- **Mystery has its own Lydian chords** (section 9). They deliberately step outside the mode
  (E and A♭ in C Lydian), because the jumps to other worlds are the heart of that mood.


When you pick a mood, the app keeps a mode that suits it:

- **Sad, Angry, Eerie** (minor moods) keep Dorian or Phrygian.
- **Happy** (a major mood) keeps Lydian or Mixolydian.
- **Fleeting** always picks Dorian, and **Mystery** always picks Lydian.
- Otherwise the mood switches to its suggested scale.

### Key signature in Logic

A MIDI file can only say "major" or "minor", so a mode is written with its parallel key:
A Dorian is written as A minor, and C Lydian as C major. Logic then shows the right home note.

---

## 11. Bass, Drums and Riff

### Guide tracks: Bass and Drums

These are **guides**, there to let you hear the groove while you write. In Logic you replace
them with the Session Players (Bass Player and Drummer), which follow the Chord track.

Both follow the song's chords and sections:

- the intro is lighter and the chorus fuller;
- the last bar of each section has a **fill**;
- the next section starts with a **crash**;
- the final chord gets one hit.

| Mood | Bass | Drums |
|---|---|---|
| None | root on the downbeat, fifth halfway | straight rock beat |
| Happy | a note every beat, stepping into the next chord | pop beat, claps and open hats in the chorus |
| Sad | long notes, walking down into the next chord | half-time |
| Angry | driving eighth-note roots | kick every beat, loud snare, tom fills |
| Eerie | tonic pedal (one held note) | ritual: floor tom, kick, pedal hat, ride bell |
| Fleeting | one long note per chord, the octave halfway in the chorus | brushes: soft ride and kick, cross-stick |
| Mystery | tonic pedal under the intro and verses | orbit: soft ride, floor-tom pulse, rising tom rolls |

Bass is on MIDI channel 3. Drums are on channel 10, using the General MIDI drum map, which
Logic's Drum Kit Designer reads.

### Riff

A short **2-bar guitar riff** that plays in the Intro, the Verses and the Ending. The chorus
drops it, so the chorus stands out.

- **Bar 1 (call):** chugs on the chord's root, then a short figure (for example up to the 3rd
  and 4th, or down to the 7th).
- **Bar 2 (reply):** the same chugs, but a different figure.
- **It follows the chords:** the figure is counted in **scale steps from each chord's root**, so
  it moves with the harmony, the way a guitarist's hand moves up the neck.
- **Low register:** from E2, on the guitar's low strings.
- **Guitar sound by mood:** distortion guitar (Angry), overdriven (None, Eerie), clean (Happy,
  Sad, Mystery), nylon-string acoustic (Fleeting). In Logic, put the electric ones through Amp Designer.

It is on MIDI channel 4.

**Adding Bass, Drums or Riff never changes the melody or the chords.**

---

## 12. Seeds: why your songs never change

Each song is made by "rolling dice": which progression, which rhythm, which melody note. The
**seed** is the starting point for those dice. The same seed and the same settings always roll
the same numbers, so they always give the same song.

The danger is that a new feature adds an extra roll. Every roll after it would then shift, and
old songs would come out different. To prevent this, **each part of the song has its own set of
dice**:

| Dice | Used for |
|---|---|
| Main | picking the progressions and the Verse 2 change |
| Modal | only the borrowed Verse 2 chord |
| Melody | only the melody |
| Chords | only the chord style patterns (arpeggio, power chord rhythms) |
| Bass / Drums / Riff | one set each |
| Reharm | only Mystery's Chorus 2 chords, rolled after the melody is written |

Because of this:

- changing the chord style never changes the melody;
- turning on Bass, Drums or Riff never changes anything else;
- **Loop** phrasing reproduces every song made before question-and-answer phrasing existed;
- adding the modes changed nothing for major and minor songs.

Each time something was added, a check compared every existing song (all moods, levels,
chord styles and phrasings; for Fleeting, 4,320 songs across all six scales; for Mystery, 5,184
songs of the six older moods across all six scales and both section lengths) against the
previous version, byte for byte. They matched every time. Your recorded songs are safe.

---

## 13. What comes out, and Logic Pro

Each song produces:

- **`.mid`**: the MIDI file, with:
  - a conductor track (tempo, time signature, key signature, section markers);
  - Melody (channel 1), Chords (channel 2), and optionally Bass (3), Riff (4) and Drums (10).
- **`.txt`**: a chord sheet, bar by bar, with chord names and Roman numerals.
- **`.json`**: the same in machine-readable form.

The file name records every setting, for example
`A_minor_72bpm_3-4_intermediate_sad_seed43_arpeggio_bass_drums.mid`, so you can always
regenerate it.

**In Logic** (summary; the README has the step-by-step version):

1. Open the `.mid` file.
2. Pick instruments for Melody and Chords.
3. Drag the Chords region onto the Chord track, so the Session Players know the harmony.
4. Optionally put Logic's Arpeggiator on the Chords track (use the Chords only style).
5. Add Session Players for bass and drums, then mute or delete the guide tracks.
6. Mix and master: aim for about −14 LUFS and −1 dBTP.

The **web app** (`python3 -m music_composer.ui`) lets you hear all this before you download:
piano roll, chord sheet, a simple built-in synth, loop a section, mute tracks, and links that
remember every setting.

---

## 14. History: what was built, in order

| # | Step | What it added |
|---|---|---|
| 1 | **First version** | Theory core (keys, correct note spelling, chords from Roman numerals); Basic, Intermediate and Advanced levels; Verse 2 modal interchange; the melody generator; MIDI export; Chords only, With bass and Arpeggio styles; the web app with preview playback |
| 2 | **Online** | Deployment to Vercel, plus Vercel Analytics on the live site |
| 3 | **Renamed** | The app became the *Melodic Chordal Sequencer* |
| 4 | **Moods and guide tracks** | Happy, Sad, Angry, Eerie; Bass and Drums guide tracks with a style per mood |
| 5 | **Question and answer** | 4-bar questions and answers; 8- or 16-bar verses and choruses; Loop kept for old songs |
| 6 | **Power chords and Riff** | Power chord style; the 2-bar Riff track; Angry lost its major 7ths; the new Sad intro (away from "Chim Chim Cher-ee") |
| 7 | **Modes** | Dorian, Phrygian, Lydian, Mixolydian, each with its own chord library and home-coming chord; Angry keeps plain chords in modes too |
| 8 | **Fleeting mood** | Hovering chords, deceptive moves inside the questions, an ending that doesn't settle; its own Dorian chords; 6/8 suggested; float bass and brush drums; 96 automated tests pass |
| 9 | **Mystery mood** | Lydian lift, maj7♯11, bright chromatic mediants; Chorus 2 reharmonized under the same melody; the form with Chorus 2 suggested; pedal bass and orbit drums; 111 automated tests pass |

---

## 15. What's next

1. **A chorus that contrasts with the verse:** its own rhythm, range, chords and accompaniment.
2. **Polish:** more melody rhythms and an optional bridge.
3. Possibly a "strong" Fleeting variant, where answers also slip away and the song only
   comes home once, or never.

---

## 16. Where things live in the code

| File | What's in it |
|---|---|
| `music_composer/theory.py` | Keys, scales and modes; spelling notes correctly; turning a Roman numeral into a chord |
| `music_composer/progressions.py` | The chord library per level, and per mode; the Verse 2 substitutions; the question-and-answer logic |
| `music_composer/moods.py` | Each mood's chords, melody style, loudness, groove and guitar sound |
| `music_composer/melody.py` | Motifs, phrase plans, pitch rules, and the scale for each chord |
| `music_composer/rhythm.py` | Time signatures and the rhythm cells |
| `music_composer/voicing.py` | Smooth chord voicings (With bass) |
| `music_composer/arranger.py` | Puts it all together: sections, timing, chord styles, power chords, Mystery's reharmonized Chorus 2 |
| `music_composer/groove.py` | Bass, Drums and Riff |
| `music_composer/midi_export.py` | Writes the MIDI file |
| `music_composer/sheet.py` | The chord sheet and JSON |
| `music_composer/ui.py`, `static/` | The web app |
| `tests/` | Automated checks: every chord builds in every key, modes stay in the mode, old songs unchanged, and more |
