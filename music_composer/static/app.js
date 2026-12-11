"use strict";

/* Melodic Chordal Sequencer UI: settings -> /api/compose -> piano roll, chord sheet and
   in-browser preview playback (Web Audio). Download MIDI -> /api/midi. */

const $ = (id) => document.getElementById(id);
const STORE_KEY = "music-composer-settings-v1";
const NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
const SECTION_COLOR = {
  intro: "--sec-intro", verse: "--sec-verse", verse2: "--sec-verse",
  chorus: "--sec-chorus", chorus2: "--sec-chorus", ending: "--sec-ending",
};
const STYLE_HINTS = {
  "chords": "Held root-position chords, nothing else. Ready for Logic's Arpeggiator (MIDI FX slot on the Chords track) and for the Chord track.",
  "block": "Held chords plus a low root note in the left hand. Logic's Arpeggiator would include that low note, so use Chords only for arpeggios.",
  "arpeggio": "One fixed eighth-note pattern written into the MIDI. For Logic's own arpeggio styles, use Chords only instead.",
  "power": "Root, fifth and octave (no third) in rock rhythm: ringing hits in the intro, palm-muted chugs in the verses, open eighths in the chorus. Put a distorted guitar or amp on the Chords track.",
};
const EPS = 1e-6;
const TRACKS = ["Melody", "Chords", "Bass", "Drums", "Riff"];
const REVERB_SEND = { Melody: 1, Chords: 1, Bass: 0.15, Drums: 0.35, Riff: 0.3 };
// General MIDI drum notes -> lane in the piano roll's drum strip (0 = bottom)
const DRUM_LANE = { 36: 0, 41: 0, 45: 1, 47: 1, 50: 1, 37: 1, 38: 1, 39: 1, 42: 2, 44: 2, 46: 2, 49: 2, 51: 2, 53: 2 };

let OPTS = null;
let params = null;
let song = null;
let composeSeq = 0;

const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
// "Bb" -> "B♭", "C#dim7" -> "C♯dim7", "bVImaj7" -> "♭VImaj7", "m7b5" -> "m7♭5"; "dim"/"sus" are left alone.
const pretty = (s) => s.replace(/#/g, "♯").replace(/b(?=[0-9IViv]|$)|(?<=[A-G])b/g, "♭");

/* ------------------------------------------------------------ settings */

function loadSettings() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch (e) { return {}; }
}
function saveSettings() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(params)); } catch (e) { /* private mode */ }
}

/* Settings can come in the link, e.g. /?key=D&scale=minor&tempo=92&time=6/8&seed=7
   (also level, style, mood, phrasing, bars=16, bass=1, drums=1, riff=1, form=intro,verse,chorus).
   They override the saved settings. */
function linkParams() {
  const q = new URLSearchParams(location.search);
  const out = {};
  for (const [name, field] of [["key", "key"], ["scale", "scale"], ["time", "time"], ["level", "level"], ["style", "chord_style"], ["mood", "mood"], ["phrasing", "phrasing"]]) {
    if (q.has(name)) out[field] = q.get(name);
  }
  for (const name of ["bass", "drums", "riff"]) {
    if (q.has(name)) out[name] = ["", "1", "true", "yes", "on"].includes(q.get(name).toLowerCase());
  }
  // A mood in the link brings its suggested scale, tempo, time and form unless the link sets them too.
  const mood = out.mood && (OPTS.moods || []).find((m) => m.id === out.mood);
  if (mood && mood.scale && !q.has("scale")) out.scale = mood.scale;
  if (mood && mood.tempo && !q.has("tempo")) out.tempo = mood.tempo;
  if (mood && mood.time && !q.has("time")) out.time = mood.time;
  if (mood && mood.form && !q.has("form")) out.form = mood.form.slice();
  for (const name of ["tempo", "seed"]) {
    if (q.has(name)) out[name] = parseInt(q.get(name), 10);
  }
  if (out.scale) out.scale = { ionian: "major", aeolian: "minor" }[out.scale.toLowerCase()] || out.scale.toLowerCase();
  if (q.has("bars")) out.section_bars = parseInt(q.get("bars"), 10);
  if (q.has("form")) out.form = q.get("form").split(",").map((x) => x.trim());
  if (out.chord_style) out.v = 2;
  return out;
}

