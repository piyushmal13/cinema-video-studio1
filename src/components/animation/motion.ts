/** Small deterministic motion helpers used by the character engine. */

export const clamp01 = (value: number): number =>
  Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;

/** Fast start, long settle: the house curve for anything that lands on a cut. */
export const expoOut = (t: number): number =>
  t >= 1 ? 1 : 1 - Math.pow(2, -9 * clamp01(t));

export const lerp = (from: number, to: number, t: number): number =>
  from + (to - from) * t;

/** Deterministic pseudo-random in [0,1) — identical on every render worker. */
export const hash = (seed: number): number => {
  const value = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return value - Math.floor(value);
};
