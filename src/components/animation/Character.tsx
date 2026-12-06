import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import {
  blendSkeleton,
  buildSkeleton,
  resolveExpression,
  type CharacterAction,
  type CharacterExpression,
  type CharacterStyle,
  type Skeleton,
  type Vec,
} from './rig';

const INK = '#F6FAFF';
const OUTLINE = '#0A1018';
const SKIN = '#F3C6A0';
const HAIR = '#1B2230';

// A small casting sheet. The studio used to draw the same man in every reel;
// varying skin and hair per video makes the cast read as different people
// while the accent colour still carries the brand.
const CASTS = [
  { skin: '#F3C6A0', hair: '#1B2230' },
  { skin: '#C98E63', hair: '#12100F' },
  { skin: '#8A5A3B', hair: '#0B0B0D' },
  { skin: '#F8D9BE', hair: '#6B4226' },
  { skin: '#E0AC7E', hair: '#2A1B12' },
];

type Palette = {
  ink: string;
  limb: string;
  limbEdge: string;
  torso: string;
  torsoEdge: string;
  skin: string;
  hair: string;
  accent: string;
};

const paletteFor = (style: CharacterStyle, accentColor: string, cast = 0): Palette => {
  const actor = CASTS[Math.abs(cast) % CASTS.length];
  if (style === 'silhouette') {
    return {
      ink: accentColor,
      limb: accentColor,
      limbEdge: 'transparent',
      torso: accentColor,
      torsoEdge: 'transparent',
      skin: accentColor,
      hair: accentColor,
      accent: accentColor,
    };
  }
  if (style === 'stickman') {
    return {
      ink: INK,
      limb: INK,
      limbEdge: 'transparent',
      torso: INK,
      torsoEdge: 'transparent',
      skin: INK,
      hair: INK,
      accent: accentColor,
    };
  }
  return {
    ink: INK,
    limb: SKIN,
    limbEdge: OUTLINE,
    torso: accentColor,
    torsoEdge: OUTLINE,
    skin: actor.skin,
    hair: actor.hair,
    accent: accentColor,
  };
};

const Bone: React.FC<{
  from: Vec;
  to: Vec;
  width: number;
  color: string;
  edge?: string;
}> = ({ from, to, width, color, edge }) => (
  <>
    {edge && edge !== 'transparent' && (
      <line
        x1={from.x}
        y1={from.y}
        x2={to.x}
        y2={to.y}
        stroke={edge}
        strokeWidth={width + 3.4}
        strokeLinecap="round"
      />
    )}
    <line
      x1={from.x}
      y1={from.y}
      x2={to.x}
      y2={to.y}
      stroke={color}
      strokeWidth={width}
      strokeLinecap="round"
    />
  </>
);

