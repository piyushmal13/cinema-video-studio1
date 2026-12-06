/**
 * Procedural character rig.
 *
 * The studio rendered stock footage with typography on top, which is why the
 * films never contained animation. This module is the missing piece: a real
 * articulated rig built from two-bone IK, so a character can walk, run, point
 * and gesture with correct joint placement instead of a tweened picture.
 *
 * Coordinates are the character's own units: ground is y = 0 and up is
 * negative, the way SVG measures. A standing figure is ~100 units tall, so a
 * scene can scale it to any pixel height without touching the rig.
 */

export type Vec = { x: number; y: number };

export type CharacterAction =
  | 'idle'
  | 'walk'
  | 'run'
  | 'point'
  | 'present'
  | 'wave'
  | 'think'
  | 'celebrate'
  | 'shrug'
  | 'jump';

export type CharacterExpression =
  | 'neutral'
  | 'happy'
  | 'surprised'
  | 'thinking'
  | 'determined';

export type CharacterStyle = 'stickman' | 'toon' | 'silhouette';

export type Skeleton = {
  pelvis: Vec;
  neck: Vec;
  head: Vec;
  headRadius: number;
  headTilt: number;
  shoulders: { l: Vec; r: Vec };
  elbows: { l: Vec; r: Vec };
  wrists: { l: Vec; r: Vec };
  hips: { l: Vec; r: Vec };
  knees: { l: Vec; r: Vec };
  feet: { l: Vec; r: Vec };
  lean: number;
  airborne: number;
};

export const TAU = Math.PI * 2;

export const clamp = (value: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, value));

export const lerp = (from: number, to: number, t: number): number =>
  from + (to - from) * t;

export const easeInOut = (t: number): number => {
  const x = clamp(t, 0, 1);
  return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
};

const rotate = (point: Vec, origin: Vec, radians: number): Vec => {
  const dx = point.x - origin.x;
  const dy = point.y - origin.y;
  const cos = Math.cos(radians);
  const sin = Math.sin(radians);
  return { x: origin.x + dx * cos - dy * sin, y: origin.y + dx * sin + dy * cos };
};

/**
 * Two-bone IK.
 *
 * `bend` picks which side the joint folds toward. Without it an arm pops
 * between the two valid solutions and the limb looks broken on alternating
 * frames.
 */
export const solveIk = (
  root: Vec,
  target: Vec,
  upper: number,
  lower: number,
  bend: 1 | -1,
): { mid: Vec; end: Vec } => {
  const dx = target.x - root.x;
  const dy = target.y - root.y;
  const rawDistance = Math.hypot(dx, dy) || 0.0001;
  const distance = clamp(rawDistance, Math.abs(upper - lower) + 0.02, upper + lower - 0.002);
  const base = Math.atan2(dy, dx);
  const cosine = clamp(
    (upper * upper + distance * distance - lower * lower) / (2 * upper * distance),
    -1,
    1,
  );
  const angle = base + bend * Math.acos(cosine);
  return {
    mid: { x: root.x + Math.cos(angle) * upper, y: root.y + Math.sin(angle) * upper },
    end: { x: root.x + Math.cos(base) * distance, y: root.y + Math.sin(base) * distance },
  };
};

/* Body proportions, tuned so the figure reads as an adult in any frame size. */
const HIP_HEIGHT = -48;
const HIP_WIDTH = 7;
const SHOULDER_WIDTH = 13.6;
const SHOULDER_HEIGHT = -78;
const TORSO_HEIGHT = 26;
const HEAD_RADIUS = 9.8;
const HEAD_LIFT = 12.4;
// The legs must be longer than the hip height. When the hips sat below the
// reachable leg length, IK clamped to full extension and threw the knees
// sideways by ~20 units, which is what made every pose look broken.
const UPPER_LEG = 24.5;
const LOWER_LEG = 24.5;
const UPPER_ARM = 18;
const LOWER_ARM = 17;

export type PoseOptions = {
  action?: CharacterAction;
  /** 0..1 position inside a locomotion cycle. */
  phase?: number;
  /** Seconds — drives breathing, waving and secondary motion. */
  time?: number;
  expression?: CharacterExpression;
};

const footCycle = (p: number, stride: number, lift: number): Vec => {
  const phase = ((p % 1) + 1) % 1;
  if (phase < 0.5) {
    // Stance: the planted foot travels backwards under the body.
    return { x: stride * (0.5 - phase / 0.5), y: 0 };
  }
  const swing = (phase - 0.5) / 0.5;
  return {
    x: lerp(-stride * 0.5, stride * 0.5, easeInOut(swing)),
    y: -lift * Math.sin(Math.PI * swing),
  };
};

/**
 * Build the full joint set for one frame.
 *
 * Every value is derived from the action, the cycle phase and time only, so the
 * render is identical on every worker and every re-render.
 */
