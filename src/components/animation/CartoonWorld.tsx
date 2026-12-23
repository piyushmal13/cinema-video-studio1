import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { hash } from './motion';
import { isLightPalette, mixColors, useArtDirection, withAlpha } from '../../artDirection';

/**
 * Illustrated set for animated scenes.
 *
 * Built from CSS layers plus inline SVG props so it composes at 9:16 and 16:9
 * without stretching. Everything moves on its own clock: clouds drift on a
 * parallax, windows flicker, coins bob, gears turn, the arrow draws itself.
 * That continuous background life is what separates animation from a still
 * illustration with a moving character dropped on top.
 */

export type CartoonMotif =
  | 'growth'
  | 'money'
  | 'idea'
  | 'process'
  | 'warning'
  | 'data'
  | 'orbit';

export const resolveMotif = (text: string): CartoonMotif => {
  const value = text.toLowerCase();
  if (/(gain|grow|growth|rise|profit|surge|up|increase|scale|record)/.test(value)) return 'growth';
  if (/(money|price|cost|coin|dollar|rupee|salary|revenue|invest|capital)/.test(value)) return 'money';
  if (/(idea|think|insight|learn|brain|light|discover|why|question)/.test(value)) return 'idea';
  if (/(process|system|step|workflow|machine|automate|pipeline|how)/.test(value)) return 'process';
  if (/(risk|danger|warn|mistake|loss|crash|avoid|problem|fail)/.test(value)) return 'warning';
  if (/(data|metric|chart|number|stat|measure|report)/.test(value)) return 'data';
  return 'orbit';
};

const GroundLine = 0.18; // share of frame height reserved below the horizon

const Stars: React.FC<{ count?: number; accentColor: string }> = ({ count = 46, accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const t = frame / fps;
  // Daytime palettes have no night sky; the sky gradient carries the depth.
  if (isLightPalette(ad)) return null;
  return (
    <>
      {Array.from({ length: count }, (_, index) => {
        const x = hash(index * 1.91) * 100;
        const y = hash(index * 3.37) * 56;
        const phase = hash(index * 5.13) * Math.PI * 2;
        const twinkle = 0.35 + 0.65 * Math.abs(Math.sin(t * 0.9 + phase));
        const size = 1.4 + hash(index * 7.7) * 2.6;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: `${x}%`,
              top: `${y}%`,
              width: size,
              height: size,
              borderRadius: '50%',
              background: index % 5 === 0 ? accentColor : '#E8F1FF',
              opacity: twinkle * 0.8,
              boxShadow: `0 0 ${size * 2.4}px ${index % 5 === 0 ? accentColor : '#DCE9FF'}88`,
            }}
          />
        );
      })}
    </>
  );
};

const Skyline: React.FC<{ accentColor: string; sceneIndex: number }> = ({
  accentColor,
  sceneIndex,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const t = frame / fps;
  const buildings = Array.from({ length: 11 }, (_, index) => {
    const seed = sceneIndex * 13.7 + index * 4.9;
    const width = 70 + hash(seed) * 86;
    const height = 130 + hash(seed + 1.7) * 380;
    return { width, height, seed, left: index * 96 - 20 };
  });

  return (
    <svg
      viewBox="0 0 1080 620"
      preserveAspectRatio="xMidYMax slice"
      style={{ position: 'absolute', left: 0, right: 0, bottom: `${GroundLine * 100}%`, height: '34%', width: '100%' }}
      aria-hidden
    >
      {buildings.map((building, index) => (
        <g key={index} transform={`translate(${building.left} ${620 - building.height})`}>
          <rect
            width={building.width}
            height={building.height}
            rx={6}
            fill={light
              ? mixColors(ad.palette.backgroundAlt, ad.palette.ink, index % 3 === 0 ? 0.16 : 0.1)
              : (index % 3 === 0 ? '#0E1930' : '#0A1428')}
            stroke={light ? withAlpha(ad.palette.ink, 0.14) : 'rgba(120,160,220,0.16)'}
            strokeWidth={2}
          />
          {Array.from({ length: Math.max(2, Math.floor(building.height / 58)) }, (_, row) =>
            Array.from({ length: Math.max(2, Math.floor(building.width / 44)) }, (_, column) => {
              const lit = hash(building.seed + row * 3.1 + column * 7.3) > 0.42;
              const flicker =
                0.5 + 0.5 * Math.sin(t * (0.6 + hash(building.seed + row) * 1.4) + column + row);
              return (
                <rect
                  key={`${row}-${column}`}
                  x={12 + column * 44}
                  y={16 + row * 58}
                  width={20}
                  height={26}
                  rx={3}
                  fill={lit
                    ? (index % 2 ? (light ? ad.palette.highlight : '#FFD79A') : accentColor)
                    : (light ? withAlpha(ad.palette.ink, 0.1) : '#12203A')}
                  opacity={lit ? 0.35 + flicker * 0.5 : 0.5}
                />
              );
            }),
          )}
        </g>
      ))}
    </svg>
  );
};

const Clouds: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const clouds = [
    { y: 12, size: 1.25, speed: 11, offset: 0, opacity: 0.16 },
    { y: 26, size: 0.9, speed: 7, offset: 46, opacity: 0.12 },
    { y: 38, size: 1.6, speed: 4.4, offset: 78, opacity: 0.09 },
  ];
  return (
    <>
      {clouds.map((cloud, index) => {
        const x = ((cloud.offset + t * cloud.speed) % 140) - 20;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: `${x}%`,
              top: `${cloud.y}%`,
              width: 210 * cloud.size,
              height: 54 * cloud.size,
              borderRadius: 999,
              background: `radial-gradient(ellipse at 40% 45%, ${accentColor}44, rgba(180,205,255,0.14) 62%, transparent 74%)`,
              opacity: cloud.opacity * 4.2,
              filter: 'blur(6px)',
            }}
          />
        );
      })}
    </>
  );
};