function initialParams(stored) {
  const ok = (v, list) => list.includes(v);
  // Settings saved before "Chords only" existed had "block" as the default: move them to the new default once.
  if (!stored.v) stored.chord_style = OPTS.default_chord_style;
  const levels = OPTS.levels.filter((l) => l.available).map((l) => l.id);
  const styles = OPTS.chord_styles.map((s) => s.id);
  const sections = OPTS.sections.map((s) => s.id);
  const form = Array.isArray(stored.form) ? stored.form.filter((k) => sections.includes(k)) : [];
  const moods = (OPTS.moods || []).map((m) => m.id);
  const phrasings = OPTS.phrasings.map((p) => p.id);
  return {
    mood: ok(stored.mood, moods) ? stored.mood : "none",
    key: ok(stored.key, OPTS.keys) ? stored.key : "C",
    scale: ok(stored.scale, OPTS.scales) ? stored.scale : "major",
    tempo: Number.isInteger(stored.tempo) ? clamp(stored.tempo, OPTS.tempo.min, OPTS.tempo.max) : OPTS.tempo.default,
    time: ok(stored.time, OPTS.times) ? stored.time : "4/4",
    level: ok(stored.level, levels) ? stored.level : "basic",
    chord_style: ok(stored.chord_style, styles) ? stored.chord_style : (OPTS.default_chord_style || styles[0]),
    form: form.length ? form : OPTS.default_form.slice(),
    seed: Number.isInteger(stored.seed) ? stored.seed : null,
    bass: stored.bass === true,
    drums: stored.drums === true,
    riff: stored.riff === true,
    phrasing: ok(stored.phrasing, phrasings) ? stored.phrasing : OPTS.default_phrasing,
    section_bars: ok(stored.section_bars, OPTS.section_lengths) ? stored.section_bars : OPTS.default_section_bars,
    v: 2,
  };
}

/* ------------------------------------------------------------ server */

async function post(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = `Something went wrong (${r.status})`;
    try { msg = (await r.json()).error || msg; } catch (e) { /* not JSON */ }
    throw new Error(msg);
  }
  return r;
}

function showError(msg) { const el = $("error"); el.textContent = msg; el.hidden = false; }
function hideError() { $("error").hidden = true; }

async function compose() {
  const seq = ++composeSeq;
  $("stage").classList.add("busy");
  try {
    const data = await (await post("/api/compose", params)).json();
    if (seq !== composeSeq) return;
    song = data;
    params.seed = data.seed;
    for (const name of ["Bass", "Drums", "Riff"]) {
      $(`track${name}`).closest("label").hidden = !song.tracks.some((t) => t.name === name);
    }
    $("seed").value = data.seed;
    saveSettings();
    hideError();
    renderMeta();
    drawRollStatic();
    renderSheet();
    player.songChanged();
  } catch (e) {
    if (seq === composeSeq) showError(e.message);
  } finally {
    if (seq === composeSeq) $("stage").classList.remove("busy");
  }
}

async function downloadMidi() {
  try {
    const r = await post("/api/midi", params);
    const disp = r.headers.get("Content-Disposition") || "";
    const m = disp.match(/filename="([^"]+)"/);
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = m ? m[1] : (song && song.filename) || "song.mid";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  } catch (e) {
    showError(e.message);
  }
}

/* ------------------------------------------------------------ controls */

function segmented(el, items, current, onPick) {
  el.innerHTML = "";
  for (const it of items) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = it.label;
    b.dataset.id = it.id;
    b.setAttribute("aria-pressed", String(it.id === current));
    if (it.disabled) { b.disabled = true; b.title = it.title || ""; }
    b.addEventListener("click", () => {
      for (const o of el.children) o.setAttribute("aria-pressed", String(o === b));
      onPick(it.id);
    });
    el.appendChild(b);
  }
}

function setPressed(el, id) {
  for (const b of el.children) b.setAttribute("aria-pressed", String(b.dataset.id === id));
}

function setTempo(bpm) {
  params.tempo = bpm;
  $("tempo").value = bpm;
  $("tempoOut").textContent = `${bpm} BPM`;
}

