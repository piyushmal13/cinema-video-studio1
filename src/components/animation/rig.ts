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
const HIP_HEIGHT = -51;
const HIP_WIDTH = 7;
const SHOULDER_WIDTH = 13.6;
const SHOULDER_HEIGHT = -78;
const TORSO_HEIGHT = 26;
const HEAD_RADIUS = 9.8;
const HEAD_LIFT = 12.4;
// Legs are two units shorter than the hip height on purpose: the slack keeps a
// natural knee bend instead of locking both legs into straight poles.
const UPPER_LEG = 26;
const LOWER_LEG = 26;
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
  const pelvis: Vec = { x: 0, y: pelvisY };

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
    const sway = Math.sin(time * 1.2) * 0.6;
    feet = { l: { x: -8.4 + sway, y: 0 }, r: { x: 8.4 + sway, y: 0 } };
  }

  const kneeBend: 1 | -1 = -1;
  const leftLeg = solveIk(hips.l, feet.l, UPPER_LEG, LOWER_LEG, kneeBend);
  const rightLeg = solveIk(hips.r, feet.r, UPPER_LEG, LOWER_LEG, kneeBend);

  // ---- Hands --------------------------------------------------------------
  const swing = Math.cos(cycle * TAU);
  const armSwing = running ? 10 : 7;
  const idleDrift = Math.sin(time * 1.5) * 0.9;
  let handL: Vec;
  let handR: Vec;
  switch (action) {
    case 'walk':
    case 'run':
      handR = {
        x: SHOULDER_WIDTH + swing * armSwing,
        y: shoulderBaseY + (running ? 18 : 22) + Math.abs(swing) * 1.5,
      };
      handL = {
        x: -SHOULDER_WIDTH - swing * armSwing,
        y: shoulderBaseY + (running ? 18 : 22) + Math.abs(swing) * 1.5,
      };
      break;
    case 'point':
      handR = { x: 41, y: shoulderBaseY + 1 + Math.sin(time * 3) * 1.2 };
      handL = { x: -17.5, y: shoulderBaseY + 24 };
      break;
    case 'present':
      handR = { x: 37.5, y: shoulderBaseY + 20 };
      handL = { x: -35, y: shoulderBaseY + 21 };
      break;
    case 'wave':
      handR = { x: 27 + Math.sin(time * 9) * 5.5, y: shoulderBaseY - 21 + Math.cos(time * 9) * 3 };
      handL = { x: -17, y: shoulderBaseY + 25 };
      break;
    case 'think':
      handR = { x: 7.5, y: shoulderBaseY - 0.5 };
      handL = { x: -19, y: shoulderBaseY + 21 };
      break;
    case 'celebrate':
      handR = { x: 20, y: shoulderBaseY - 22 - Math.abs(Math.sin(time * 3.4)) * 4 };
      handL = { x: -23, y: shoulderBaseY - 21 - Math.abs(Math.sin(time * 3.4 + 1.4)) * 4 };
      break;
    case 'shrug':
      handR = { x: 33, y: shoulderBaseY + 6 };
      handL = { x: -31, y: shoulderBaseY + 8 };
      break;
    case 'jump':
      handR = { x: 21, y: shoulderBaseY - 20 };
      handL = { x: -24, y: shoulderBaseY - 19 };
      break;
    default:
      // A relaxed arm hangs almost straight. Short targets made the elbows bow
      // out and gave every idle character a hands-on-hips stance.
      handR = { x: SHOULDER_WIDTH + 1.6 + idleDrift, y: shoulderBaseY + 31 + idleDrift * 0.4 };
      handL = { x: -SHOULDER_WIDTH - 1.6 - idleDrift, y: shoulderBaseY + 31 - idleDrift * 0.4 };
  }

  // Each arm bows away from the body. Folding both the same way buried the
  // far arm inside the torso and left the hand floating on its own.
  const leftArm = solveIk(shoulders.l, handL, UPPER_ARM, LOWER_ARM, 1);
  const rightArm = solveIk(shoulders.r, handR, UPPER_ARM, LOWER_ARM, -1);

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
