import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  Loop,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { noise2D } from '@remotion/noise';
import type { CameraMotion, MotionTrack, SceneType, VisualTreatment } from '../types';
import { isLightPalette, mixColors, useArtDirection, withAlpha } from '../artDirection';

const sceneAccentColors: Record<SceneType, string> = {
  cinema_hero: '#D4AF37',
  three_d_globe: '#38BDF8',
  three_d_bars: '#A78BFA',
  candlestick_chart: '#34D399',
  split_compare: '#FB7185',
  step_list: '#22D3EE',
  cinema_outro: '#FBBF24',
  kinetic_type: '#E2E8F0',
  process_diagram: '#22C55E',
  editorial_montage: '#94A3B8',
  data_viz: '#60A5FA',
  character_explain: '#F3B45B',
  cartoon_story: '#C084FC',
  three_d_product: '#F472B6',
};

const LIGHT_TREATMENTS = new Set<VisualTreatment>([
  'documentary_lower_third', 'photo_essay', 'immersive_photo',
]);
const SIDE_TREATMENTS = new Set<VisualTreatment>([
  'editorial_split', 'cinematic_side_caption',
]);
const GRAPHIC_TREATMENTS = new Set<VisualTreatment>([
  'process_blueprint', 'data_stage', 'market_chart', 'vertical_timeline',
]);