function buildControls() {
  segmented($("mood"), OPTS.moods, params.mood, (v) => {
    params.mood = v;
    // A mood suggests a scale and tempo (and maybe a time signature); change them afterwards if
    // you like. A mode of the suggested kind stays (Dorian is kept for Sad, which suggests minor).
    const m = OPTS.moods.find((x) => x.id === v);
    if (m && m.scale && OPTS.scale_info[params.scale].family !== m.scale) {
      params.scale = m.scale; setPressed($("scale"), m.scale); showScaleHint();
    }
    if (m && m.tempo) setTempo(m.tempo);
    if (m && m.time) { params.time = m.time; setPressed($("time"), m.time); }
    if (m && m.form) { params.form = m.form.slice(); buildFormChips(); } // Mystery needs Chorus 2
    showMoodHint();
    showScaleHint();
    compose();
  });
  showMoodHint();

  const keySel = $("key");
  keySel.innerHTML = OPTS.keys.map((k) => `<option value="${k}">${k.replace("b", "♭").replace("#", "♯")}</option>`).join("");
  keySel.value = params.key;
  keySel.addEventListener("change", () => { params.key = keySel.value; compose(); });

  segmented($("scale"), OPTS.scales.map((s) => ({ id: s, label: OPTS.scale_info[s].label })),
    params.scale, (v) => { params.scale = v; showScaleHint(); compose(); });
  showScaleHint();

  const tempo = $("tempo");
  tempo.min = OPTS.tempo.min; tempo.max = OPTS.tempo.max; tempo.value = params.tempo;
  $("tempoOut").textContent = `${params.tempo} BPM`;
  tempo.addEventListener("input", () => {
    params.tempo = Number(tempo.value);
    $("tempoOut").textContent = `${params.tempo} BPM`;
    player.tempoChanged();
    renderMeta();
    saveSettings();
  });

  segmented($("time"), OPTS.times.map((t) => ({ id: t, label: t })), params.time,
    (v) => { params.time = v; compose(); });

  segmented($("level"), OPTS.levels.map((l) => ({
    id: l.id, label: l.label, disabled: !l.available, title: "Coming soon",
  })), params.level, (v) => { params.level = v; showLevelHint(); compose(); });
  showLevelHint();

  segmented($("style"), OPTS.chord_styles, params.chord_style, (v) => {
    params.chord_style = v; $("styleHint").textContent = STYLE_HINTS[v]; compose();
  });
  $("styleHint").textContent = STYLE_HINTS[params.chord_style];

  segmented($("phrasing"), OPTS.phrasings, params.phrasing, (v) => {
    params.phrasing = v; showPhrasingHint(); compose();
  });
  showPhrasingHint();

  segmented($("sectionBars"), OPTS.section_lengths.map((n) => ({ id: n, label: `${n} bars` })),
    params.section_bars, (v) => { params.section_bars = v; compose(); });

  buildFormChips();
  buildGuideChips();

  const seed = $("seed");
  seed.addEventListener("change", () => {
    const v = parseInt(seed.value, 10);
    params.seed = Number.isFinite(v) && v >= 0 ? v : null;
    compose();
  });
  $("newSong").addEventListener("click", () => { params.seed = null; compose(); });
}

function showPhrasingHint() {
  const p = OPTS.phrasings.find((x) => x.id === params.phrasing);
  $("phrasingHint").textContent = p ? p.hint : "";
}

function showScaleHint() {
  const info = OPTS.scale_info[params.scale];
  const isMode = !["major", "minor"].includes(params.scale);
  const mood = OPTS.moods.find((x) => x.id === params.mood);
  const own = mood && (mood.own_modes || []).includes(params.scale);
  $("scaleHint").textContent = !info ? "" : info.hint + (!isMode || params.mood === "none" ? ""
    : own ? ` ${mood.label} has its own ${info.label} chords.`
    : " With a mood, the chords come from the mode and the mood shapes the melody, groove and loudness.");
}

function showMoodHint() {
  const m = OPTS.moods.find((x) => x.id === params.mood);
  $("moodHint").textContent = m ? m.hint : "";
}

function buildGuideChips() {
  const el = $("guides");
  el.innerHTML = "";
  for (const g of OPTS.guide_tracks) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = g.label;
    b.style.setProperty("--chip-color", `var(--${g.id})`);
    b.setAttribute("aria-pressed", String(params[g.id]));
    b.addEventListener("click", () => {
      params[g.id] = !params[g.id];
      b.setAttribute("aria-pressed", String(params[g.id]));
      compose();
    });
    el.appendChild(b);
  }
}

function showLevelHint() {
  const lvl = OPTS.levels.find((l) => l.id === params.level);
  $("levelHint").textContent = lvl ? lvl.hint : "";
}

function buildFormChips() {
  const el = $("form");
  el.innerHTML = "";
  for (const sec of OPTS.sections) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip";
    b.textContent = sec.label;
    b.style.setProperty("--chip-color", `var(${SECTION_COLOR[sec.id]})`);
    b.setAttribute("aria-pressed", String(params.form.includes(sec.id)));
    b.addEventListener("click", () => {
      const on = params.form.includes(sec.id);
      if (on && params.form.length === 1) return; // keep at least one section
      const chosen = new Set(params.form);
      on ? chosen.delete(sec.id) : chosen.add(sec.id);
      params.form = OPTS.sections.map((s) => s.id).filter((id) => chosen.has(id));
      b.setAttribute("aria-pressed", String(!on));
      compose();
    });
    el.appendChild(b);
  }
}

function renderMeta() {
  if (!song) return;
  $("songMeta").innerHTML =
    `<strong>${song.key}</strong> · ${song.time} · ${params.tempo} BPM · ` +
    (song.mood && song.mood !== "none" ? `${song.mood} · ` : "") +
    (song.phrasing === "loop" ? "loop · " : "") +
    `${song.sections.length} sections · seed <strong>${song.seed}</strong>`;
}

/* ------------------------------------------------------------ audio */

/* A soft-clipping curve for the distorted guitar (higher k, more drive). */
function makeDriveCurve(k) {
  const n = 2048, c = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1;
    c[i] = Math.tanh(k * x) / Math.tanh(k);
  }
  return c;
}