const PropGrowth: React.FC<{ accentColor: string; sceneIndex: number }> = ({
  accentColor,
  sceneIndex,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <div style={{ position: 'absolute', right: '5%', bottom: '46%', width: 230, height: 220, transform: 'scale(0.58)', transformOrigin: 'bottom right', opacity: 0.6 }}>
      {[0, 1, 2, 3].map((index) => {
        const grow = Math.min(1, Math.max(0, (t - index * 0.22) / 0.7));
        const eased = 1 - Math.pow(1 - grow, 3);
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              bottom: index * 46,
              left: index * 50,
              width: 40,
              height: 46 * (index + 1) * eased,
              borderRadius: 6,
              background: `linear-gradient(180deg, #FFFFFF, ${accentColor})`,
              boxShadow: `0 0 26px ${accentColor}66`,
              opacity: 0.9,
            }}
          />
        );
      })}
      <svg
        viewBox="0 0 230 220"
        style={{ position: 'absolute', inset: 0, overflow: 'visible' }}
        aria-hidden
      >
        <path
          d="M6 200 L72 150 L124 166 L214 26"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth={7}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={320}
          strokeDashoffset={320 * (1 - Math.min(1, Math.max(0, (t - sceneIndex * 0.05) / 1.1)))}
          opacity={0.92}
        />
        <path
          d="M186 22 L218 24 L214 56"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth={7}
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity={0.92}
        />
      </svg>
    </div>
  );
};

const PropMoney: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const t = frame / fps;
  return (
    <div style={{ position: 'absolute', right: '6%', bottom: '46%', width: 200, height: 260, transform: 'scale(0.58)', transformOrigin: 'bottom right', opacity: 0.62 }}>
      {[0, 1, 2].map((index) => {
        const bob = Math.sin(t * 1.7 + index * 1.9) * 9;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: index * 54,
              bottom: 40 + index * 44 + bob,
              width: 74,
              height: 74,
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: ad.typography.displayFamily,
              fontWeight: ad.typography.displayWeight,
              fontSize: 34,
              color: '#141A26',
              background: `radial-gradient(circle at 34% 28%, #FFF2C4, ${accentColor} 62%, #9C6E1F)`,
              boxShadow: `0 12px 30px rgba(0,0,0,0.42), 0 0 22px ${accentColor}55`,
              transform: `rotate(${Math.sin(t * 0.9 + index) * 8}deg)`,
            }}
          >
            ₹
          </div>
        );
      })}
    </div>
  );
};

const PropIdea: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const glow = 0.55 + Math.sin(t * 3.4) * 0.12 + 0.1;
  return (
    <div style={{ position: 'absolute', left: '5%', top: '32%', width: 170, height: 210, transform: 'scale(0.78)', transformOrigin: 'top left', opacity: 0.72 }}>
      <div
        style={{
          position: 'absolute',
          left: 26,
          top: 8,
          width: 96,
          height: 96,
          borderRadius: '50%',
          background: `radial-gradient(circle at 36% 30%, #FFFBE8, ${accentColor} 70%)`,
          boxShadow: `0 0 ${44 * glow}px ${accentColor}99, 0 0 90px ${accentColor}44`,
          opacity: 0.94,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 56,
          top: 100,
          width: 36,
          height: 30,
          borderTopLeftRadius: 6,
          borderTopRightRadius: 6,
          background: '#D6DEEA',
        }}
      />
      <div style={{ position: 'absolute', left: 58, top: 132, width: 32, height: 8, borderRadius: 3, background: '#A9B6C9' }} />
      <div style={{ position: 'absolute', left: 58, top: 144, width: 32, height: 8, borderRadius: 3, background: '#94A2B7' }} />
      {[0, 1, 2, 3, 4].map((index) => {
        const angle = (index / 5) * Math.PI * 2 + t * 0.6;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: 74 + Math.cos(angle) * 78,
              top: 56 + Math.sin(angle) * 78,
              width: 7,
              height: 7,
              borderRadius: '50%',
              background: accentColor,
              opacity: 0.75,
              boxShadow: `0 0 12px ${accentColor}`,
            }}
          />
        );
      })}
    </div>
  );
};

