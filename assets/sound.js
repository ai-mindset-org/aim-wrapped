/* AIM Wrapped · бумага, механические щелчки, подложка из аккордов, комната (реверб) и финальный аккорд */
const SoundContext = window.AudioContext || window.webkitAudioContext;
// Автотесты (Playwright, WebKit) звук не выводят: WebKit на macOS не слушает --mute-audio.
const ROBOT = typeof navigator !== 'undefined' && navigator.webdriver === true;
const SOUND_PREF = 'aim-personal-wrapped-sound-v1';

function createSound(allowed, muted = false) {
  const available = allowed && Boolean(SoundContext);
  let preference = !muted;
  let ctx, master, compressor, scene, noiseBuffer, resuming, silentAudio, wet, bedBus, bed, revision = 0, voices = 0;
  if (available) {
    try { preference = preference && sessionStorage.getItem(SOUND_PREF) !== '0'; } catch {}
  }

  function prepare() {
    if (!available || !preference) return false;
    try {
      if (!ctx) {
        ctx = new SoundContext();
        master = ctx.createGain();
        master.gain.value = ROBOT ? 0 : 0.72; // v0.7.2: тише и мягче, по отзыву команды
        compressor = ctx.createDynamicsCompressor();
        compressor.threshold.value = -14;
        compressor.ratio.value = 4;
        master.connect(compressor).connect(ctx.destination);
        // Комната: короткий хвост из затухающего шума, общий для щелчков и подложки.
        wet = ctx.createGain();
        wet.gain.value = 0.26;
        const room = ctx.createConvolver();
        room.buffer = impulse(1.8, 2.8);
        wet.connect(room).connect(master);
        bedBus = ctx.createGain();
        bedBus.connect(master);
        bedBus.connect(wet);
      }
      return true;
    } catch { return false; }
  }

  function unlock() {
    if (!prepare()) return;
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch {}
    try {
      if (!silentAudio) {
        silentAudio = document.createElement('audio');
        silentAudio.src = 'data:audio/wav;base64,UklGRkQDAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YSADAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgA==';
        silentAudio.loop = true; silentAudio.playsInline = true; silentAudio.volume = ROBOT ? 0 : 0.001; silentAudio.muted = ROBOT;
        silentAudio.hidden = true; document.body.append(silentAudio);
      }
      silentAudio.play()?.catch(() => {});
    } catch {}
    if (ctx.state === 'running') return;
    resuming ||= ctx.resume().catch(() => {}).finally(() => { resuming = null; });
    return resuming;
  }

  function impulse(seconds, decay) {
    const rate = ctx.sampleRate, length = Math.floor(rate * seconds), buffer = ctx.createBuffer(2, length, rate);
    for (let c = 0; c < 2; c++) {
      const data = buffer.getChannelData(c);
      for (let i = 0; i < length; i++) data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / length, decay);
    }
    return buffer;
  }

  // Подложка: тихий аккорд на каждый экран, переход между аккордами за секунду.
  const CHORDS = [
    [220, 261.63, 329.63], [174.61, 220, 261.63], [196, 246.94, 293.66], [164.81, 196, 246.94],
    [146.83, 174.61, 220], [174.61, 220, 293.66], [196, 246.94, 329.63], [220, 277.18, 329.63]
  ];
  function bedStop(fade = 0.9) {
    if (!bed) return;
    const old = bed, t = ctx.currentTime;
    bed = null;
    old.gain.cancelScheduledValues(t);
    old.gain.setTargetAtTime(0.0001, t, fade / 3);
    setTimeout(() => { old.oscs.forEach(o => { try { o.stop(); } catch {} }); old.disconnect(); }, fade * 1000 + 500);
  }
  function pad(index, final = false) {
    if (!preference || !ctx || ctx.state !== 'running') return;
    bedStop();
    const t = ctx.currentTime, gain = ctx.createGain(), filter = ctx.createBiquadFilter();
    const lfo = ctx.createOscillator(), depth = ctx.createGain();
    filter.type = 'lowpass';
    filter.frequency.value = final ? 1100 : 720;
    filter.Q.value = 0.5;
    lfo.frequency.value = 0.07;
    depth.gain.value = 240;
    lfo.connect(depth).connect(filter.frequency);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(final ? 0.03 : 0.02, t + 1.4);
    filter.connect(gain).connect(bedBus);
    const chord = final ? [196, 246.94, 293.66, 392] : CHORDS[index % CHORDS.length];
    const oscs = [lfo];
    chord.forEach((hz, i) => [-7, 7].forEach(cents => {
      const osc = ctx.createOscillator();
      osc.type = i ? 'sine' : 'triangle';
      osc.frequency.value = i ? hz : hz / 2;
      osc.detune.value = cents;
      osc.connect(filter);
      osc.start(t);
      oscs.push(osc);
    }));
    lfo.start(t);
    gain.oscs = oscs;
    bed = gain;
  }

  function clear() {
    revision++;
    if (!scene) return;
    const previous = scene;
    scene = null;
    previous.gain.setTargetAtTime(0, ctx.currentTime, 0.004);
    setTimeout(() => previous.disconnect(), 30);
  }

  function setEnabled(value, persist = true) {
    if (!available) return;
    preference = value;
    if (preference) unlock();
    else { clear(); if (ctx) bedStop(0.25); silentAudio?.pause(); }
    if (persist) { try { sessionStorage.setItem(SOUND_PREF, preference ? '1' : '0'); } catch {} }
  }

  function voice(node, time, duration, volume, attack) {
    voices++;
    const envelope = ctx.createGain();
    envelope.gain.setValueAtTime(0.0001, time);
    envelope.gain.exponentialRampToValueAtTime(volume * 2, time + attack);
    envelope.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    // Лёгкая стереопанорама: щелчки расходятся по сторонам и не сидят в одной точке.
    let pan = null;
    if (ctx.createStereoPanner) {
      pan = ctx.createStereoPanner();
      pan.pan.value = (Math.random() * 2 - 1) * 0.38;
      envelope.connect(pan).connect(scene);
    } else envelope.connect(scene);
    node.onended = () => { envelope.disconnect(); pan?.disconnect(); };
    return envelope;
  }

  function noise(time, duration, volume, from, to, attack = 0.006) {
    if (!noiseBuffer) {
      noiseBuffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      const samples = noiseBuffer.getChannelData(0);
      for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
    }
    const source = ctx.createBufferSource(), filter = ctx.createBiquadFilter();
    source.buffer = noiseBuffer;
    filter.type = 'bandpass';
    filter.Q.value = 0.65;
    filter.frequency.setValueAtTime(from, time);
    filter.frequency.exponentialRampToValueAtTime(to, time + duration);
    source.connect(filter).connect(voice(source, time, duration, volume, attack));
    source.start(time, Math.random() * (noiseBuffer.duration - duration), duration);
  }

  function tone(time, duration, volume, from, to = from, type = 'sine', attack = 0.004) {
    const oscillator = ctx.createOscillator();
    oscillator.type = type;
    oscillator.frequency.setValueAtTime(from, time);
    oscillator.frequency.exponentialRampToValueAtTime(to, time + duration);
    oscillator.connect(voice(oscillator, time, duration, volume, attack));
    oscillator.start(time);
    oscillator.stop(time + duration);
  }

  const effects = {
    boot: t => {
      noise(t, 0.54, 0.13, 2300, 620, 0.06);
      [523, 659, 784, 1047].forEach((hz, i) =>
        tone(t + i * 0.07, 0.55, 0.075, hz, hz, i ? 'sine' : 'triangle', 0.038));
    },
    branch: (t, i) => {
      const pitch = [440, 495, 554, 587, 659][i % 5];
      tone(t, 0.080, 0.043, pitch, pitch * .96, 'triangle');
      noise(t, 0.045, 0.040, 1720, 860);
    },
    tap: t => tone(t, 0.10, 0.085, 525, 240, 'triangle'),
    paper: t => {
      noise(t, 0.5, 0.16, 2450, 520, 0.05);
      tone(t + 0.02, 0.2, 0.05, 118, 54, 'sine', 0.012);
    },
    tear: t => {
      noise(t, 0.32, 0.18, 3650, 920, 0.025);
      noise(t + 0.07, 0.22, 0.10, 2900, 410, 0.012);
      tone(t + 0.03, 0.18, 0.045, 104, 50, 'sine', 0.01);
    },
    land: t => {
      [1046.5, 1568, 2093, 3136].forEach((hz, i) =>
        tone(t + i * 0.014, 1.1 - i * 0.22, 0.05 / (i + 1), hz, hz * .998, 'sine', 0.003));
      tone(t, 0.22, 0.07, 140, 62, 'sine', 0.004);
    },
    slap: t => {
      noise(t, 0.095, 0.19, 2150, 420);
      tone(t, 0.075, 0.105, 145, 58);
    },
    stamp: t => {
      noise(t, 0.17, 0.18, 990, 260);
      tone(t, 0.14, 0.23, 104, 45, 'triangle');
    },
    tick: (t, i) => tone(t, 0.045, 0.066, 690 + i * 57, 530 + i * 57, 'triangle'),
    type: (t, i) => noise(t, 0.045, 0.15, 1950 + (i % 3) * 410, 830),
    grow: (t, i) => {
      const base = 125 + i * 21;
      tone(t, 0.23, 0.080, base, base * 2, 'triangle', 0.047);
      noise(t, 0.15, 0.044, 650, 1910, 0.024);
    },
    brush: (t, i) => noise(t, 0.15, 0.14, 1000 + (i % 3) * 440, 510, 0.024),
    drop: (t, i) => {
      noise(t, 0.083, 0.13, 1440, 620);
      tone(t, 0.12, 0.084, 215 + (i % 4) * 37, 87, 'triangle');
    },
    glyph: (t, i) => {
      const pitch = [330, 392, 440, 495, 587][i % 5];
      tone(t, 0.095, 0.076, pitch, pitch * .96, 'triangle');
      noise(t, 0.042, 0.046, 2150, 1380);
    },
    chord: t => {
      [98, 196, 246.94, 293.66, 392, 493.88, 587.33, 783.99].forEach((hz, i) =>
        tone(t + i * 0.055, 1.9 - i * 0.12, i < 2 ? 0.08 : 0.055, hz, hz, i < 2 ? 'triangle' : 'sine', 0.02));
      noise(t, 0.9, 0.05, 5200, 1800, 0.2);
    }
  };

  function cue(effect, index = 0) {
    if (!preference || !ctx) return;
    if (ctx.state !== 'running') {
      const requested = performance.now(), version = revision;
      resuming?.then(() => {
        if (ctx.state === 'running' && version === revision && (effect === 'boot' || performance.now() - requested < 140)) {
          cue(effect, index);
        }
      });
      return;
    }
    if (!scene) {
      scene = ctx.createGain();
      scene.connect(master);
      scene.connect(wet);
    }
    effects[effect](ctx.currentTime, index);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { silentAudio?.pause(); if (ctx) bedStop(0.2); }
    else if (preference && ctx) unlock();
  });

  function bedFor(index, final = false) {
    if (!preference || !ctx) return;
    if (ctx.state === 'running') return pad(index, final);
    resuming?.then(() => { if (ctx.state === 'running' && preference) pad(index, final); });
  }

  return {
    available, prepare, unlock, setEnabled, clear, cue, bed: bedFor,
    get enabled() { return available && preference; },
    get running() { return ctx?.state === 'running'; },
    get debug() { return { voices, state: ctx?.state || 'uninitialized', compressor: Boolean(compressor), audioSession: navigator.audioSession?.type || null }; }
  };
}