function makeImpulse(ctx, seconds) {
  const rate = ctx.sampleRate, len = Math.floor(rate * seconds);
  const buf = ctx.createBuffer(2, len, rate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3);
  }
  return buf;
}

function trackOn(name) {
  const el = $(`track${name}`);
  return el ? el.checked : true;
}

class Player {
  constructor() {
    this.ctx = null;
    this.playing = false;
    this.pos = 0;            // playhead (quarters) while stopped
    this.voices = new Set();
    this.timer = null;
  }

  init() {
    if (this.ctx) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = (this.ctx = new Ctx());
    this.master = ctx.createGain();
    this.master.gain.value = 0.9;
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -16;
    comp.ratio.value = 3;
    this.master.connect(comp).connect(ctx.destination);
    const reverb = ctx.createConvolver();
    reverb.buffer = makeImpulse(ctx, 2.4);
    const wet = ctx.createGain();
    wet.gain.value = 0.22;
    reverb.connect(wet).connect(this.master);
    this.bus = {};
    for (const name of TRACKS) {
      const g = ctx.createGain();
      g.connect(this.master);
      const send = ctx.createGain();
      send.gain.value = REVERB_SEND[name];
      g.connect(send).connect(reverb);
      this.bus[name] = g;
    }
    const len = Math.floor(ctx.sampleRate * 1.5);
    this.noise = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = this.noise.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    this.applyTracks();
  }

  applyTracks() {
    if (!this.ctx) return;
    for (const [name, g] of Object.entries(this.bus)) {
      g.gain.setTargetAtTime(trackOn(name) ? 1 : 0, this.ctx.currentTime, 0.02);
    }
  }

  now() {
    if (!this.playing) return this.pos;
    return this.beat0 + Math.max(0, this.ctx.currentTime - this.t0) / this.spq;
  }

  play(from = this.pos, keepTails = false) {
    if (!song) return;
    this.init();
    this.ctx.resume();
    if (!keepTails) this.silence();
    if (from >= song.total_quarters - EPS) from = 0;
    this.range = this.loopRange(from);
    this.spq = 60 / params.tempo;
    this.beat0 = from;
    this.t0 = this.ctx.currentTime + 0.06;
    this.queue = this.buildQueue(from, this.range[1]);
    this.qi = 0;
    this.playing = true;
    clearInterval(this.timer);
    this.timer = setInterval(() => this.pump(), 25);
    this.pump();
    updatePlayButton();
    requestAnimationFrame(frame);
  }

  pause() {
    if (!this.playing) return;
    this.pos = this.now();
    this.playing = false;
    clearInterval(this.timer);
    this.silence();
    updatePlayButton();
    drawPlayhead();
  }

  toggle() {
    if (this.playing) return this.pause();
    this.startPos = this.pos;
    this.play();
  }

  /* Like Logic: Stop returns to where you pressed Play; pressed again, to bar 1. */
  stop() {
    if (!song) return;
    const target = this.playing ? (this.startPos || 0) : 0;
    if (this.playing) {
      this.playing = false;
      clearInterval(this.timer);
      this.silence();
      updatePlayButton();
    }
    this.pos = target;
    drawPlayhead();
    updatePosition();
  }

  seek(beat) {
    if (!song) return;
    beat = clamp(beat, 0, song.total_quarters);
    this.startPos = beat;
    if (this.playing) this.play(beat);
    else { this.pos = beat; drawPlayhead(); updatePosition(); }
  }

  tempoChanged() { if (this.playing) this.play(this.now()); }

  songChanged() {
    if (!song) return;
    if (this.playing) this.play(Math.min(this.now(), song.total_quarters - EPS));
    else { this.pos = Math.min(this.pos, song.total_quarters); drawPlayhead(); updatePosition(); }
  }

  loopRange(from) {
    if ($("loop").checked) {
      const sec = sectionAt(from);
      if (sec) return [sec.start, sec.start + sec.bars * song.bar_quarters];
    }
    return [0, song.total_quarters];
  }

  buildQueue(from, to) {
    const q = [];
    for (const track of song.tracks) {
      for (const [start, dur, pitch, vel] of track.notes) {
        const end = start + dur;
        if (end <= from + EPS || start >= to - EPS) continue;
        const s = Math.max(start, from);           // notes already sounding restart at the playhead
        q.push({ track: track.name, start: s, dur: Math.min(end, to) - s, pitch, vel });
      }
    }
    return q.sort((a, b) => a.start - b.start);
  }

  pump() {
    const ctx = this.ctx, horizon = ctx.currentTime + 0.25;
    while (this.qi < this.queue.length) {
      const n = this.queue[this.qi];
      const t = this.t0 + (n.start - this.beat0) * this.spq;
      if (t > horizon) break;
      this.voice(n, Math.max(t, ctx.currentTime), n.dur * this.spq);
      this.qi++;
    }
    if (this.now() >= this.range[1] - EPS) {
      if ($("loop").checked) {
        this.play(this.range[0], true);
      } else {
        this.playing = false;
        this.pos = 0;
        clearInterval(this.timer);
        updatePlayButton();
        drawPlayhead();
        updatePosition();
      }
    }
  }