export const CinemaBackdrop: React.FC<{
  mediaFile?: string;
  mediaFiles?: string[];
  mediaKind?: 'video' | 'image' | 'none';
  cameraMotion?: CameraMotion;
  sceneType?: SceneType;
  visualTreatment?: VisualTreatment;
  sceneIndex?: number;
  motionDurationInFrames?: number;
  beatSync?: boolean;
  beatTimestamps?: number[];
  accentColor: string;
  isCinemaMode?: boolean;
  motionTrack?: MotionTrack;
  colorGrade?: string;
}> = ({
  mediaFile,
  mediaFiles = [],
  mediaKind = 'none',
  cameraMotion = 'zoom_in',
  sceneType,
  visualTreatment = 'documentary_lower_third',
  sceneIndex = 0,
  motionDurationInFrames,
  beatSync = false,
  beatTimestamps = [],
  accentColor,
  isCinemaMode = false,
  motionTrack,
  colorGrade = '',
}) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const { palette, background: bgAd, graphics } = ad;
  const light = isLightPalette(ad);
  const { durationInFrames, fps, width, height } = useVideoConfig();
  const totalMotionFrames = Math.max(1, motionDurationInFrames ?? durationInFrames);
  const progress = Math.min(1, Math.max(0, frame / totalMotionFrames));
  // Eased travel gives the shot a cinematic settle instead of a linear slide.
  const eased = Easing.inOut(Easing.cubic)(progress);
  const backdropAccent = accentColor || (sceneType ? sceneAccentColors[sceneType] : ad.palette.accent);
  // Every shot opens with a short punch-in pop, like a senior editor landing
  // a cut, then continues moving for the whole beat.
  const introFrames = Math.max(1, Math.min(14, Math.round(fps * 0.5)));
  const pop = interpolate(frame, [0, introFrames], [1.07, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });

  let scale = 1.035;
  let translateX = 0;
  let translateY = 0;
  switch (cameraMotion) {
    case 'zoom_in':
      scale = interpolate(eased, [0, 1], [1.03, 1.2]);
      break;
    case 'zoom_out':
      scale = interpolate(eased, [0, 1], [1.22, 1.035]);
      break;
    case 'pan_left':
      scale = 1.18;
      translateX = interpolate(eased, [0, 1], [width * 0.045, -width * 0.045]);
      break;
    case 'pan_right':
      scale = 1.18;
      translateX = interpolate(eased, [0, 1], [-width * 0.045, width * 0.045]);
      break;
    case 'dolly_push':
      scale = interpolate(eased, [0, 1], [1.0, 1.26]);
      translateY = interpolate(eased, [0, 1], [height * 0.016, -height * 0.022]);
      break;
    case 'tilt_up':
      scale = 1.16;
      translateY = interpolate(eased, [0, 1], [height * 0.045, -height * 0.045]);
      break;
    case 'tilt_down':
      scale = 1.16;
      translateY = interpolate(eased, [0, 1], [-height * 0.045, height * 0.045]);
      break;
    case 'drift_diagonal':
      scale = 1.18;
      translateX = interpolate(eased, [0, 1], [-width * 0.035, width * 0.035]);
      translateY = interpolate(eased, [0, 1], [height * 0.028, -height * 0.028]);
      break;
    case 'handheld':
      scale = 1.15;
      translateX = interpolate(progress, [0, 1], [width * 0.02, -width * 0.02]);
      translateY = interpolate(progress, [0, 1], [-height * 0.014, height * 0.014]);
      break;
    case 'static':
      // An intentional hold still breathes; a completely frozen plate fails QC.
      scale = interpolate(eased, [0, 1], [1.025, 1.065]);
      translateX = interpolate(eased, [0, 1], [-width * 0.006, width * 0.006]);
      break;
  }

  // Measured saliency motion track: keep the strongest subject anchored while
  // the crop travels from the start focus point to the end focus point.
  const track = motionTrack;
  const trackStartX = track ? (0.5 - (track.start?.x ?? 0.5)) * width * 0.42 : 0;
  const trackStartY = track ? (0.5 - (track.start?.y ?? 0.5)) * height * 0.34 : 0;
  const trackEndX = track ? (0.5 - (track.end?.x ?? 0.5)) * width * 0.42 : 0;
  const trackEndY = track ? (0.5 - (track.end?.y ?? 0.5)) * height * 0.34 : 0;
  const trackedX = interpolate(eased, [0, 1], [trackStartX, trackEndX]);
  const trackedY = interpolate(eased, [0, 1], [trackStartY, trackEndY]);
  const zoomStart = track?.zoomStart ?? 1.0;
  const zoomEnd = track?.zoomEnd ?? 1.06;
  const trackBoost = track ? interpolate(eased, [0, 1], [zoomStart, zoomEnd]) / 1.06 : 1;

  // Slow camera float: a real camera operator drifts, never vibrates.
  const floatX = noise2D(`media-float-x-${sceneIndex}`, frame / (fps * 2.6), 1) * 10;
  const floatY = noise2D(`media-float-y-${sceneIndex}`, sceneIndex + 5, frame / (fps * 2.8)) * 8;
  const rotation = noise2D(`media-rot-${sceneIndex}`, frame / (fps * 3.6), 3) * 0.55;
  const fallbackDriftX = noise2D(`fallback-x-${sceneIndex}`, frame / (fps * 3.4), 0) * 9;
  const fallbackDriftY = noise2D(`fallback-y-${sceneIndex}`, sceneIndex + 7, frame / (fps * 3.4)) * 7;
  const fallbackOrbX = noise2D(`fallback-orb-x-${sceneIndex}`, frame / (fps * 4.2), 2) * 16;
  const fallbackOrbY = noise2D(`fallback-orb-y-${sceneIndex}`, frame / (fps * 4.2), 9) * 12;

  const mediaTransform = `scale(${scale * pop * trackBoost}) translate(${translateX + floatX + trackedX}px, ${translateY + floatY + trackedY}px) rotate(${rotation}deg)`;

  const sequenceFiles = mediaFiles.filter((file) => typeof file === 'string' && file.length > 0);
  const imageFiles = sequenceFiles.length ? sequenceFiles : (mediaFile ? [mediaFile] : []);
  const slot = Math.min(imageFiles.length - 1, Math.floor(progress * imageFiles.length));
  const activeImage = imageFiles.length > 0 ? imageFiles[Math.max(0, slot)] : '';
  const previousImage = imageFiles.length > 1 && slot > 0 ? imageFiles[slot - 1] : '';
  const localProgress = imageFiles.length > 1 ? (progress * imageFiles.length) - slot : 1;
  const imageFade = slot === 0 ? 1 : interpolate(localProgress, [0, 0.16], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  const hasUsableMedia = (mediaKind === 'video' && Boolean(mediaFile))
    || (mediaKind === 'image' && Boolean(activeImage));

  // Palette-driven fallback fields. Each art direction selects its own
  // background grammar (solid / wash / split / grid), glow and angle, so a
  // media-free scene no longer falls back to the same navy gradient every reel.
  const bg = palette.background;
  const bgAlt = palette.backgroundAlt;
  const glow = Math.max(0.08, Math.min(0.6, bgAd.glow || 0.3));
  const accentTint = withAlpha(backdropAccent, glow);
  const accentSoft = withAlpha(backdropAccent, glow * 0.56);
  const accentFaint = withAlpha(backdropAccent, glow * 0.24);
  const kindBackground = bgAd.kind === 'solid'
    ? `linear-gradient(${bgAd.angle}deg, ${bg} 0%, ${bgAlt} 100%)`
    : bgAd.kind === 'split'
      ? `linear-gradient(${bgAd.angle}deg, ${bg} 0 46%, ${mixColors(bg, bgAlt, 0.72)} 46% 62%, ${bgAlt} 62% 100%)`
      : `linear-gradient(${bgAd.angle}deg, ${bg} 0%, ${mixColors(bg, bgAlt, 0.75)} 48%, ${bgAlt} 100%)`;

  const fallbackBackground = visualTreatment === 'comparative_split'
    ? `linear-gradient(105deg,${withAlpha(palette.accent2, 0.26)}, ${bg} 49%, ${withAlpha(backdropAccent, 0.24)}),${bg}`
    : visualTreatment === 'kinetic_typography'
      ? `repeating-linear-gradient(${bgAd.angle}deg,${accentFaint} 0 2px,transparent 2px 22px),${kindBackground}`
      : kindBackground;

  const scrimBase = light ? mixColors(bg, '#FFFFFF', 0.16) : mixColors(bg, '#000000', 0.5);
  const scrim = !hasUsableMedia
    ? `linear-gradient(0deg,${withAlpha(scrimBase, 0.42)} 0%,${withAlpha(scrimBase, 0.12)} 52%,${withAlpha(scrimBase, 0.04)} 100%)`
    : LIGHT_TREATMENTS.has(visualTreatment)
      ? `linear-gradient(0deg,${withAlpha(scrimBase, 0.82)} 0%,${withAlpha(scrimBase, 0.28)} 37%,${withAlpha(scrimBase, 0.04)} 68%)`
      : SIDE_TREATMENTS.has(visualTreatment)
        ? (visualTreatment === 'editorial_split'
          ? `linear-gradient(90deg,${withAlpha(scrimBase, 0.88)} 0%,${withAlpha(scrimBase, 0.54)} 48%,${withAlpha(scrimBase, 0.05)} 83%)`
          : `linear-gradient(270deg,${withAlpha(scrimBase, 0.9)} 0%,${withAlpha(scrimBase, 0.5)} 43%,${withAlpha(scrimBase, 0.04)} 82%)`)
        : GRAPHIC_TREATMENTS.has(visualTreatment) || visualTreatment === 'comparative_split'
          ? `linear-gradient(180deg,${withAlpha(scrimBase, 0.78)} 0%,${withAlpha(scrimBase, 0.46)} 42%,${withAlpha(scrimBase, 0.84)} 100%)`
          : visualTreatment === 'kinetic_typography' || visualTreatment === 'cinema_end_frame'
            ? `radial-gradient(ellipse at center,${withAlpha(scrimBase, 0.16)},${withAlpha(scrimBase, 0.58)} 92%)`
            : `linear-gradient(180deg,${withAlpha(scrimBase, 0.22)} 0%,${withAlpha(scrimBase, 0.05)} 34%,${withAlpha(scrimBase, 0.8)} 100%)`;
  const mediaWash = light ? withAlpha(mixColors(bg, '#FFFFFF', 0.2), hasUsableMedia ? 0.36 : 0) : 'transparent';

  // Data and process treatments layer measured labels over the backdrop. A
  // sharp photograph of an exchange-rate board underneath produced OCR
  // collisions with the overlay numbers, so graphic beats deliberately soften
  // their source image into texture instead of competing typography.
  const gradeLift = /warm|teal|film|grain/i.test(colorGrade)
    ? ' saturate(1.06) contrast(1.04)'
    : /clean|neutral|soft/i.test(colorGrade)
      ? ' saturate(1.03) contrast(1.02)'
      : ' saturate(1.12) contrast(1.06)';
  const photoFilter = GRAPHIC_TREATMENTS.has(visualTreatment) || visualTreatment === 'comparative_split'
    ? 'blur(9px) saturate(0.58) contrast(0.88) brightness(0.46)'
    : LIGHT_TREATMENTS.has(visualTreatment)
      ? `saturate(1.1) contrast(1.06) brightness(0.98)${gradeLift}`
      : `saturate(1.24) contrast(1.12) brightness(0.93)${gradeLift}`;

  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: palette.background }}>
      {mediaFile && mediaKind === 'video' && (
        <AbsoluteFill style={{ transform: mediaTransform }}>
          <Loop durationInFrames={totalMotionFrames}>
            <OffthreadVideo
              src={staticFile(mediaFile)}
              muted
              style={{ width: '100%', height: '100%', objectFit: 'cover', filter: photoFilter }}
            />
          </Loop>
        </AbsoluteFill>
      )}

      {mediaKind === 'image' && activeImage && (
        <AbsoluteFill style={{ transform: mediaTransform }}>
          {previousImage && (
            <Img
              src={staticFile(previousImage)}
              style={{ width: '100%', height: '100%', objectFit: 'cover', filter: photoFilter }}
            />
          )}
          <Img
            src={staticFile(activeImage)}
            style={{
              width: '100%', height: '100%', objectFit: 'cover',
              filter: photoFilter, opacity: imageFade,
            }}
          />
        </AbsoluteFill>
      )}

      {(!mediaFile || mediaKind === 'none') && (
        <>
          {/* No media: paint the move into the gradients themselves. Wrapping
              full-frame blend layers in a transform made Chromium re-sample the
              already-drawn type layer, which ghosted whole headlines into the
              backdrop. */}
          <AbsoluteFill style={{
            background: fallbackBackground,
            backgroundPosition: `${52 + fallbackDriftX}% ${48 + fallbackDriftY}%`,
          }} />
          <AbsoluteFill style={{
            background: `radial-gradient(circle at ${50 + fallbackOrbX}% ${44 + fallbackOrbY}%, ${withAlpha(backdropAccent, 0.3)} 0%, ${withAlpha(palette.accent2, 0.12)} 26%, transparent 56%)`,
            opacity: light ? 0.55 : 0.9,
          }} />
          <AbsoluteFill style={{
            background: `radial-gradient(circle at ${28 - fallbackOrbX * 0.6}% ${68 - fallbackOrbY * 0.4}%, ${withAlpha(palette.accent2, 0.18)} 0%, transparent 40%)`,
            opacity: light ? 0.5 : 0.8,
          }} />
        </>
      )}

      {hasUsableMedia && (
        <AbsoluteFill style={{ background: mediaWash }} />
      )}

      <AbsoluteFill style={{ background: scrim }} />

      {(GRAPHIC_TREATMENTS.has(visualTreatment) || bgAd.grid || bgAd.kind === 'grid') && (
        <AbsoluteFill style={{
          opacity: graphics.intensity * 0.42,
          backgroundImage: `linear-gradient(${withAlpha(palette.ink, light ? 0.2 : 0.14)} 1px,transparent 1px),linear-gradient(90deg,${withAlpha(palette.ink, light ? 0.2 : 0.14)} 1px,transparent 1px)`,
          backgroundSize: '42px 42px',
          backgroundPosition: `${(frame * 0.16) % 42}px ${(frame * 0.1) % 42}px`,
          maskImage: 'linear-gradient(90deg,transparent,black 28%,black 88%,transparent)',
        }} />
      )}

      {(visualTreatment === 'editorial_cover' || visualTreatment === 'cinema_end_frame') && (
        <AbsoluteFill style={{
          border: `1px solid ${withAlpha(palette.ink, light ? 0.22 : 0.14)}`,
          borderRadius: ad.layout.cardRadius > 0 ? Math.min(30, ad.layout.cardRadius) : 0,
          margin: '3.5%',
          pointerEvents: 'none',
          opacity: 0.8,
        }} />
      )}

      {isCinemaMode && (
        <>
          <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 54, background: mixColors(palette.background, '#000000', 0.72), zIndex: 40 }} />
          <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: 54, background: mixColors(palette.background, '#000000', 0.72), zIndex: 40 }} />
        </>
      )}
    </AbsoluteFill>
  );
};