const PropProcess: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <div style={{ position: 'absolute', left: '5%', bottom: '46%', width: 260, height: 200, transform: 'scale(0.58)', transformOrigin: 'bottom left', opacity: 0.6 }}>
      {[0, 1].map((index) => {
        const size = index === 0 ? 108 : 72;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: index === 0 ? 0 : 108,
              bottom: index === 0 ? 18 : 0,
              width: size,
              height: size,
              borderRadius: '50%',
              border: `12px dashed ${index === 0 ? accentColor : '#9FB4CF'}`,
              boxShadow: `inset 0 0 0 12px rgba(6,12,22,0.65)`,
              transform: `rotate(${t * (index === 0 ? 42 : -58)}deg)`,
              opacity: 0.9,
            }}
          />
        );
      })}
      <div
        style={{
          position: 'absolute',
          left: 118,
          bottom: 96,
          width: 44,
          height: 10,
          borderRadius: 4,
          background: '#FFFFFF',
          opacity: 0.7,
        }}
      />
    </div>
  );
};

const PropWarning: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const pulse = 0.6 + Math.abs(Math.sin(t * 2.6)) * 0.4;
  return (
    <div
      style={{
        position: 'absolute',
        right: '8%',
        bottom: '46%',
        width: 150,
        height: 140,
        transform: 'scale(0.58)',
        transformOrigin: 'bottom right',
        opacity: 0.72,
        filter: `drop-shadow(0 0 ${22 * pulse}px ${accentColor}aa)`,
      }}
    >
      <svg viewBox="0 0 150 140" aria-hidden>
        <path
          d="M75 6 L146 130 Q75 142 4 130 Z"
          fill={`${accentColor}2E`}
          stroke="#FFD166"
          strokeWidth={7}
          strokeLinejoin="round"
        />
        <path d="M75 44 L75 92" stroke="#FFD166" strokeWidth={10} strokeLinecap="round" />
        <circle cx={75} cy={112} r={7} fill="#FFD166" />
      </svg>
    </div>
  );
};

const PropData: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <div style={{ position: 'absolute', right: '5%', bottom: '46%', width: 220, height: 190, display: 'flex', alignItems: 'flex-end', gap: 14, transform: 'scale(0.58)', transformOrigin: 'bottom right', opacity: 0.6 }}>
      {[0, 1, 2, 3, 4].map((index) => {
        const grow = Math.min(1, Math.max(0, (t - index * 0.12) / 0.8));
        const eased = 1 - Math.pow(1 - grow, 3);
        const height = (58 + hash(index * 4.4) * 120) * eased;
        return (
          <div
            key={index}
            style={{
              flex: 1,
              height,
              borderRadius: '5px 5px 2px 2px',
              background:
                index === 4
                  ? `linear-gradient(180deg, #FFFFFF, ${accentColor})`
                  : 'linear-gradient(180deg, rgba(226,236,250,0.9), rgba(96,124,166,0.55))',
              boxShadow: index === 4 ? `0 0 24px ${accentColor}77` : 'none',
            }}
          />
        );
      })}
    </div>
  );
};

const PropOrbit: React.FC<{ accentColor: string }> = ({ accentColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <div style={{ position: 'absolute', right: '4%', bottom: '42%', width: 260, height: 260, transform: 'scale(0.6)', transformOrigin: 'bottom right', opacity: 0.6 }}>
      {[0, 1, 2].map((index) => (
        <div
          key={index}
          style={{
            position: 'absolute',
            inset: index * 26,
            borderRadius: '50%',
            border: `2px solid ${accentColor}${index === 0 ? '55' : '2E'}`,
            transform: `rotate(${t * (14 + index * 9)}deg) scaleY(${0.42 + index * 0.1})`,
          }}
        />
      ))}
      {[0, 1].map((index) => {
        const angle = t * 1.1 + index * Math.PI;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: 122 + Math.cos(angle) * 96,
              top: 118 + Math.sin(angle) * 40,
              width: 16,
              height: 16,
              borderRadius: '50%',
              background: index === 0 ? accentColor : '#FFFFFF',
              boxShadow: `0 0 18px ${index === 0 ? accentColor : '#FFFFFF'}`,
            }}
          />
        );
      })}
    </div>
  );
};