  voice(n, t, dur) {
    if (n.track === "Drums") return this.drum(n.pitch, t, Math.pow(n.vel / 127, 1.4));
    const ctx = this.ctx;
    dur = Math.max(dur, 0.04);
    const f = 440 * Math.pow(2, (n.pitch - 69) / 12);
    const v = Math.pow(n.vel / 127, 1.5);
    const out = ctx.createGain();
    const filt = ctx.createBiquadFilter();
    filt.type = "lowpass";
    const oscs = [];
    let input = filt;  // the distorted guitar puts its amp in front of the filter
    const osc = (type, freq, gain) => {
      const o = ctx.createOscillator();
      o.type = type;
      o.frequency.value = freq;
      if (gain === 1) o.connect(input);
      else { const g = ctx.createGain(); g.gain.value = gain; o.connect(g).connect(input); }
      oscs.push(o);
    };
    let stopAt;
    const env = out.gain;
    env.setValueAtTime(0, t);
    if (n.track === "Riff" || (n.track === "Chords" && song.chord_style === "power")) {
      // Distorted guitar: two detuned saws into a soft clipper, then a speaker-like low-pass.
      const amp = ctx.createWaveShaper();
      amp.curve = this.driveCurve || (this.driveCurve = makeDriveCurve(24));
      amp.oversample = "2x";
      amp.connect(filt);
      input = amp;
      const muted = dur < 0.35 * this.spq;  // palm-muted chug (under an eighth): darker and shorter
      filt.frequency.value = muted ? 1300 : 2600;
      filt.Q.value = 0.8;
      osc("sawtooth", f * 0.997, 0.5);
      osc("sawtooth", f * 1.003, 0.5);
      const peak = (n.track === "Riff" ? 0.11 : 0.06) * v;
      env.linearRampToValueAtTime(peak, t + 0.004);
      env.setTargetAtTime(peak * 0.7, t + 0.004, muted ? 0.05 : 0.4);
      env.setTargetAtTime(0, t + dur, 0.04);
      stopAt = t + dur + 0.3;
    } else if (n.track === "Melody") {
      filt.frequency.value = 3400;
      osc("triangle", f, 1);
      osc("sine", f * 2, 0.16);
      const peak = 0.30 * v;
      env.linearRampToValueAtTime(peak, t + 0.012);
      env.setTargetAtTime(peak * 0.65, t + 0.012, 0.18);
      env.setTargetAtTime(0, t + dur, 0.07);
      stopAt = t + dur + 0.5;
    } else if (n.track === "Bass") {
      filt.frequency.value = 500 + 700 * v;
      filt.Q.value = 2;
      osc("sawtooth", f, 0.55);
      osc("sine", f, 1);
      const peak = 0.34 * v;
      env.linearRampToValueAtTime(peak, t + 0.008);
      env.setTargetAtTime(peak * 0.55, t + 0.008, 0.22);
      env.setTargetAtTime(0, t + dur, 0.05);
      stopAt = t + dur + 0.4;
    } else {
      filt.frequency.value = 1500 + 1500 * v;
      osc("sine", f, 1);
      osc("triangle", f, 0.35);
      const peak = 0.13 * v;
      env.linearRampToValueAtTime(peak, t + 0.006);
      env.setTargetAtTime(peak * 0.3, t + 0.006, 0.5);
      env.setTargetAtTime(0, t + dur, 0.18);
      stopAt = t + dur + 1.2;
    }
    filt.connect(out).connect(this.bus[n.track]);
    const rec = { out, oscs };
    for (const o of oscs) { o.start(t); o.stop(stopAt); }
    oscs[0].onended = () => { out.disconnect(); this.voices.delete(rec); };
    this.voices.add(rec);
  }