const branches = {
  cover: [['.cover-figure', 'glyph'], ['.cv-title', 'brush']],
  timeline: [['.month-index [data-art-cue]', 'glyph', 2]],
  receipt: [['.receipt-grid li', 'brush', 2]],
  matrix: [['.calendar-group', 'grow']],
  clock: [['.clock-tick', 'type', 4]],
  dna: [['.dna-row', 'type']],
  bars: [['[data-a=grow]', 'grow']],
  results: [['.facts li', 'brush', 2]],
  persona: [['.letter-tile', 'drop', 2]],
  share: [['.summary-art', 'glyph']],
  team: [['.tb-bar', 'brush'], ['.team-months i', 'grow', 3], ['.team-records li', 'type']],
};

const delay = el => parseFloat(el.style.getPropertyValue('--d')) || Number(el.dataset.t) || 0;

function slideCues(el, type, final, at, cue) {
  const timed = (selector, effect, every = 1) => {
    el.querySelectorAll(selector).forEach((node, i) => {
      if (i % every === 0) at(delay(node), () => cue(effect, i));
    });
  };
  timed('[data-a=slap]', 'slap');
  timed('[data-a=stamp]', 'stamp');
  for (const [selector, effect, every] of branches[type] || []) timed(selector, effect, every);

  // Четыре тика за весь разгон, даже если на экране несколько счетчиков.
  const count = el.querySelector('[data-count]');
  if (count) [0, 210, 510, 1040].forEach((ms, i) =>
    at(Number(count.dataset.d) + ms, () => cue('tick', i)));
  el.querySelectorAll('[data-type]').forEach(node => {
    const step = Number(node.dataset.step || 22), interval = Math.ceil(82 / step);
    for (let i = 1; i <= node.dataset.type.length; i += interval) {
      at(Number(node.dataset.d) + i * step, () => cue('type', i));
    }
  });
  if (final) {
    const mark = el.querySelector('.tix-cap');
    at(mark ? delay(mark) : 900, () => cue('chord'));
  }
}