export const CartoonWorld: React.FC<{
  accentColor: string;
  sceneIndex: number;
  motif?: CartoonMotif;
  motifText?: string;
}> = ({ accentColor, sceneIndex, motif, motifText = '' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const t = frame / fps;
  const resolvedMotif = motif ?? resolveMotif(motifText);

  const sky = light
    ? `linear-gradient(180deg, ${ad.palette.background} 0%, ${ad.palette.backgroundAlt} 46%, ${mixColors(ad.palette.backgroundAlt, accentColor, 0.18)} 86%, ${ad.palette.surface} 100%)`
    : `linear-gradient(180deg, #040814 0%, #0A1730 34%, #14284A 62%, ${withAlpha(accentColor, 0.16)} 88%, #0C1626 100%)`;

  return (
    <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', background: sky }}>
      <Stars accentColor={accentColor} />
      <Clouds accentColor={accentColor} />

      {/* Moon: the set's key light, with a slow halo breath. */}
      <div
        style={{
          position: 'absolute',
          right: '9%',
          top: '25%',
          width: 152,
          height: 152,
          borderRadius: '50%',
          background: light
            ? `radial-gradient(circle at 38% 32%, ${ad.palette.highlight} 0%, ${mixColors(ad.palette.highlight, accentColor, 0.5)} 58%, ${accentColor} 100%)`
            : `radial-gradient(circle at 38% 32%, #FFFDF2 0%, #F3E2BC 52%, ${accentColor} 100%)`,
          boxShadow: `0 0 90px ${withAlpha(accentColor, 0.33)}, 0 0 190px ${withAlpha(accentColor, 0.13)}`,
          opacity: 0.92,
          transform: `translateY(${Math.sin(t * 0.4) * 6}px)`,
        }}
      >
        <div
          style={{
            position: 'absolute',
            left: '24%',
            top: '30%',
            width: 26,
            height: 26,
            borderRadius: '50%',
            background: 'rgba(140,120,90,0.18)',
          }}
        />
        <div
          style={{
            position: 'absolute',
            left: '58%',
            top: '56%',
            width: 17,
            height: 17,
            borderRadius: '50%',
            background: 'rgba(140,120,90,0.14)',
          }}
        />
      </div>

      <Skyline accentColor={accentColor} sceneIndex={sceneIndex} />

      {/* Ground plane with a receding grid: the character needs a floor. */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: `${GroundLine * 100}%`,
          background: light
            ? `linear-gradient(180deg, ${withAlpha(accentColor, 0.2)} 0%, ${ad.palette.backgroundAlt} 32%, ${ad.palette.surfaceStrong} 100%)`
            : `linear-gradient(180deg, ${withAlpha(accentColor, 0.2)} 0%, #0A1220 32%, #060B14 100%)`,
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage: `linear-gradient(90deg, ${withAlpha(accentColor, 0.2)} 1px, transparent 1px)`,
            backgroundSize: '9% 100%',
            transform: 'perspective(420px) rotateX(58deg)',
            transformOrigin: 'top center',
            opacity: 0.5,
          }}
        />
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: 0,
            height: 3,
            background: `linear-gradient(90deg, transparent, ${accentColor}, transparent)`,
            opacity: 0.75,
          }}
        />
      </div>

      {resolvedMotif === 'growth' && <PropGrowth accentColor={accentColor} sceneIndex={sceneIndex} />}
      {resolvedMotif === 'money' && <PropMoney accentColor={accentColor} />}
      {resolvedMotif === 'idea' && <PropIdea accentColor={accentColor} />}
      {resolvedMotif === 'process' && <PropProcess accentColor={accentColor} />}
      {resolvedMotif === 'warning' && <PropWarning accentColor={accentColor} />}
      {resolvedMotif === 'data' && <PropData accentColor={accentColor} />}
      {resolvedMotif === 'orbit' && <PropOrbit accentColor={accentColor} />}

      {/* Foreground bokeh gives the set depth in front of the actors. */}
      {Array.from({ length: 7 }, (_, index) => {
        const x = hash(index * 8.3 + sceneIndex) * 100;
        const drift = Math.sin(t * (0.3 + hash(index) * 0.4) + index) * 10;
        return (
          <div
            key={index}
            style={{
              position: 'absolute',
              left: `${x}%`,
              bottom: `${4 + hash(index * 2.2) * 12}%`,
              width: 16 + hash(index * 3.1) * 26,
              height: 16 + hash(index * 3.1) * 26,
              borderRadius: '50%',
              background: `radial-gradient(circle, ${accentColor}66, transparent 72%)`,
              filter: 'blur(5px)',
              opacity: 0.5,
              transform: `translate(${drift}px, ${-drift * 0.4}px)`,
            }}
          />
        );
      })}
    </div>
  );
};