  /* A small synthesized kit for the General MIDI drum notes the Drums track uses. */
  drum(note, t, v) {
    const ctx = this.ctx;
    const out = ctx.createGain();
    out.connect(this.bus.Drums);
    const srcs = [];
    let end = t;
    const shape = (g, peak, decay) => {
      peak = Math.max(peak, 0.0005);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime(peak, t + 0.002);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.002 + decay);
      end = Math.max(end, t + decay + 0.05);
    };
    const noise = (type, freq, q, peak, decay) => {
      const src = ctx.createBufferSource();
      src.buffer = this.noise;
      const f = ctx.createBiquadFilter();
      f.type = type; f.frequency.value = freq; f.Q.value = q;
      const g = ctx.createGain();
      shape(g, peak, decay);
      src.connect(f).connect(g).connect(out);
      srcs.push(src);
    };
    const tone = (f0, f1, peak, decay, type = "sine") => {
      const o = ctx.createOscillator();
      o.type = type;
      o.frequency.setValueAtTime(f0, t);
      o.frequency.exponentialRampToValueAtTime(f1, t + decay);
      const g = ctx.createGain();
      shape(g, peak, decay);
      o.connect(g).connect(out);
      srcs.push(o);
    };
    const TOMS = { 41: 72, 45: 96, 47: 120, 50: 150 };
    if (note === 36) tone(140, 42, 0.95 * v, 0.32);
    else if (note === 38) { tone(210, 150, 0.32 * v, 0.1, "triangle"); noise("highpass", 1400, 0.7, 0.5 * v, 0.17); }
    else if (note === 37) { noise("bandpass", 2600, 3, 0.55 * v, 0.045); tone(900, 700, 0.12 * v, 0.03, "square"); }
    else if (note === 39) noise("bandpass", 1300, 1.4, 0.6 * v, 0.14);
    else if (note === 42) noise("highpass", 7500, 0.7, 0.22 * v, 0.045);
    else if (note === 44) noise("highpass", 6500, 0.7, 0.16 * v, 0.06);
    else if (note === 46) noise("highpass", 7000, 0.7, 0.22 * v, 0.32);
    else if (note === 49) noise("highpass", 4500, 0.5, 0.3 * v, 1.5);
    else if (note === 51) { noise("bandpass", 7000, 1.2, 0.16 * v, 0.5); tone(3200, 3150, 0.03 * v, 0.4, "triangle"); }
    else if (note === 53) tone(1250, 1240, 0.13 * v, 0.8, "triangle");
    else if (TOMS[note]) tone(TOMS[note] * 1.5, TOMS[note], 0.7 * v, 0.38);
    else { out.disconnect(); return; }
    for (const s of srcs) { s.start(t); s.stop(end); }
    const rec = { out, oscs: srcs };
    srcs[0].onended = () => { out.disconnect(); this.voices.delete(rec); };
    this.voices.add(rec);
  }

  silence() {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    for (const rec of this.voices) {
      const g = rec.out.gain;
      if (g.cancelAndHoldAtTime) g.cancelAndHoldAtTime(now); else g.cancelScheduledValues(now);
      g.setTargetAtTime(0, now, 0.02);
      for (const o of rec.oscs) { try { o.stop(now + 0.12); } catch (e) { /* already stopped */ } }
    }
    this.voices.clear();
  }
}

const player = new Player();

function updatePlayButton() {
  $("playLabel").textContent = player.playing ? "Pause" : "Play";
  $("playIcon").innerHTML = player.playing
    ? '<path d="M7 4h4v16H7zM14 4h4v16h-4z" fill="currentColor"/>'
    : '<path d="M7 4l13 8-13 8z" fill="currentColor"/>';
}

function sectionAt(beat) {
  if (!song) return null;
  for (const sec of song.sections) {
    if (beat >= sec.start - EPS && beat < sec.start + sec.bars * song.bar_quarters - EPS) return sec;
  }
  return song.sections[song.sections.length - 1];
}

function updatePosition() {
  if (!song) return;
  const b = player.now();
  const bar = Math.floor(b / song.bar_quarters + EPS) + 1;
  const beat = Math.floor((b % song.bar_quarters) / song.group_quarters + EPS) + 1;
  const sec = sectionAt(b);
  $("pos").innerHTML = `<strong>Bar ${bar}</strong> · beat ${beat} · ${sec ? sec.label : ""}`;
  highlightBar(bar - 1);
}

function frame() {
  drawPlayhead();
  updatePosition();
  if (player.playing) requestAnimationFrame(frame);
}

/* ------------------------------------------------------------ piano roll */

const roll = { canvas: $("roll"), layer: document.createElement("canvas"), geo: null };

function roundRect(g, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
}

