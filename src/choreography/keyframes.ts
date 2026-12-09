/**
 * Renderer-side implementation of the keyframe contract produced by
 * scripts/viral_craft.py. Keeping the curves identical on both sides means the
 * edit plan written into video_data.json is the edit the viewer actually sees.
 */

export type EasingName =
  | 'easeOutCubic'
  | 'easeInCubic'
  | 'easeInOutCubic'
  | 'easeOutExpo'
  | 'easeOutBack'
  | 'snap'
  | 'linear';

export type KeyframeProperty = 'scale' | 'opacity' | 'x' | 'y' | 'rotate';

export interface CraftKeyframe {
  atSec: number;
  durationSec: number;
  property: KeyframeProperty;
  from: number;
  to: number;
  easing: EasingName | string;
  label: string;
}

export interface TypographyCraft {
  mode: 'word_by_word' | 'stagger_burst' | 'resolve';
  accentWord: number;
  wordHits: number[];
}

export type InterruptStyle =
  | 'flash' | 'wipe' | 'shake' | 'hold' | 'scale_pop'
  | 'object_pop' | 'particle_wipe' | 'whip_pan' | 'masked_reveal';

export interface PatternInterrupt {
  atSec: number;
  style: InterruptStyle;
  intensity: number;
  durationSec: number;
}

export interface SceneCraft {
  role: 'hook' | 'setup' | 'turn' | 'proof' | 'payoff';
  easing: string;
  entryScale: number;
  keyframes: CraftKeyframe[];
  interrupt: PatternInterrupt | null;
  /** Secondary retention resets (hook window, middle, final turn). */
  resets?: PatternInterrupt[];
  typography: TypographyCraft;
  loopRhyme: boolean;
  captionInterrupt?: {
    atSec: number;
    durationSec: number;
    line: string;
  };
  shotSize: string;
  cameraMotion: string;
}

const clamp01 = (value: number): number => Math.min(1, Math.max(0, value));

export const KEYFRAME_PROPERTIES: readonly KeyframeProperty[] = [
  'scale', 'opacity', 'x', 'y', 'rotate',
];

const isFiniteNumber = (value: unknown): value is number =>
  typeof value === 'number' && Number.isFinite(value);

export function ease(name: string, progress: number): number {
  const t = clamp01(progress);
  switch (name) {
    case 'linear':
      return t;
    case 'snap':
      return t >= 0.5 ? 1 : 0;
    case 'easeInCubic':
      return t * t * t;
    case 'easeInOutCubic':
      return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    case 'easeOutExpo':
      return t >= 1 ? 1 : 1 - Math.pow(2, -10 * t);
    case 'easeOutBack': {
      const overshoot = 1.70158;
      return 1 + (overshoot + 1) * Math.pow(t - 1, 3) + overshoot * Math.pow(t - 1, 2);
    }
    case 'easeOutCubic':
    default:
      return 1 - Math.pow(1 - t, 3);
  }
}

/**
 * Interpolate a property at an absolute time. Later tweens override earlier
 * ones, so a beat punch or pattern interrupt wins over the ambient drift.
 *
 * A malformed entry (NaN time, zero duration) can never produce a NaN frame:
 * such entries are ignored and the last valid value is kept.
 */
export function keyframeValue(
  keyframes: readonly CraftKeyframe[] | undefined,
  property: KeyframeProperty,
  atSec: number,
  fallback = 0,
): number {
  if (!keyframes || keyframes.length === 0) return fallback;
  const time = isFiniteNumber(atSec) ? atSec : 0;
  const tweens = keyframes
    .filter((item) =>
      item.property === property
      && isFiniteNumber(item.atSec)
      && isFiniteNumber(item.from)
      && isFiniteNumber(item.to)
      && isFiniteNumber(item.durationSec)
      && item.durationSec > 0
    )
    .slice()
    .sort((a, b) => a.atSec - b.atSec);
  if (tweens.length === 0) return fallback;

  let value = tweens[0].from;
  for (const item of tweens) {
    const start = item.atSec;
    const duration = Math.max(0.001, item.durationSec || 0.3);
    if (time < start) break;
    if (time >= start + duration) {
      value = item.to;
      continue;
    }
    const progress = (time - start) / duration;
    const eased = ease(item.easing, progress);
    return item.from + (item.to - item.from) * eased;
  }
  return value;
}

export interface CraftTransform {
  scale: number;
  x: number;
  y: number;
  rotate: number;
  opacity: number;
}

export const IDENTITY_TRANSFORM: CraftTransform = {
  scale: 1,
  x: 0,
  y: 0,
  rotate: 0,
  opacity: 1,
};

/**
 * Resolve all animated properties for one scene at an absolute time.
 * Values are clamped to a range that can never flip, invert or black out a
 * frame, whatever the authored plan contains.
 */
