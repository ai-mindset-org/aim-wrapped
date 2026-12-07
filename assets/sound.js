/* AIM Wrapped · бумага, механические щелчки и финальный аккорд */
const Audio = window.AudioContext || window.webkitAudioContext;
const SOUND_SESSION_SETTING = 'aim-wrapped-sound-v2';
try { localStorage.removeItem('aim-wrapped-sound'); } catch {}

function createSound(allowed) {
  const available = allowed && Boolean(Audio);
  let preference = true;
  let ctx, master, compressor, scene, noiseBuffer, resuming, silentAudio, revision = 0, voices = 0;
  if (available) {
    try { preference = sessionStorage.getItem(SOUND_SESSION_SETTING) !== '0'; } catch {}
  }

  function prepare() {
    if (!available || !preference) return false;
    try {
      if (!ctx) {
        ctx = new Audio();
        master = ctx.createGain();
        master.gain.value = 0.9;
        compressor = ctx.createDynamicsCompressor();
        compressor.threshold.value = -14;
        compressor.ratio.value = 4;
        master.connect(compressor).connect(ctx.destination);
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
        silentAudio.loop = true; silentAudio.playsInline = true; silentAudio.volume = 0.001;
        silentAudio.hidden = true; document.body.append(silentAudio);
      }
      silentAudio.play()?.catch(() => {});
    } catch {}
    if (ctx.state === 'running') return;
    resuming ||= ctx.resume().catch(() => {}).finally(() => { resuming = null; });
    return resuming;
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
    else { clear(); silentAudio?.pause(); }
    if (persist) { try { sessionStorage.setItem(SOUND_SESSION_SETTING, preference ? '1' : '0'); } catch {} }
  }

  function voice(node, time, duration, volume, attack) {
    voices++;
    const envelope = ctx.createGain();
    envelope.gain.setValueAtTime(0.0001, time);
    envelope.gain.exponentialRampToValueAtTime(volume * 2, time + attack);
    envelope.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    envelope.connect(scene);
    node.onended = () => envelope.disconnect();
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
    paper: t => noise(t, 0.46, 0.18, 2450, 620, 0.038),
    tear: t => {
      noise(t, 0.32, 0.18, 3650, 920, 0.025);
      noise(t + 0.07, 0.22, 0.10, 2900, 410, 0.012);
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
    chord: t => [196, 246.94, 293.66, 392].forEach((hz, i) => {
      for (const pitch of [hz, hz * 2]) tone(t + i * 0.035, 0.59 - i * 0.05, 0.09, pitch, pitch, i ? 'sine' : 'triangle', 0.028);
    })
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
    }
    effects[effect](ctx.currentTime, index);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) silentAudio?.pause();
    else if (preference && ctx) unlock();
  });

  return {
    available, prepare, unlock, setEnabled, clear, cue,
    get enabled() { return available && preference; },
    get running() { return ctx?.state === 'running'; },
    get debug() { return { voices, state: ctx?.state || 'uninitialized', compressor: Boolean(compressor), audioSession: navigator.audioSession?.type || null }; }
  };
}

const branches = {
  cover: [['.cover-logo', 'glyph'], ['.cv-title', 'brush']],
  note: [['.w', 'type', 5], ['[data-draw]', 'brush']],
  versus: [['.vs-row', 'brush'], ['[data-draw]', 'brush']],
  big: [['.huge.txt', 'drop']],
  timeline: [['.lab-reel [data-art-cue]', 'glyph', 2]],
  grid4: [['[data-a=flip]', 'brush']],
  stairs: [['[data-a=grow]', 'grow']],
  cloud: [['.cl-title', 'brush', 2]],
  bars: [['[data-a=grow]', 'grow']],
  hill: [['.tok', 'drop'], ['.file-hill [data-art-cue]', 'type']],
  quotes: [['.q', 'drop']],
  cta: [['.finish-logo', 'glyph'], ['.tix-i', 'brush']],
  shrink: [['.sh-long .drop', 'type', 2], ['.sh-res', 'drop']],
  tree: [['.tr-l', 'type', 2], ['.tr-flat', 'brush'], ['.tr-bar', 'stamp']],
  sign: [['.code-sign [data-art-cue]', 'glyph']],
  metrics: [['.glyph-column', 'grow', 2]],
  harness: [['.glyph-column', 'grow', 3], ['.harness-tree [data-art-cue]', 'type', 3]],
  results: [['.facts li', 'brush', 2]],
  people: [['.art-score', 'drop']],
  oborot: [['.oborot-card', 'drop'], ['.oborot-art [data-art-cue]', 'glyph']]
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