function drawRollStatic() {
  const c = roll.canvas, dpr = window.devicePixelRatio || 1;
  const W = c.clientWidth, H = c.clientHeight;
  c.width = Math.round(W * dpr); c.height = Math.round(H * dpr);
  const L = roll.layer;
  L.width = c.width; L.height = c.height;
  const g = L.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, W, H);
  if (!song) return;

  const drums = song.tracks.find((t) => t.name === "Drums");
  const laneH = drums ? 24 : 0;
  const padL = 38, padR = 10, secH = 26, chordH = 24, top = secH + chordH + 6;
  const bottom = H - 10 - (drums ? laneH + 6 : 0);
  const total = song.total_quarters, bq = song.bar_quarters;
  const x = (b) => padL + (b / total) * (W - padL - padR);
  const all = song.tracks.filter((t) => t.name !== "Drums").flatMap((t) => t.notes.map((n) => n[2]));
  const minP = Math.min(...all) - 2, maxP = Math.max(...all) + 2;
  const rowH = (bottom - top) / (maxP - minP + 1);
  const y = (p) => top + (maxP - p) * rowH;
  const text = cssVar("--text"), muted = cssVar("--muted"), line = cssVar("--line");
  const font = '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", system-ui, sans-serif';

  // section bands
  song.sections.forEach((sec, i) => {
    const x0 = x(sec.start), x1 = x(sec.start + sec.bars * bq);
    const col = cssVar(SECTION_COLOR[sec.kind]);
    g.fillStyle = col;
    g.globalAlpha = i % 2 ? 0.05 : 0.09;
    g.fillRect(x0, secH, x1 - x0, H - secH);
    g.globalAlpha = 0.9;
    roundRect(g, x0 + 1.5, 3, x1 - x0 - 3, secH - 6, 6);
    g.fill();
    g.globalAlpha = 1;
    g.fillStyle = "#fff";
    g.font = `600 12px ${font}`;
    g.save();
    g.beginPath(); g.rect(x0 + 2, 0, x1 - x0 - 4, secH); g.clip();
    g.fillText(sec.label, x0 + 9, secH / 2 + 4.5);
    g.restore();
  });

  // pitch grid with C labels
  g.font = `11px ${font}`;
  for (let p = minP; p <= maxP; p++) {
    if (p % 12 !== 0) continue;
    const yy = y(p) + rowH;
    g.strokeStyle = line; g.lineWidth = 1;
    g.beginPath(); g.moveTo(padL, yy); g.lineTo(W - padR, yy); g.stroke();
    g.fillStyle = muted;
    g.fillText(`C${p / 12 - 1}`, 6, yy - 2);
  }

  // bar lines
  for (let b = 0, i = 0; b <= total + EPS; b += bq, i++) {
    const isSection = song.sections.some((s) => Math.abs(s.start - b) < EPS) || Math.abs(b - total) < EPS;
    g.strokeStyle = line;
    g.globalAlpha = isSection ? 1 : 0.55;
    g.lineWidth = isSection ? 1.5 : 1;
    g.beginPath(); g.moveTo(x(b) + 0.5, secH); g.lineTo(x(b) + 0.5, bottom); g.stroke();
  }
  g.globalAlpha = 1;

  // chord symbols
  g.font = `600 12px ${font}`;
  g.fillStyle = text;
  for (const sec of song.sections) {
    for (const ch of sec.chords) {
      const x0 = x(ch.start), w = x(ch.start + ch.length) - x0;
      // full symbol if it fits, else just the root letter(s), else nothing
      const root = ch.symbol.match(/^[A-G][#b]?/)[0];
      const label = [pretty(ch.symbol), pretty(root)].find((s) => g.measureText(s).width + 6 < w);
      if (label) g.fillText(label, x0 + 4, secH + chordH / 2 + 5);
    }
  }

  // notes
  const drawTrack = (name, color, alpha, radius) => {
    const track = song.tracks.find((t) => t.name === name);
    if (!track) return;
    g.fillStyle = color;
    g.globalAlpha = trackOn(name) ? alpha : alpha * 0.25;
    for (const [s, d, p] of track.notes) {
      const x0 = x(s), w = Math.max(2, x(s + d) - x0 - 0.75);
      roundRect(g, x0, y(p) + 0.5, w, Math.max(2.5, rowH - 1), radius);
      g.fill();
    }
    g.globalAlpha = 1;
  };
  drawTrack("Chords", cssVar("--chords"), 0.55, 2);
  drawTrack("Bass", cssVar("--bass"), 0.8, 2);
  drawTrack("Riff", cssVar("--riff"), 0.85, 2);
  drawTrack("Melody", cssVar("--melody"), 1, 3);

  // drum strip: kick and floor tom at the bottom, snare and toms in the middle, cymbals on top
  if (drums) {
    const y0 = H - 10 - laneH, row = laneH / 3;
    g.fillStyle = muted;
    g.font = `11px ${font}`;
    g.fillText("Dr", 8, y0 + laneH / 2 + 4);
    g.fillStyle = cssVar("--drums");
    g.globalAlpha = trackOn("Drums") ? 0.9 : 0.25;
    for (const [s, , p, v] of drums.notes) {
      const lane = DRUM_LANE[p] ?? 1;
      const h = Math.max(2, row - 2) * (0.5 + 0.5 * v / 127);
      g.fillRect(x(s), y0 + (2 - lane) * row + (row - h) / 2, 2, h);
    }
    g.globalAlpha = 1;
  }

  roll.geo = { padL, padR, W, H, total, x, secH };
  drawPlayhead();
}

function drawPlayhead() {
  const c = roll.canvas, g = c.getContext("2d");
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, c.width, c.height);
  g.drawImage(roll.layer, 0, 0);
  if (!song || !roll.geo) return;
  const dpr = window.devicePixelRatio || 1;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const xx = roll.geo.x(player.now());
  g.strokeStyle = cssVar("--playhead");
  g.lineWidth = 2;
  g.beginPath(); g.moveTo(xx, roll.geo.secH); g.lineTo(xx, roll.geo.H); g.stroke();
  g.fillStyle = cssVar("--playhead");
  g.beginPath(); g.moveTo(xx - 6, roll.geo.secH); g.lineTo(xx + 6, roll.geo.secH); g.lineTo(xx, roll.geo.secH + 8); g.fill();
}

