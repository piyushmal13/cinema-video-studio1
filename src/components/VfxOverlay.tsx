import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';
import { isLightPalette, mixColors, useArtDirection, withAlpha } from '../artDirection';

type Props = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const clamp01 = (value: number) => Math.max(0, Math.min(1, value));

const hash = (text: string): number => {
  let value = 2166136261;
  for (let index = 0; index < text.length; index += 1) {
    value ^= text.charCodeAt(index);
    value = Math.imul(value, 16777619);
  }
  return Math.abs(value);
};

/**
 * Playbook VFX layer. Every cue is deterministic from frame time and the
 * scene's authored playbook metadata, so renders are reproducible and cheap.
 */
export const VfxOverlay: React.FC<Props> = ({ scene, themeColor, isLandscape = false }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const cue = String(scene.vfxCue || '').toLowerCase();
  const seconds = frame / fps;
  const seed = hash(`${scene.headline || scene.beatLabel || cue}:${scene.storyRole || ''}`);
  const accent = scene.accentColor || themeColor || ad.palette.accent;
  const accent2 = ad.palette.accent2 || accent;
  // Light palette uses the ink token for specular flashes so they never wash out.
  const glow = ad.palette.highlight || '#FFFFFF';
  const ink = ad.palette.ink;
  const dark = light ? ad.palette.background : mixColors(ad.palette.background, '#000000', 0.35);
  const labelFamily = ad.typography.labelFamily;
  const panelFill = withAlpha(light ? ad.palette.surfaceStrong : mixColors(ad.palette.surfaceStrong, '#000000', 0.35), 0.86);
  const mod = (value: number, size: number) => ((value % size) + size) % size;
  const flash = (startFrame: number, hold = 5, peak = 0.42) => {
    if (frame < startFrame) return 0;
    const t = frame - startFrame;
    return t < hold ? peak : Math.max(0, peak * (1 - (t - hold) / 12));
  };

  const common: React.CSSProperties = { pointerEvents: 'none', zIndex: 24 };
  const overlays: React.ReactNode[] = [];

  // A very short light flash on strong cues gives the cut a crisp impact.
  if (cue === 'impact_flash') {
    const alpha = flash(0, 4, 0.42);
    overlays.push(
      <AbsoluteFill key="flash" style={{ background: `radial-gradient(circle at 50% 46%, ${glow} 0%, ${withAlpha(accent, 0.53)} 34%, transparent 72%)`, opacity: alpha }} />,
    );
  }

  if (cue === 'light_sweep') {
    const cycle = mod(frame, Math.round(fps * 2.6));
    const x = interpolate(cycle, [0, fps * 2.6], [-60, 160], { extrapolateRight: 'clamp' });
    overlays.push(
      <div key="sweep" style={{
        position: 'absolute', inset: '-30%',
        transform: `translateX(${x}%) rotate(18deg)`,
        width: '42%', height: '160%',
        background: `linear-gradient(90deg, transparent, ${withAlpha(glow, 0.19)} 38%, ${withAlpha(accent, 0.31)} 50%, ${withAlpha(glow, 0.19)} 62%, transparent)`,
        filter: 'blur(10px)', opacity: 0.72,
      }} />,
    );
  }

  if (cue === 'lens_flare') {
    const pulse = 0.6 + 0.25 * Math.sin(seconds * 2.4 + (seed % 7));
    overlays.push(
      <React.Fragment key="flare">
        <div style={{
          position: 'absolute', left: '66%', top: '18%', width: '48%', height: '48%',
          transform: 'translate(-50%, -50%)',
          background: `radial-gradient(circle, ${glow} 0%, ${withAlpha(accent, 0.67)} 12%, ${withAlpha(accent, 0.19)} 34%, transparent 68%)`,
          opacity: pulse, mixBlendMode: 'screen',
        }} />
        <div style={{
          position: 'absolute', left: '48%', top: '21%', width: '56%', height: 3,
          transform: 'rotate(-8deg)',
          background: `linear-gradient(90deg, transparent, ${withAlpha(glow, 0.6)}, ${accent}, ${withAlpha(glow, 0.6)}, transparent)`,
          opacity: pulse * 0.8, filter: 'blur(1px)',
        }} />
      </React.Fragment>,
    );
  }

  if (cue === 'speed_lines') {
    const burst = flash(0, 6, 0.55) + flash(Math.round(fps * 1.1), 4, 0.3);
    const lines = Array.from({ length: 16 }).map((_, index) => {
      const angle = (index / 16) * 360 + (seed % 20);
      const offset = mod(frame * (14 + (index % 5) * 4), width * 0.55);
      return (
        <div key={index} style={{
          position: 'absolute', left: '50%', top: '50%', width: '46%', height: 2,
          transformOrigin: '0 50%',
          transform: `rotate(${angle}deg) translateX(${22 + offset}%)`,
          background: `linear-gradient(90deg, transparent, ${index % 2 ? withAlpha(glow, 0.8) : accent})`,
          opacity: 0.15 + burst,
        }} />
      );
    });
    overlays.push(<AbsoluteFill key="speed" style={{ overflow: 'hidden' }}>{lines}</AbsoluteFill>);
  }

  if (cue === 'news_ticker') {
    const slide = interpolate(frame, [0, fps * 0.45], [0, 1], { extrapolateRight: 'clamp' });
    const tickerText = [scene.headline,scene.marketSymbol,scene.sourceNote].filter(Boolean).join("  •  ")+"  •  ";
    overlays.push(
      <React.Fragment key="ticker">
        <div style={{
          position: 'absolute', left: 0, right: 0,
          top: isLandscape ? '7%' : '6.2%', height: 3,
          background: accent, opacity: 0.9 * slide,
        }} />
        <div style={{
          position: 'absolute', left: 0, right: 0, top: isLandscape ? '8.4%' : '7.4%',
          height: 24, overflow: 'hidden',
          background: panelFill,
          borderTop: `1px solid ${withAlpha(accent, 0.4)}`, borderBottom: `1px solid ${withAlpha(accent, 0.2)}`,
          transform: `translateY(${(1 - slide) * -16}px)`, opacity: slide,
        }}>
          <div style={{
            whiteSpace: 'nowrap',
            fontFamily: labelFamily, fontWeight: ad.typography.labelWeight, fontSize: 11,
            letterSpacing: '0.14em', lineHeight: '24px', color: ink,
            transform: `translateX(${-mod(frame * 2.2, width)}px)`,
          }}>{tickerText.repeat(4)}</div>
        </div>
      </React.Fragment>,
    );
  }

  if (cue === 'data_focus' || cue === 'ui_highlight') {
    const pulse = 0.55 + 0.35 * Math.sin(seconds * 4.2);
    const bracket: React.CSSProperties = {
      position: 'absolute', width: 46, height: 46,
      borderTop: `2px solid ${accent}`, borderLeft: `2px solid ${accent}`,
      opacity: pulse,
    };
    overlays.push(
      <React.Fragment key="focus">
        <div style={{ ...bracket, left: '8%', top: isLandscape ? '22%' : '24%' }} />
        <div style={{ ...bracket, right: '8%', bottom: isLandscape ? '24%' : '28%', transform: 'rotate(180deg)' }} />
        <div style={{
          position: 'absolute', left: '10%', right: '10%',
          top: `${mod(frame * 0.35, height * 0.55) + height * 0.2}px`, height: 1,
          background: `linear-gradient(90deg, transparent, ${withAlpha(accent, 0.67)}, transparent)`,
          opacity: 0.35,
        }} />
      </React.Fragment>,
    );
  }

  if (cue === 'diagram_build') {
    const progress = clamp01(frame / (fps * 1.3));
    overlays.push(
      <svg key="diagram" viewBox="0 0 400 700" preserveAspectRatio="none" style={{
        position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.72,
      }}>
        <g stroke={accent} strokeWidth="2" fill="none">
          <path d="M92 430 L200 330 L312 404" strokeDasharray="460" strokeDashoffset={460 * (1 - progress)} />
          <path d="M200 330 L200 180" strokeDasharray="180" strokeDashoffset={180 * (1 - clamp01(progress * 1.3 - 0.25))} />
        </g>
        {[
          { x: 92, y: 430, show: 0.05 },
          { x: 200, y: 330, show: 0.25 },
          { x: 312, y: 404, show: 0.45 },
          { x: 200, y: 180, show: 0.7 },
        ].map((node, index) => (
          <circle key={index} cx={node.x} cy={node.y} r={progress >= node.show ? 9 : 0}
            fill={index === 3 ? glow : accent} stroke={glow} strokeWidth="2" />
        ))}
      </svg>,
    );
  }

  if (cue === 'grid_surge') {
    const pulse = 0.25 + 0.2 * Math.sin(seconds * 3.6);
    overlays.push(
      <AbsoluteFill key="grid" style={{
        backgroundImage: `linear-gradient(${withAlpha(accent, 0.2)} 1px, transparent 1px), linear-gradient(90deg, ${withAlpha(accent, 0.2)} 1px, transparent 1px)`,
        backgroundSize: '46px 46px',
        opacity: pulse,
        transform: `perspective(900px) rotateX(52deg) scale(1.45) translateY(${mod(frame * 0.6, 46)}px)`,
        transformOrigin: '50% 70%',
      }} />,
    );
  }

  if (cue === 'type_glitch') {
    const active = frame < 8 || (frame > Math.round(fps * 0.9) && frame < Math.round(fps * 0.9) + 4);
    if (active) {
      overlays.push(
        <React.Fragment key="glitch">
          <div style={{ position: 'absolute', left: '-6%', right: '-6%', top: '36%', height: 7, background: withAlpha(accent, 0.73), transform: 'translateX(10px)', mixBlendMode: 'screen' }} />
          <div style={{ position: 'absolute', left: '-6%', right: '-6%', top: '41%', height: 3, background: withAlpha(glow, 0.8), transform: 'translateX(-14px)', mixBlendMode: 'screen' }} />
        </React.Fragment>,
      );
    }
  }

  if (cue === 'split_mask') {
    const open = interpolate(frame, [0, Math.round(fps * 0.4)], [0, 1], { extrapolateRight: 'clamp' });
    overlays.push(
      <React.Fragment key="split">
        <div style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: `${46 * open}%`, background: `linear-gradient(90deg, ${withAlpha(dark, 0.34)}, transparent)` }} />
        <div style={{ position: 'absolute', left: '50%', top: 0, bottom: 0, width: 2, background: `linear-gradient(180deg, transparent, ${accent}, transparent)`, opacity: 0.8 * open }} />
      </React.Fragment>,
    );
  }

  if (cue === 'particle_bloom') {
    const dots = Array.from({ length: 14 }).map((_, index) => {
      const localSeed = hash(`${seed}:${index}`);
      const x = (localSeed % 100);
      const y = ((localSeed >> 4) % 100);
      const drift = Math.sin(seconds * (0.8 + (index % 4) * 0.25) + index) * 14;
      const size = 4 + (index % 5) * 2;
      return (
        <div key={index} style={{
          position: 'absolute', left: `${x}%`, top: `${y + drift * 0.25}%`,
          width: size, height: size, borderRadius: '50%',
          background: index % 3 === 0 ? glow : accent,
          boxShadow: `0 0 ${size * 3}px ${accent}`,
          opacity: 0.35 + 0.25 * Math.sin(seconds * 2 + index),
          transform: `translate(${drift}px, ${-drift * 0.6}px)`,
        }} />
      );
    });
    overlays.push(<AbsoluteFill key="particles">{dots}</AbsoluteFill>);
  }

  if (cue === 'film_grain') {
    overlays.push(
      <AbsoluteFill key="grain" style={{
        opacity: 0.11, mixBlendMode: 'overlay',
        backgroundImage: `repeating-radial-gradient(circle at 17% 32%, ${withAlpha(light ? ink : '#FFFFFF', 0.8)} 0 1px, transparent 1px 3px)`,
        backgroundSize: `${mod(Math.round(seconds * 24), 3) + 3}px ${mod(Math.round(seconds * 24), 3) + 3}px`,
      }} />,
    );
  }

  // Final-cut director layer: per-second micro-beats drive a restrained
  // cinematic pulse, shaped shadow vignette and a soft warm/cool grade wash.
  const cut = scene.finalCut;
  if (cut) {
    const shadow = clamp01(Number(cut.shadowIntensity ?? 0.45));
    overlays.push(
      <AbsoluteFill
        key="finalcut-vignette"
        style={{
          background: `radial-gradient(ellipse at 50% 44%, transparent 42%, ${withAlpha(dark, 0.36)} 74%, ${withAlpha(dark, 0.86)} 100%)`,
          opacity: 0.46 + shadow * 0.42,
          mixBlendMode: 'multiply',
        }}
      />,
    );
    const warm = /warm/i.test(cut.colorGrade || cut.palette || '');
    const cool = /teal|cool/i.test(cut.colorGrade || cut.palette || '');
    overlays.push(
      <AbsoluteFill
        key="finalcut-grade"
        style={{
          background: `linear-gradient(135deg, ${warm ? withAlpha(ad.palette.highlight, 0.24) : withAlpha(glow, 0.06)} 0%, transparent 44%, ${cool ? withAlpha(accent2, 0.24) : withAlpha(dark, 0.12)} 100%)`,
          mixBlendMode: 'soft-light',
          opacity: 0.9,
        }}
      />,
    );
    const beats = cut.microBeats || [];
    const active = beats.find((beat) => {
      const length = Math.max(0.12, Number(beat.durationSec ?? 0.22));
      return seconds >= beat.atSec && seconds <= beat.atSec + length + 0.12;
    });
    if (active) {
      const length = Math.max(0.12, Number(active.durationSec ?? 0.22));
      const progress = clamp01((seconds - active.atSec) / length);
      const strength = clamp01(Number(active.intensity ?? 0.5));
      const fade = Math.pow(1 - progress, 1.35) * strength;
      const event = active.event || 'light_pulse';
      const rand = (n: number) => ((seed * 9301 + n * 49297) % 233280) / 233280;
      overlays.push(
        <React.Fragment key="finalcut-beat">
          {event !== 'particle_burst' && (
            <AbsoluteFill
              style={{
                background: `radial-gradient(circle at ${event === 'light_pulse' ? '68% 26%' : '50% 44%'}, ${glow} 0%, ${withAlpha(accent, 0.4)} 24%, transparent 64%)`,
                opacity: fade * (event === 'shadow_shift' ? 0.12 : 0.24),
                mixBlendMode: 'screen',
              }}
            />
          )}
          {event === 'particle_burst' && (
            <AbsoluteFill style={{ background: `radial-gradient(circle at 48% 38%, ${withAlpha(accent, 0.27)} 0%, transparent 54%)`, opacity: fade * 0.55, mixBlendMode: 'screen' }}>
              {Array.from({ length: 16 }).map((_, index) => {
                const angle = rand(index) * Math.PI * 2;
                const distance = (18 + rand(index + 40) * 36) * progress;
                const size = 4 + rand(index + 80) * 8;
                return (
                  <div key={`p-${index}`} style={{
                    position: 'absolute', left: `${48 + Math.cos(angle) * distance}%`, top: `${38 + Math.sin(angle) * distance * 0.72}%`,
                    width: size, height: size, borderRadius: '50%',
                    background: index % 3 === 0 ? glow : accent,
                    boxShadow: `0 0 ${size * 2.2}px ${accent}`,
                    opacity: fade * (0.75 + rand(index + 120) * 0.25),
                    transform: `translate(-50%, -50%) scale(${1 - progress * 0.4})`,
                  }} />
                );
              })}
            </AbsoluteFill>
          )}
          {event === 'glitch_hit' && [0, 1, 2, 3].map((index) => {
            const top = 14 + rand(index + 200) * 66;
            const shift = (rand(index + 210) - 0.5) * 90 * (0.4 + progress);
            return (
              <div key={`g-${index}`} style={{
                position: 'absolute', left: '-6%', right: '-6%', top: `${top}%`,
                height: 4 + (index % 2) * 5, background: index % 2 ? withAlpha(glow, 0.87) : withAlpha(accent, 0.8),
                transform: `translateX(${shift}px)`, mixBlendMode: 'screen', opacity: fade * 0.85,
              }} />
            );
          })}
          {event === 'speed_ramp' && (
            <AbsoluteFill style={{ overflow: 'hidden' }}>
              {Array.from({ length: 12 }).map((_, index) => {
                const angle = (index / 12) * 360 + 9;
                const radius = 18 + progress * 48 + rand(index + 300) * 14;
                return (
                  <div key={`sp-${index}`} style={{
                    position: 'absolute', left: '50%', top: '46%', width: `${24 + rand(index + 320) * 26}%`, height: 2,
                    transformOrigin: '0 50%', transform: `rotate(${angle}deg) translateX(${radius * 0.55}%)`,
                    background: `linear-gradient(90deg, transparent, ${index % 2 ? withAlpha(glow, 0.9) : accent})`,
                    opacity: fade * 0.7,
                  }} />
                );
              })}
            </AbsoluteFill>
          )}
          {event === 'shadow_shift' && (
            <AbsoluteFill
              style={{
                background: `linear-gradient(${115 + progress * 40}deg, transparent 34%, ${withAlpha(dark, 0.52)} 50%, transparent 66%)`,
                transform: `translateX(${(0.5 - progress) * 22}%)`,
                opacity: 0.75 * (0.4 + strength * 0.6) * (1 - progress * 0.35),
              }}
            />
          )}
          {event === 'light_pulse' && (
            <div style={{
              position: 'absolute', left: `${62 - progress * 24}%`, top: '22%', width: '36%', height: 3,
              transform: 'rotate(-8deg)',
              background: `linear-gradient(90deg, transparent, ${withAlpha(glow, 0.87)}, ${accent}, transparent)`,
              filter: 'blur(0.6px)', opacity: fade * 0.9,
            }} />
          )}
          {(event === 'punch_in' || event === 'speed_ramp') && (
            <div
              style={{
                position: 'absolute', inset: '5%',
                border: `2px solid ${accent}`,
                borderRadius: 26,
                opacity: fade * 0.42,
                transform: `scale(${0.94 + progress * 0.08})`,
                boxShadow: `0 0 28px ${withAlpha(accent, 0.33)}`,
              }}
            />
          )}
          {event === 'caption_pop' && (
            <div
              style={{
                position: 'absolute', left: '8%', top: isLandscape ? '18%' : '23%',
                width: `${6 + progress * 58}%`, height: 5,
                borderRadius: 3, background: `linear-gradient(90deg, ${accent}, ${withAlpha(accent, 0.8)} 55%, transparent)`,
                boxShadow: `0 0 18px ${withAlpha(accent, 0.53)}`, opacity: fade * 0.95,
              }}
            />
          )}
        </React.Fragment>,
      );
    }
  }

  // Universal subtle accent corner ticks keep the frame alive even on plain cues.
  const breathe = 0.35 + 0.2 * Math.sin(seconds * 2.2 + (seed % 5));
  overlays.push(
    <React.Fragment key="corners">
      <div style={{ position: 'absolute', left: '4.5%', bottom: isLandscape ? '12%' : '18%', width: 34, height: 2, background: accent, opacity: breathe }} />
      <div style={{ position: 'absolute', right: '4.5%', top: isLandscape ? '10%' : '12%', width: 2, height: 26, background: accent, opacity: breathe }} />
    </React.Fragment>,
  );

  return (
    <AbsoluteFill style={common}>
      {overlays}
    </AbsoluteFill>
  );
};