export const buildSkeleton = ({
  action = 'idle',
  phase = 0,
  time = 0,
  expression = 'neutral',
}: PoseOptions): Skeleton => {
  const locomotion = action === 'walk' || action === 'run';
  const running = action === 'run';
  const stride = running ? 17 : 12.5;
  const lift = running ? 11 : 6.5;
  const cycle = ((phase % 1) + 1) % 1;

  // A walk rises over the planted leg twice per cycle; running does the same
  // with a longer stride and a heavier landing.
  const bob = locomotion ? Math.cos(cycle * TAU * 2) * (running ? 1.9 : 1.1) : 0;
  const breathing = Math.sin(time * 1.7) * 0.4;
  const jumpArc = action === 'jump' ? Math.max(0, Math.sin(time * 2.1)) * 20 : 0;
  const airborne = action === 'jump' ? jumpArc : 0;

  const pelvisY = HIP_HEIGHT + bob - airborne + (locomotion ? 0 : breathing * 0.6);
  // A standing body carries its weight from one foot to the other. Without this
  // slow shift the figure reads as a cardboard cut-out even while breathing.
  const weightShift = locomotion || action === 'jump' ? 0 : Math.sin(time * 0.72) * 0.9;
  const pelvis: Vec = { x: weightShift, y: pelvisY };

  const leanDegrees =
    action === 'run'
      ? 11
      : action === 'walk'
        ? 3
        : action === 'point'
          ? 2.5
          : action === 'celebrate'
            ? -5
            : action === 'think'
              ? -2
              : 0;
  const lean = (leanDegrees * Math.PI) / 180;

  const shoulderBaseY = pelvisY - TORSO_HEIGHT - 8;
  const neckBase: Vec = { x: 0, y: shoulderBaseY - 4 };
  const headBase: Vec = { x: 0.6, y: neckBase.y - HEAD_LIFT + 1.2 };
  const shoulderLBase: Vec = { x: -SHOULDER_WIDTH, y: shoulderBaseY };
  const shoulderRBase: Vec = { x: SHOULDER_WIDTH, y: shoulderBaseY };
  const hipLBase: Vec = { x: -HIP_WIDTH, y: pelvisY };
  const hipRBase: Vec = { x: HIP_WIDTH, y: pelvisY };

  const neck = rotate(neckBase, pelvis, lean);
  const headTiltDegrees =
    action === 'think' ? -9 : action === 'shrug' ? 3 : action === 'point' ? 2 : 0;
  const head = rotate(headBase, pelvis, lean + (headTiltDegrees * Math.PI) / 180);
  const shoulders = {
    l: rotate(shoulderLBase, pelvis, lean),
    r: rotate(shoulderRBase, pelvis, lean),
  };
  const hips = {
    l: rotate(hipLBase, pelvis, lean),
    r: rotate(hipRBase, pelvis, lean),
  };

  // ---- Feet ---------------------------------------------------------------
  let feet: { l: Vec; r: Vec };
  if (locomotion) {
    const left = footCycle(cycle, stride, lift);
    const right = footCycle(cycle + 0.5, stride, lift);
    feet = {
      l: { x: left.x - HIP_WIDTH * 0.4, y: left.y },
      r: { x: right.x + HIP_WIDTH * 0.4, y: right.y },
    };
  } else if (action === 'jump') {
    feet = {
      l: { x: -8, y: -airborne * 0.55 - 2 },
      r: { x: 8, y: -airborne * 0.55 - 2 },
    };
  } else {
    const sway = Math.sin(time * 1.2) * 0.45;
    feet = { l: { x: -6 + sway, y: 0 }, r: { x: 6 + sway, y: 0 } };
  }

  // Each knee folds away from the centre line. Using the same side for both
  // made the whole figure look like it was standing on a slope.
  const leftLeg = solveIk(hips.l, feet.l, UPPER_LEG, LOWER_LEG, 1);
  const rightLeg = solveIk(hips.r, feet.r, UPPER_LEG, LOWER_LEG, -1);

  // ---- Hands --------------------------------------------------------------
  const swing = Math.cos(cycle * TAU);
  const armSwing = running ? 6 : 5;
  const idleDrift = Math.sin(time * 1.5) * 0.9;
  let handL: Vec;
  let handR: Vec;
  switch (action) {
    case 'walk':
    case 'run':
      handR = {
        x: SHOULDER_WIDTH + 2.4 + swing * armSwing,
        y: shoulderBaseY + (running ? 24 : 32) + Math.abs(swing) * 1.5,
      };
      handL = {
        x: -SHOULDER_WIDTH - 2.4 - swing * armSwing,
        y: shoulderBaseY + (running ? 24 : 32) + Math.abs(swing) * 1.5,
      };
      break;
    case 'point':
      // A straight-ish arm toward the subject. A short target made this read as
      // a wave instead of a point.
      handR = { x: 44, y: shoulderBaseY + 1 + Math.sin(time * 3) * 1.2 };
      handL = { x: -18, y: shoulderBaseY + 32 };
      break;
    case 'present':
      // One open hand offered toward the callout, the other relaxed at the side.
      // A hand at waist height read as "hand on hip" instead of presenting.
      handR = { x: 33, y: shoulderBaseY + 18 };
      handL = { x: -18.5, y: shoulderBaseY + 32 };
      break;
    case 'wave':
      handR = { x: 31 + Math.sin(time * 9) * 4.5, y: shoulderBaseY - 25 + Math.cos(time * 9) * 3 };
      handL = { x: -18, y: shoulderBaseY + 32 };
      break;
    case 'think':
      // Hand at the chin, not at the collarbone.
      handR = { x: 6.5, y: shoulderBaseY - 8 };
      handL = { x: -19, y: shoulderBaseY + 32 };
      break;
    case 'celebrate':
      handR = { x: 20, y: shoulderBaseY - 22 - Math.abs(Math.sin(time * 3.4)) * 4 };
      handL = { x: -23, y: shoulderBaseY - 21 - Math.abs(Math.sin(time * 3.4 + 1.4)) * 4 };
      break;
    case 'shrug':
      handR = { x: 29, y: shoulderBaseY + 4 };
      handL = { x: -27, y: shoulderBaseY + 6 };
      break;
    case 'jump':
      handR = { x: 21, y: shoulderBaseY - 20 };
      handL = { x: -24, y: shoulderBaseY - 19 };
      break;
    default:
      // Hands hang a little outside the hips. Bringing them under the shoulders
      // forced the elbows to bow out into a permanent hands-on-hips stance.
      handR = { x: SHOULDER_WIDTH + 5.9 + idleDrift, y: shoulderBaseY + 33 + idleDrift * 0.4 };
      handL = { x: -SHOULDER_WIDTH - 5.9 - idleDrift, y: shoulderBaseY + 33 - idleDrift * 0.4 };
  }

  // Each elbow folds away from the body. Raised gestures need the opposite
  // fold, otherwise the elbow stays at shoulder height and the arm reads as a
  // T-pose with a dangling hand.
  const rightBend: 1 | -1 =
    action === 'present' || action === 'point' || action === 'wave' ||
    action === 'celebrate' || action === 'shrug' || action === 'jump'
      ? 1
      : -1;
  const leftArm = solveIk(shoulders.l, handL, UPPER_ARM, LOWER_ARM, 1);
  const rightArm = solveIk(shoulders.r, handR, UPPER_ARM, LOWER_ARM, rightBend);

  return {
    pelvis,
    neck,
    head,
    headRadius: HEAD_RADIUS,
    headTilt: headTiltDegrees * (Math.PI / 180) + lean * 0.3,
    shoulders,
    elbows: { l: leftArm.mid, r: rightArm.mid },
    wrists: { l: leftArm.end, r: rightArm.end },
    hips,
    knees: { l: leftLeg.mid, r: rightLeg.mid },
    feet: { l: leftLeg.end, r: rightLeg.end },
    lean: leanDegrees,
    airborne,
  };
};