roll.canvas.addEventListener("click", (e) => {
  if (!song || !roll.geo) return;
  const r = roll.canvas.getBoundingClientRect();
  const { padL, padR, W, total } = roll.geo;
  const beat = ((e.clientX - r.left - padL) / (W - padL - padR)) * total;
  player.seek(Math.floor(clamp(beat, 0, total - EPS) / song.bar_quarters) * song.bar_quarters);
});

let resizeQueued = false;
window.addEventListener("resize", () => {
  if (resizeQueued) return;
  resizeQueued = true;
  requestAnimationFrame(() => { resizeQueued = false; drawRollStatic(); });
});
if (window.matchMedia) {
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  (mq.addEventListener ? mq.addEventListener.bind(mq, "change") : mq.addListener.bind(mq))(() => drawRollStatic());
}

/* ------------------------------------------------------------ chord sheet */

let barCells = [];
let currentBar = -1;

function renderSheet() {
  const root = $("sheet");
  root.innerHTML = "";
  barCells = [];
  currentBar = -1;
  const bq = song.bar_quarters;
  for (const sec of song.sections) {
    const firstBar = Math.round(sec.start / bq) + 1;
    const nbars = Math.ceil(sec.bars - EPS);
    const card = document.createElement("div");
    card.className = "sec-card";
    card.style.setProperty("--sec", `var(${SECTION_COLOR[sec.kind]})`);
    const h = document.createElement("h3");
    h.textContent = sec.label;
    const sub = document.createElement("span");
    sub.textContent = `bars ${firstBar}–${firstBar + nbars - 1}`;
    h.appendChild(sub);
    card.appendChild(h);
    const grid = document.createElement("div");
    grid.className = "bars";
    for (let b = 0; b < nbars; b++) {
      const bs = sec.start + b * bq;
      const cell = document.createElement("button");
      cell.type = "button";
      cell.className = "bar";
      cell.setAttribute("aria-label", `Play from bar ${firstBar + b}`);
      const chords = sec.chords.filter((c) => c.start >= bs - EPS && c.start < bs + bq - EPS);
      if (chords.length) {
        for (const c of chords) {
          const d = document.createElement("span");
          d.className = "chord";
          d.innerHTML = `<span class="sym"></span><span class="rn"></span>`;
          d.firstChild.textContent = pretty(c.symbol);
          d.lastChild.textContent = pretty(c.roman);
          cell.appendChild(d);
        }
      } else {
        const held = document.createElement("span");
        held.className = "held";
        held.textContent = "—";
        held.title = "Chord continues";
        cell.appendChild(held);
      }
      const num = document.createElement("span");
      num.className = "num";
      num.textContent = firstBar + b;
      cell.appendChild(num);
      cell.addEventListener("click", () => player.seek(bs));
      grid.appendChild(cell);
      barCells[firstBar + b - 1] = cell;
    }
    card.appendChild(grid);
    root.appendChild(card);
  }
  updatePosition();
}

function highlightBar(index) {
  if (index === currentBar) return;
  if (barCells[currentBar]) barCells[currentBar].classList.remove("now");
  currentBar = index;
  if (barCells[index]) barCells[index].classList.add("now");
}

/* ------------------------------------------------------------ wiring */

function wireTransport() {
  $("play").addEventListener("click", () => player.toggle());
  $("rewind").addEventListener("click", () => player.seek(0));
  $("stop").addEventListener("click", () => player.stop());
  $("download").addEventListener("click", downloadMidi);
  for (const id of TRACKS.map((name) => `track${name}`)) {
    $(id).addEventListener("change", () => { player.applyTracks(); drawRollStatic(); });
  }
  $("loop").addEventListener("change", () => { if (player.playing) player.play(player.now()); });
  document.addEventListener("keydown", (e) => {
    const tag = e.target.tagName;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(tag)) return;
    if (e.code === "Escape") { e.preventDefault(); player.stop(); return; }
    if (tag === "BUTTON") return; // Space would also click the focused button
    if (e.code === "Space") { e.preventDefault(); player.toggle(); }
    if (e.code === "Home") { e.preventDefault(); player.seek(0); }
  });
}

async function init() {
  try {
    const r = await fetch("/api/options");
    OPTS = await r.json();
  } catch (e) {
    showError("Can't reach the composer server. Is `python3 -m music_composer.ui` still running?");
    return;
  }
  params = initialParams(Object.assign(loadSettings(), linkParams()));
  if (location.search) history.replaceState(null, "", location.pathname); // applied; a reload keeps your later changes
  buildControls();
  wireTransport();
  updatePlayButton();
  await compose();
}

init();
