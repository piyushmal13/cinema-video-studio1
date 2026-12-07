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
 */
export function keyframeValue(
  keyframes: readonly CraftKeyframe[] | undefined,
  property: KeyframeProperty,
  atSec: number,
  fallback = 0,
): number {
  if (!keyframes || keyframes.length === 0) return fallback;
  const tweens = keyframes
    .filter((item) => item.property === property)
    .slice()
    .sort((a, b) => a.atSec - b.atSec);
  if (tweens.length === 0) return fallback;

  let value = tweens[0].from;
  for (const item of tweens) {
    const start = item.atSec;
    const duration = Math.max(0.001, item.durationSec || 0.3);
    if (atSec < start) break;
    if (atSec >= start + duration) {
      value = item.to;
      continue;
    }
    const progress = (atSec - start) / duration;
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

/** Resolve all animated properties for one scene at an absolute time. */
export function craftTransform(
  craft: SceneCraft | undefined,
  atSec: number,
): CraftTransform {
  if (!craft) return IDENTITY_TRANSFORM;
  const k = craft.keyframes;
  return {
    scale: keyframeValue(k, 'scale', atSec, 1),
    x: keyframeValue(k, 'x', atSec, 0),
    y: keyframeValue(k, 'y', atSec, 0),
    rotate: keyframeValue(k, 'rotate', atSec, 0),
    opacity: keyframeValue(k, 'opacity', atSec, 1),
  };
}

/** How far a word reveal has progressed, used by kinetic typography. */
export function wordRevealProgress(
  craft: SceneCraft | undefined,
  atSec: number,
  wordIndex: number,
): number {
  const hits = craft?.typography?.wordHits ?? [];
  if (hits.length === 0) return 1;
  const hit = hits[Math.min(wordIndex, hits.length - 1)];
  return ease('easeOutBack', (atSec - hit) / 0.28);
}