const blendVec = (a: Vec, b: Vec, t: number): Vec => ({
  x: lerp(a.x, b.x, t),
  y: lerp(a.y, b.y, t),
});

/**
 * Cross-fade two skeletons.
 *
 * Hard-swapping the action at every beat made the character snap between a
 * walk and a gesture in one frame, which reads as a broken puppet. Blending
 * the joint positions over a few frames gives the pose a real transition.
 */
export const blendSkeleton = (from: Skeleton, to: Skeleton, t: number): Skeleton => {
  const mix = easeInOut(t);
  return {
    pelvis: blendVec(from.pelvis, to.pelvis, mix),
    neck: blendVec(from.neck, to.neck, mix),
    head: blendVec(from.head, to.head, mix),
    headRadius: lerp(from.headRadius, to.headRadius, mix),
    headTilt: lerp(from.headTilt, to.headTilt, mix),
    shoulders: {
      l: blendVec(from.shoulders.l, to.shoulders.l, mix),
      r: blendVec(from.shoulders.r, to.shoulders.r, mix),
    },
    elbows: {
      l: blendVec(from.elbows.l, to.elbows.l, mix),
      r: blendVec(from.elbows.r, to.elbows.r, mix),
    },
    wrists: {
      l: blendVec(from.wrists.l, to.wrists.l, mix),
      r: blendVec(from.wrists.r, to.wrists.r, mix),
    },
    hips: {
      l: blendVec(from.hips.l, to.hips.l, mix),
      r: blendVec(from.hips.r, to.hips.r, mix),
    },
    knees: {
      l: blendVec(from.knees.l, to.knees.l, mix),
      r: blendVec(from.knees.r, to.knees.r, mix),
    },
    feet: {
      l: blendVec(from.feet.l, to.feet.l, mix),
      r: blendVec(from.feet.r, to.feet.r, mix),
    },
    lean: lerp(from.lean, to.lean, mix),
    airborne: lerp(from.airborne, to.airborne, mix),
  };
};

export const resolveExpression = (
  action: CharacterAction,
  expression?: CharacterExpression,
): CharacterExpression => {
  if (expression) return expression;
  switch (action) {
    case 'celebrate':
    case 'wave':
      return 'happy';
    case 'think':
      return 'thinking';
    case 'point':
    case 'run':
      return 'determined';
    case 'jump':
      return 'surprised';
    default:
      return 'neutral';
  }
};