const Face: React.FC<{
  skeleton: Skeleton;
  style: CharacterStyle;
  expression: CharacterExpression;
  palette: Palette;
  blink: number;
}> = ({ skeleton, style, expression, palette, blink }) => {
  const { head, headRadius } = skeleton;
  const eyeY = head.y - headRadius * 0.08;
  const eyeSpread = headRadius * 0.34;
  const eyeHeight = (expression === 'surprised' ? 2.6 : 2.1) * blink;
  const pupilColor = style === 'stickman' ? palette.ink : '#101826';
  const browAngle =
    expression === 'thinking' ? -7 : expression === 'determined' ? 12 : expression === 'surprised' ? -4 : 0;
  const browY = eyeY - headRadius * 0.36;

  const mouth = (() => {
    switch (expression) {
      case 'happy':
        return (
          <path
            d={`M ${head.x - 3.6} ${head.y + 3.4} Q ${head.x} ${head.y + 7.4} ${head.x + 4.2} ${head.y + 3.2}`}
            fill="none"
            stroke={pupilColor}
            strokeWidth={1.3}
            strokeLinecap="round"
          />
        );
      case 'surprised':
        return (
          <ellipse
            cx={head.x + 0.4}
            cy={head.y + 4.6}
            rx={2.1}
            ry={2.6}
            fill={pupilColor}
            opacity={0.9}
          />
        );
      case 'thinking':
        return (
          <line
            x1={head.x - 3.2}
            y1={head.y + 4.4}
            x2={head.x + 2.6}
            y2={head.y + 3.4}
            stroke={pupilColor}
            strokeWidth={1.30}
            strokeLinecap="round"
          />
        );
      case 'determined':
        return (
          <path
            d={`M ${head.x - 3.4} ${head.y + 4} Q ${head.x} ${head.y + 5.8} ${head.x + 3.4} ${head.y + 3.8}`}
            fill="none"
            stroke={pupilColor}
            strokeWidth={1.3}
            strokeLinecap="round"
          />
        );
      default:
        return (
          <path
            d={`M ${head.x - 3} ${head.y + 4} Q ${head.x + 0.4} ${head.y + 5.4} ${head.x + 3.2} ${head.y + 3.9}`}
            fill="none"
            stroke={pupilColor}
            strokeWidth={1.25}
            strokeLinecap="round"
          />
        );
    }
  })();

  return (
    <g transform={`rotate(${(skeleton.headTilt * 180) / Math.PI} ${head.x} ${head.y})`}>
      {style === 'silhouette' ? null : (
        <>
          <ellipse
            cx={head.x - eyeSpread}
            cy={eyeY}
            rx={1.45}
            ry={eyeHeight}
            fill={pupilColor}
          />
          <ellipse
            cx={head.x + eyeSpread + 0.5}
            cy={eyeY}
            rx={1.45}
            ry={eyeHeight}
            fill={pupilColor}
          />
          {style === 'toon' && (
            <>
              <line
                x1={head.x - eyeSpread - 1.6}
                y1={browY}
                x2={head.x - eyeSpread + 1.6}
                y2={browY - 0.5 - browAngle * 0.09}
                stroke={HAIR}
                strokeWidth={1.15}
                strokeLinecap="round"
              />
              <line
                x1={head.x + eyeSpread - 0.6}
                y1={browY - 0.5 - browAngle * 0.09}
                x2={head.x + eyeSpread + 2.2}
                y2={browY}
                stroke={HAIR}
                strokeWidth={1.15}
                strokeLinecap="round"
              />
            </>
          )}
          {mouth}
        </>
      )}
      {style === 'toon' && (
        <path
          d={`M ${head.x - headRadius * 0.98} ${head.y - headRadius * 0.18}
              A ${headRadius * 1} ${headRadius * 1} 0 0 1 ${head.x + headRadius * 0.98} ${head.y - headRadius * 0.22}
              Q ${head.x + headRadius * 0.5} ${head.y - headRadius * 1.02} ${head.x - headRadius * 0.4} ${head.y - headRadius * 0.94}
              Z`}
          fill={palette.hair}
        />
      )}
    </g>
  );
};

/**
 * One fully articulated character.
 *
 * The figure is drawn back-to-front (far arm, far leg, torso, near leg, near
 * arm, head) so limbs overlap the way a drawn character does. Facing is a
 * mirror of the whole group, which keeps the rig itself single-sourced.
 */
