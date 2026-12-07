/* AI Mindset Wrapped · бумага, механические щелчки и финальный аккорд */
const Audio = window.AudioContext || window.webkitAudioContext;
const STORAGE_KEY = 'aim-wrapped-sound';

function createSound(allowed) {
  let enabled = false, preference = true;
  let ctx, master, scene, noiseBuffer, resuming, revision = 0;
  if (allowed && Audio) {
    try { preference = localStorage.getItem(STORAGE_KEY) !== '0'; } catch {}
  }

  function unlock() {
    if (!allowed || !Audio || !preference) return;
    try {
      if (!ctx) {
        ctx = new Audio();
        master = ctx.createGain();
        master.gain.value = 0.38;
        master.connect(ctx.destination);
      }
      if (ctx.state !== 'running' && !resuming) {
        resuming = ctx.resume().catch(() => {}).finally(() => { resuming = null; });
      }
      enabled = true;
    } catch {}
  }

  function clear() {
    revision++;
    if (!scene) return;
    const previous = scene;
    scene = null;
    previous.gain.setTargetAtTime(0, ctx.currentTime, 0.004);
    setTimeout(() => previous.disconnect(), 30);
  }

  function toggle() {
    if (!allowed || !Audio) return;
    preference = !enabled;
    if (preference) unlock();
    else { enabled = false; clear(); }
    try { localStorage.setItem(STORAGE_KEY, preference ? '1' : '0'); } catch {}
  }

  function voice(node, time, duration, volume, attack) {
    const envelope = ctx.createGain();
    envelope.gain.setValueAtTime(0.0001, time);
    envelope.gain.exponentialRampToValueAtTime(volume, time + attack);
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
    chord: t => [196, 246.94, 293.66, 392].forEach((hz, i) =>
      tone(t + i * 0.035, 0.59 - i * 0.05, 0.09, hz, hz, i ? 'sine' : 'triangle', 0.028))
  };

  function cue(effect, index = 0) {
    if (!enabled) return;
    if (ctx.state !== 'running') {
      const requested = performance.now(), version = revision;
      resuming?.then(() => {
        if (ctx.state === 'running' && version === revision && performance.now() - requested < 140) cue(effect, index);
      });
      return;
    }
    if (!scene) {
      scene = ctx.createGain();
      scene.connect(master);
    }
    effects[effect](ctx.currentTime, index);
  }

  return { unlock, toggle, clear, cue, get enabled() { return enabled; }, available: allowed && Boolean(Audio) };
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