export function craftTransform(
  craft: SceneCraft | undefined,
  atSec: number,
): CraftTransform {
  if (!craft) return IDENTITY_TRANSFORM;
  const k = craft.keyframes;
  const scale = keyframeValue(k, 'scale', atSec, 1);
  const rotate = keyframeValue(k, 'rotate', atSec, 0);
  return {
    scale: Number.isFinite(scale) ? Math.min(1.45, Math.max(0.7, scale)) : 1,
    x: keyframeValue(k, 'x', atSec, 0),
    y: keyframeValue(k, 'y', atSec, 0),
    rotate: Number.isFinite(rotate) ? Math.min(12, Math.max(-12, rotate)) : 0,
    opacity: clamp01(keyframeValue(k, 'opacity', atSec, 1)),
  };
}

const splitWords = (headline?: string): string[] =>
  String(headline ?? '').trim().split(/\s+/).filter(Boolean);

const hashInt = (...parts: Array<string | number>): number => {
  let hash = 2166136261;
  for (const part of parts) {
    const text = String(part);
    for (let index = 0; index < text.length; index += 1) {
      hash ^= text.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
  }
  return Math.abs(hash);
};

/** Camera grammar -> entry scale, identical to scripts/viral_craft.py. */
const ENTRY_SCALE: Record<string, number> = {
  zoom_in: 1.10,
  zoom_out: 0.93,
  dolly_push: 1.07,
  pan_left: 1.04,
  pan_right: 1.04,
  tilt_up: 1.05,
  tilt_down: 1.05,
  drift_diagonal: 1.06,
  handheld: 1.03,
  static: 1.015,
};

/** Drop entries that cannot be rendered, and normalise the rest. */
export function sanitizeKeyframes(
  keyframes: readonly CraftKeyframe[] | undefined,
): CraftKeyframe[] {
  if (!keyframes) return [];
  return keyframes
    .filter((item) =>
      Boolean(item)
      && KEYFRAME_PROPERTIES.includes(item.property)
      && isFiniteNumber(item.atSec) && item.atSec >= 0
      && isFiniteNumber(item.from)
      && isFiniteNumber(item.to)
      && isFiniteNumber(item.durationSec) && item.durationSec > 0,
    )
    // An authored plan may still contain a whole-scene fade from black. Drop
    // that tween rather than render a black frame at the cut; the scene then
    // starts at full opacity.
    .filter((item) => !(item.property === 'opacity' && item.from <= 0))
    .map((item) => ({
      atSec: item.atSec,
      durationSec: Math.min(10, Math.max(0.02, item.durationSec)),
      property: item.property,
      from: item.from,
      to: item.to,
      easing: typeof item.easing === 'string' && item.easing ? item.easing : 'easeOutCubic',
      label: typeof item.label === 'string' ? item.label : 'tween',
    }))
    .sort((a, b) => a.atSec - b.atSec);
}

/** A sanitised copy of an authored plan, or undefined when unusable. */
export function sanitizeCraft(craft: SceneCraft | undefined): SceneCraft | undefined {
  if (!craft || typeof craft !== 'object') return undefined;
  const keyframes = sanitizeKeyframes(craft.keyframes);
  if (keyframes.length === 0) return undefined;
  return {
    ...craft,
    keyframes,
    typography: {
      mode: craft.typography?.mode ?? 'word_by_word',
      accentWord: isFiniteNumber(craft.typography?.accentWord) ? craft.typography.accentWord : 0,
      wordHits: Array.isArray(craft.typography?.wordHits)
        ? craft.typography.wordHits.filter((hit) => isFiniteNumber(hit) && hit >= 0)
        : [],
    },
    resets: Array.isArray(craft.resets) ? craft.resets : [],
  };
}

export function roleFor(index: number, count: number): SceneCraft['role'] {
  if (index === 0) return 'hook';
  if (count > 1 && index === count - 1) return 'payoff';
  const position = index / Math.max(1, count - 1);
  if (position < 0.4) return 'setup';
  if (position < 0.72) return 'turn';
  return 'proof';
}

export interface CraftSceneInput {
  startSec: number;
  endSec: number;
  headline?: string;
  cameraMotion?: string;
  craft?: SceneCraft;
}

/**
 * Build the same keyframe grammar when a production arrives without an edit
 * plan (older video_data.json, a hand-written scene list or a degraded run).
 * Without this, a scene rendered as a frozen card even though the studio
 * advertises motion design.
 */
export function authoredCraft(
  scene: CraftSceneInput,
  index: number,
  count: number,
): SceneCraft {
  const start = isFiniteNumber(scene.startSec) ? Math.max(0, scene.startSec) : 0;
  const rawEnd = isFiniteNumber(scene.endSec) ? scene.endSec : start + 4;
  const end = Math.max(start + 0.6, rawEnd);
  const duration = end - start;
  const role = roleFor(index, count);
  const seed = hashInt(index, scene.headline ?? '', count);
  const motion = scene.cameraMotion ?? 'static';
  const entryScale = ENTRY_SCALE[motion] ?? 1.04;
  const words = splitWords(scene.headline);
  const wordHits = words.map((_, wordIndex) =>
    start + 0.12 + (wordIndex * Math.min(duration * 0.55, 1.4)) / Math.max(1, words.length)
  );
  const tweens: CraftKeyframe[] = [];
  const add = (
    atSec: number,
    property: KeyframeProperty,
    from: number,
    to: number,
    easing: EasingName,
    label: string,
    durationSec: number,
  ) => tweens.push({ atSec, durationSec, property, from, to, easing, label });

  add(start, 'scale', role === 'hook' ? entryScale + 0.04 : entryScale, 1,
    role === 'hook' ? 'easeOutBack' : 'easeOutCubic', 'entry', role === 'hook' ? 0.3 : 0.42);
  // No opacity reveal: it would open every scene on a fully black frame.
  // Entry motion comes from the scale overshoot; cuts stay hard.

  let driftX = 0;
  let driftY = 0;
  if (motion === 'pan_left' || motion === 'drift_diagonal') driftX = -0.018;
  else if (motion === 'pan_right') driftX = 0.018;
  if (motion === 'tilt_up' || motion === 'drift_diagonal') driftY = -0.012;
  else if (motion === 'tilt_down') driftY = 0.012;
  const driftEasing: EasingName = motion === 'handheld' ? 'linear' : 'easeInOutCubic';
  add(start, 'x', 0, driftX, driftEasing, 'camera_drift', duration);
  add(start, 'y', 0, driftY, driftEasing, 'camera_drift', duration);

  const punchAt = start + duration * (0.45 + (seed % 20) / 100);
  if (punchAt > start + 0.3 && punchAt < end - 0.3) {
    const punchScale = 1.025 + (seed % 5) * 0.005;
    add(punchAt - 0.1, 'scale', 1, punchScale, 'snap', 'punch_in', 0.1);
    add(punchAt, 'scale', punchScale, 1, 'snap', 'punch_out', 0.22);
  }

  // The closing shot gets no exit rise, so it can loop back to the hook.
  if (role !== 'payoff') {
    add(end - 0.16, 'scale', 1, 1.012, 'easeInCubic', 'exit', 0.16);
  }

  return {
    role,
    easing: 'easeOutCubic',
    entryScale,
    keyframes: tweens,
    interrupt: null,
    resets: [],
    typography: {
      mode: role === 'hook' ? 'stagger_burst' : role === 'payoff' ? 'resolve' : 'word_by_word',
      accentWord: words.length ? seed % words.length : 0,
      wordHits,
    },
    loopRhyme: role === 'payoff',
    shotSize: '',
    cameraMotion: motion,
  };
}

/**
 * The renderer's single entry point: a valid authored plan when one exists,
 * otherwise a deterministic plan with the same grammar for this scene.
 */
export function resolveSceneCraft(
  scene: CraftSceneInput,
  index: number,
  count: number,
): SceneCraft {
  const clean = sanitizeCraft(scene.craft);
  const fallback = authoredCraft(scene, index, count);
  if (!clean) return fallback;
  const words = splitWords(scene.headline);
  if (words.length > clean.typography.wordHits.length) {
    const start = isFiniteNumber(scene.startSec) ? scene.startSec : fallback.keyframes[0]?.atSec ?? 0;
    clean.typography.wordHits = fallback.typography.wordHits.map((_, wordIndex) =>
      start + 0.12 + wordIndex * 0.16
    ).slice(0, words.length);
  }
  return clean;
}

/**
 * How far a word reveal has progressed, used by kinetic typography.
 *
 * The three authored modes get different motion signatures: a hook bursts
 * faster, a body line reveals word by word, and a payoff resolves as one
 * block so the closing line lands together.
 */
export function wordRevealProgress(
  craft: SceneCraft | undefined,
  atSec: number,
  wordIndex: number,
): number {
  const hits = craft?.typography?.wordHits ?? [];
  if (hits.length === 0) return 1;
  const mode = craft?.typography?.mode ?? 'word_by_word';
  const hit = mode === 'resolve'
    ? hits[0] + wordIndex * 0.03
    : hits[Math.min(wordIndex, hits.length - 1)];
  const duration = mode === 'stagger_burst' ? 0.2 : mode === 'resolve' ? 0.45 : 0.28;
  // easeOutBack overshoots past 1 by design; a reveal progress is clamped so a
  // word never gets a negative opacity or an over-scaled filter value.
  return clamp01(ease(mode === 'resolve' ? 'easeOutExpo' : 'easeOutBack', (atSec - hit) / duration));
}