export const Character: React.FC<{
  action?: CharacterAction;
  /** The action being left behind while a new pose is blended in. */
  previousAction?: CharacterAction;
  /** 0..1 progress from previousAction to action. 1 means fully settled. */
  actionBlend?: number;
  expression?: CharacterExpression;
  variant?: CharacterStyle;
  accentColor: string;
  cast?: number;
  height: number;
  facing?: 1 | -1;
  cycleOffset?: number;
  speed?: number;
  opacity?: number;
}> = ({
  action = 'idle',
  previousAction,
  actionBlend = 1,
  expression,
  variant = 'toon',
  accentColor,
  cast = 0,
  height,
  facing = 1,
  cycleOffset = 0,
  speed = 1,
  opacity = 1,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const time = frame / fps;
  const phaseFor = (candidate: CharacterAction) => {
    const locomotion = candidate === 'walk' || candidate === 'run';
    const cycleRate = (candidate === 'run' ? 2.1 : 1.45) * speed;
    return locomotion ? time * cycleRate + cycleOffset : 0;
  };
  const skeletonFor = (candidate: CharacterAction) =>
    buildSkeleton({
      action: candidate,
      phase: phaseFor(candidate),
      time: time + cycleOffset * 1.7,
      expression: resolveExpression(candidate, expression),
    });
  const currentSkeleton = skeletonFor(action);
  const skeleton =
    previousAction && actionBlend < 1
      ? blendSkeleton(skeletonFor(previousAction), currentSkeleton, actionBlend)
      : currentSkeleton;
  const palette = paletteFor(variant, accentColor, cast);
  // Facial features cannot be interpolated, so the expression switches at the
  // midpoint of the pose blend instead of popping on the same frame as the body.
  const resolved = resolveExpression(
    actionBlend >= 0.5 || !previousAction ? action : previousAction,
    expression,
  );

  // Deterministic blink so the face is alive without random values.
  const blinkWindow = (time + cycleOffset * 2.3) % 3.6;
  const blink = blinkWindow > 3.46 ? 0.12 : 1;

  const limbWidth = variant === 'stickman' ? 5.4 : variant === 'silhouette' ? 8.4 : 7.2;
  const armWidth = limbWidth * 0.88;
  const uid = React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const toon = variant === 'toon';
  const skinPaint = toon ? `url(#skin-${uid})` : palette.limb;
  const nearLegPaint = toon ? `url(#legNear-${uid})` : palette.limb;
  const farLegPaint = toon ? `url(#legFar-${uid})` : palette.limb;
  const aspect = 104 / 118;
  const width = height * aspect;

  const shoulderMid = {
    x: (skeleton.shoulders.l.x + skeleton.shoulders.r.x) / 2,
    y: (skeleton.shoulders.l.y + skeleton.shoulders.r.y) / 2,
  };
  const hipMid = {
    x: (skeleton.hips.l.x + skeleton.hips.r.x) / 2,
    y: (skeleton.hips.l.y + skeleton.hips.r.y) / 2,
  };

  return (
    <svg
      width={width}
      height={height}
      viewBox="-52 -112 104 118"
      preserveAspectRatio="xMidYMax meet"
      style={{
        overflow: 'visible',
        opacity,
        filter:
          variant === 'silhouette'
            ? `drop-shadow(0 0 18px ${accentColor}66)`
            : 'drop-shadow(0 10px 18px rgba(2,6,14,0.45))',
      }}
      aria-hidden
    >
      <defs>
        <linearGradient id={`skin-${uid}`} gradientUnits="userSpaceOnUse" x1={-28} y1={-96} x2={28} y2={-40}>
          <stop offset="0%" stopColor="#FFD9BC" />
          <stop offset="100%" stopColor="#E7AE86" />
        </linearGradient>
        <linearGradient id={`torso-${uid}`} gradientUnits="userSpaceOnUse" x1={-16} y1={-84} x2={16} y2={-48}>
          <stop offset="0%" stopColor="#8CF6E8" />
          <stop offset="55%" stopColor={accentColor} />
          <stop offset="100%" stopColor="#2C9C93" />
        </linearGradient>
        <linearGradient id={`legNear-${uid}`} gradientUnits="userSpaceOnUse" x1={-14} y1={-50} x2={14} y2={0}>
          <stop offset="0%" stopColor="#4A5F8A" />
          <stop offset="100%" stopColor="#29344D" />
        </linearGradient>
        <linearGradient id={`legFar-${uid}`} gradientUnits="userSpaceOnUse" x1={-14} y1={-50} x2={14} y2={0}>
          <stop offset="0%" stopColor="#34435F" />
          <stop offset="100%" stopColor="#1C2639" />
        </linearGradient>
      </defs>
      <g transform={`scale(${facing} 1)`}>
        {/* contact shadow keeps the figure grounded on the set */}
        <ellipse
          cx={0}
          cy={0.8}
          rx={16 - skeleton.airborne * 0.2}
          ry={2.4}
          fill="rgba(2,6,14,0.42)"
          opacity={0.9 - Math.min(0.5, skeleton.airborne * 0.02)}
        />

        {/* far arm and far leg sit behind the body; a stickman needs them
            dimmed or both limbs read as one flat white mass */}
        <g opacity={variant === 'stickman' ? 0.6 : 1}>
          <Bone
            from={skeleton.shoulders.l}
            to={skeleton.elbows.l}
            width={armWidth}
            color={skinPaint}
            edge={palette.limbEdge}
          />
          <Bone
            from={skeleton.elbows.l}
            to={skeleton.wrists.l}
            width={armWidth * 0.9}
            color={skinPaint}
            edge={palette.limbEdge}
          />
          <Bone
            from={skeleton.hips.l}
            to={skeleton.knees.l}
            width={limbWidth}
            color={farLegPaint}
            edge={palette.limbEdge}
          />
          <Bone
            from={skeleton.knees.l}
            to={skeleton.feet.l}
            width={limbWidth * 0.86}
            color={farLegPaint}
            edge={palette.limbEdge}
          />
          {variant === 'stickman' && (
            <circle
              cx={skeleton.wrists.l.x}
              cy={skeleton.wrists.l.y}
              r={2.5}
              fill={palette.ink}
            />
          )}
        </g>

        {/* torso */}
        {variant === 'toon' ? (
          <path
            d={`M ${skeleton.shoulders.l.x} ${skeleton.shoulders.l.y}
                L ${skeleton.shoulders.r.x} ${skeleton.shoulders.r.y}
                L ${skeleton.hips.r.x + 1.6} ${skeleton.hips.r.y + 1}
                Q ${hipMid.x} ${hipMid.y + 4.4} ${skeleton.hips.l.x - 1.6} ${skeleton.hips.l.y + 1}
                Z`}
            fill={`url(#torso-${uid})`}
            stroke={palette.torsoEdge}
            strokeWidth={3.2}
            strokeLinejoin="round"
          />
        ) : (
          <>
            <Bone
              from={hipMid}
              to={skeleton.neck}
              width={limbWidth * 1.02}
              color={palette.torso}
              edge={palette.torsoEdge}
            />
            {/* Without a collar the arms attach to empty air beside the spine. */}
            <line
              x1={skeleton.shoulders.l.x}
              y1={skeleton.shoulders.l.y}
              x2={skeleton.shoulders.r.x}
              y2={skeleton.shoulders.r.y}
              stroke={palette.torso}
              strokeWidth={limbWidth * 0.82}
              strokeLinecap="round"
              opacity={0.92}
            />
            <line
              x1={skeleton.hips.l.x}
              y1={skeleton.hips.l.y}
              x2={skeleton.hips.r.x}
              y2={skeleton.hips.r.y}
              stroke={palette.torso}
              strokeWidth={limbWidth * 0.72}
              strokeLinecap="round"
              opacity={0.85}
            />
          </>
        )}

        {variant === 'toon' && (
          <>
            <path
              d={`M ${skeleton.shoulders.l.x + 2} ${skeleton.shoulders.l.y + 4}
                  L ${skeleton.shoulders.r.x - 2} ${skeleton.shoulders.r.y + 4}`}
              stroke="rgba(255,255,255,0.28)"
              strokeWidth={1.6}
              strokeLinecap="round"
            />
            {/* Hips: without this the legs read as starting from the shirt hem. */}
            <path
              d={`M ${skeleton.hips.l.x - 2.4} ${skeleton.hips.l.y - 6}
                  L ${skeleton.hips.r.x + 2.4} ${skeleton.hips.r.y - 6}
                  L ${skeleton.hips.r.x + 1.4} ${skeleton.hips.r.y + 9}
                  Q ${hipMid.x} ${skeleton.hips.l.y + 12.5} ${skeleton.hips.l.x - 1.4} ${skeleton.hips.l.y + 9}
                  Z`}
              fill="#2C3A57"
              stroke={palette.torsoEdge}
              strokeWidth={3}
              strokeLinejoin="round"
            />
          </>
        )}

        {/* neck */}
        <Bone
          from={shoulderMid}
          to={skeleton.head}
          width={variant === 'toon' ? 5 : limbWidth * 0.7}
          color={variant === 'toon' ? palette.skin : palette.limb}
          edge={palette.limbEdge}
        />

        {/* near leg and near arm */}
        <Bone
          from={skeleton.hips.r}
          to={skeleton.knees.r}
          width={limbWidth}
          color={nearLegPaint}
          edge={palette.limbEdge}
        />
        <Bone
          from={skeleton.knees.r}
          to={skeleton.feet.r}
          width={limbWidth * 0.86}
          color={nearLegPaint}
          edge={palette.limbEdge}
        />
        {variant === 'toon' &&
          [skeleton.feet.l, skeleton.feet.r].map((foot, index) => (
            <path
              key={index}
              d={`M ${foot.x - 3.4} ${foot.y - 0.4} Q ${foot.x} ${foot.y - 3.2} ${foot.x + 4.6} ${foot.y - 1.4} L ${foot.x + 4.6} ${foot.y + 1.6} L ${foot.x - 3.4} ${foot.y + 1.6} Z`}
              fill="#0E1522"
              stroke={palette.limbEdge}
              strokeWidth={2.2}
              strokeLinejoin="round"
            />
          ))}

        <Bone
          from={skeleton.shoulders.r}
          to={skeleton.elbows.r}
          width={armWidth}
          color={skinPaint}
          edge={palette.limbEdge}
        />
        <Bone
          from={skeleton.elbows.r}
          to={skeleton.wrists.r}
          width={armWidth * 0.9}
          color={skinPaint}
          edge={palette.limbEdge}
        />

        {/* hands read as a grip even at stickman weight */}
        {[skeleton.wrists.l, skeleton.wrists.r].map((hand, index) => (
          <circle
            key={`hand-${index}`}
            cx={hand.x}
            cy={hand.y}
            r={variant === 'stickman' ? 2.5 : 3.1}
            fill={variant === 'toon' ? palette.skin : palette.ink}
            stroke={variant === 'toon' ? palette.limbEdge : 'transparent'}
            strokeWidth={variant === 'toon' ? 1.8 : 0}
          />
        ))}

        {/* head */}
        <g transform={`rotate(${(skeleton.headTilt * 180) / Math.PI} ${skeleton.head.x} ${skeleton.head.y})`}>
          <circle
            cx={skeleton.head.x}
            cy={skeleton.head.y}
            r={skeleton.headRadius}
            fill={
              variant === 'toon'
                ? palette.skin
                : variant === 'silhouette'
                  ? palette.skin
                  : '#0B1220'
            }
            stroke={variant === 'toon' ? palette.limbEdge : palette.ink}
            strokeWidth={variant === 'stickman' ? 4.2 : 3}
          />
          {variant === 'toon' && (
            <circle
              cx={skeleton.head.x + skeleton.headRadius * 0.62}
              cy={skeleton.head.y + 1.5}
              r={skeleton.headRadius * 0.2}
              fill="#E9A87F"
              opacity={0.75}
            />
          )}
        </g>
        <Face
          skeleton={skeleton}
          style={variant}
          expression={resolved}
          palette={palette}
          blink={blink}
        />
      </g>
    </svg>
  );
};
