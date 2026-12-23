import React from 'react';
import { Easing } from 'remotion';
import type { SceneItem } from './types';
import { accent as legacyAccent } from './direction';

export type ArtDirectionTone = 'light' | 'dark' | 'vivid' | string;

export interface ArtDirectionPalette {
  key: string;
  name: string;
  background: string;
  backgroundAlt: string;
  surface: string;
  surfaceStrong: string;
  ink: string;
  muted: string;
  accent: string;
  accent2: string;
  highlight: string;
  onAccent: string;
  tone: ArtDirectionTone;
  brandAccent?: boolean;
}

export interface ArtDirectionTypography {
  key: string;
  name: string;
  headingStyle: 'sans' | 'serif' | 'condensed' | 'mono' | string;
  displayName: string;
  displayFamily: string;
  displayWeight: number;
  displayUppercase: boolean;
  displayItalic: boolean;
  displayTracking: string;
  displayLineHeight: number;
  bodyName: string;
  bodyFamily: string;
  bodyWeight: number;
  bodyLineHeight: number;
  labelName: string;
  labelFamily: string;
  labelWeight: number;
  labelTracking: string;
  labelTransform: string;
}

export interface ArtDirectionLayout {
  system: string;
  label: string;
  align: 'left' | 'center' | 'right' | string;
  accentShape: string;
  cardStyle: string;
  cardRadius: number;
  kickerStyle: string;
  bulletStyle: string;
  ruleStyle: string;
  paddingScale: number;
  titleScale: number;
}

export interface ArtDirectionBackground {
  kind: string;
  angle: number;
  glow: number;
  grid: boolean;
  texture: boolean;
}

export interface ArtDirectionGraphics {
  motif: string;
  signature: boolean;
  frame: string;
  intensity: number;
  sceneMotifs: string[];
}

export interface ArtDirectionMotion {
  transition: string;
  transitions: string[];
  easing: string;
  reveal: string;
  pacing: string;
  cameraMotions: string[];
  cutEverySeconds: number;
}

export interface ArtDirectionAtmosphere {
  key: string;
  name: string;
  grain: number;
  scanlines: number;
  sweep: number;
  vignette: number;
  halftone: number;
  lightLeak: number;
  bloom: number;
  signatureLayer: boolean;
}

export interface ArtDirectionCaptions {
  key: string;
  label?: string;
  style: string;
  font: string;
  weight: number;
  uppercase: boolean;
  activeColorMode: string;
  background: string;
  position: string;
  boxRadius: number;
  letterSpacing: string;
}

export interface ArtDirectionBrand {
  text: string;
  placement: string;
  style: string;
  show: boolean;
}

export interface SceneDesignCue {
  index?: number;
  role?: string;
  intent?: string;
  emphasis?: string;
  emotion?: string;
  composition?: string;
  align?: 'left' | 'center' | 'right' | string;
  motif?: string;
  accentRole?: 'accent' | 'accent2' | string;
  transition?: string;
  cameraMotion?: string;
  reveal?: string;
  accentColor?: string;
}

export interface ArtDirectionConcept {
  title: string;
  familyLabel: string;
  mood: string;
  thesis: string;
  tension: string;
  metaphor: string;
  emotionalArc: string[];
  creativeAngle: string;
  avoid: string[];
}

export interface ArtDirectionAudio {
  energy: string;
  sound: string;
  cutEverySeconds: number;
}

export interface ArtDirectionUniqueness {
  signature?: string;
  family?: string;
  paletteKey?: string;
  typographyKey?: string;
  layoutKey?: string;
  motifKey?: string;
  transitionKey?: string;
  captionKey?: string;
  recentFamiliesAvoided?: string[];
  recentPalettesAvoided?: string[];
  recentLayoutsAvoided?: string[];
  recentMotifsAvoided?: string[];
}

export interface ArtDirection {
  version: number;
  source: string;
  signature: string;
  family: string;
  familyLabel: string;
  seed?: string;
  format?: string;
  concept: ArtDirectionConcept;
  palette: ArtDirectionPalette;
  typography: ArtDirectionTypography;
  layout: ArtDirectionLayout;
  background: ArtDirectionBackground;
  graphics: ArtDirectionGraphics;
  motion: ArtDirectionMotion;
  atmosphere: ArtDirectionAtmosphere;
  captions: ArtDirectionCaptions;
  brand: ArtDirectionBrand;
  audio?: ArtDirectionAudio;
  sceneDirections?: SceneDesignCue[];
  uniqueness?: ArtDirectionUniqueness;
  rendererTokens?: Record<string, string>;
}

export const DEFAULT_ART_DIRECTION: ArtDirection = {
  version: 1,
  source: 'renderer-fallback',
  signature: 'legacy_fallback',
  family: 'nocturne_cinema',
  familyLabel: 'Nocturne Cinema',
  concept: {
    title: '',
    familyLabel: 'Nocturne Cinema',
    mood: 'cinematic, direct, considered',
    thesis: '',
    tension: '',
    metaphor: '',
    emotionalArc: [],
    creativeAngle: '',
    avoid: [],
  },
  palette: {
    key: 'nocturnal_navy',
    name: 'Nocturnal Navy & Brass',
    background: '#05080F',
    backgroundAlt: '#0D1524',
    surface: '#0D1624',
    surfaceStrong: '#111C2D',
    ink: '#F8FAFC',
    muted: '#CBD5E1',
    accent: '#D4AF37',
    accent2: '#38BDF8',
    highlight: '#FDE68A',
    onAccent: '#05080F',
    tone: 'dark',
  },
  typography: {
    key: 'montserrat_inter',
    name: 'Montserrat + Inter',
    headingStyle: 'sans',
    displayName: 'Montserrat',
    displayFamily: '"Montserrat", "Arial Black", system-ui, sans-serif',
    displayWeight: 900,
    displayUppercase: false,
    displayItalic: false,
    displayTracking: '-0.03em',
    displayLineHeight: 0.96,
    bodyName: 'Inter',
    bodyFamily: '"Inter", system-ui, sans-serif',
    bodyWeight: 500,
    bodyLineHeight: 1.34,
    labelName: 'JetBrains Mono',
    labelFamily: '"JetBrains Mono", monospace',
    labelWeight: 700,
    labelTracking: '0.2em',
    labelTransform: 'uppercase',
  },
  layout: {
    system: 'bottom_anchor',
    label: 'Bottom-anchored cinema block',
    align: 'left',
    accentShape: 'bar',
    cardStyle: 'tinted',
    cardRadius: 8,
    kickerStyle: 'plain',
    bulletStyle: 'dot',
    ruleStyle: 'gradient',
    paddingScale: 1,
    titleScale: 1.08,
  },
  background: {
    kind: 'wash',
    angle: 135,
    glow: 0.32,
    grid: false,
    texture: false,
  },
  graphics: {
    motif: 'grid',
    signature: true,
    frame: 'none',
    intensity: 0.5,
    sceneMotifs: ['grid'],
  },
  motion: {
    transition: 'cut',
    transitions: ['cut', 'dissolve', 'push', 'wipe', 'flash'],
    easing: 'snappy',
    reveal: 'rise',
    pacing: 'steady',
    cameraMotions: ['zoom_in', 'pan_right', 'dolly_push'],
    cutEverySeconds: 1.4,
  },
  atmosphere: {
    key: 'celluloid',
    name: 'Celluloid grain',
    grain: 0.2,
    scanlines: 0.16,
    sweep: 0.22,
    vignette: 0.5,
    halftone: 0,
    lightLeak: 0.08,
    bloom: 0.18,
    signatureLayer: true,
  },
  captions: {
    key: 'clean_lower',
    label: 'Clean lower caption',
    style: 'clean',
    font: 'body',
    weight: 700,
    uppercase: true,
    activeColorMode: 'accent',
    background: 'shadow',
    position: 'low',
    boxRadius: 4,
    letterSpacing: '0.01em',
  },
  brand: {
    text: '',
    placement: 'top_left',
    style: 'tracked',
    show: false,
  },
};

const asRecord = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};

const str = (value: unknown, fallback: string): string =>
  typeof value === 'string' && value.trim() ? value : fallback;

const num = (value: unknown, fallback: number): number =>
  typeof value === 'number' && Number.isFinite(value) ? value : fallback;

const bool = (value: unknown, fallback: boolean): boolean =>
  typeof value === 'boolean' ? value : fallback;

const stringList = (value: unknown, fallback: string[]): string[] =>
  Array.isArray(value)
    ? value.filter((item): item is string => typeof item === 'string' && item.trim().length > 0)
    : fallback;

function mergeSection<T extends Record<string, any>>(base: T, raw: unknown): T {
  const patch = asRecord(raw);
  if (Object.keys(patch).length === 0) return { ...base };
  const merged: Record<string, any> = { ...base };
  for (const key of Object.keys(base)) {
    const value = patch[key];
    if (value === undefined || value === null) continue;
    if (Array.isArray(base[key])) {
      if (Array.isArray(value)) merged[key] = value.filter((item) => typeof item === 'string');
    } else if (typeof base[key] === 'number') {
      if (typeof value === 'number' && Number.isFinite(value)) merged[key] = value;
    } else if (typeof base[key] === 'boolean') {
      if (typeof value === 'boolean') merged[key] = value;
    } else if (typeof base[key] === 'string') {
      if (typeof value === 'string' && value.length > 0) merged[key] = value;
    }
  }
  return merged as T;
}

/** Merge a production's art direction over safe renderer defaults. */
export function resolveArtDirection(raw: unknown): ArtDirection {
  const source = asRecord(raw);
  const hasStructured = Boolean(asRecord(source.palette).background);
  if (!hasStructured) return { ...DEFAULT_ART_DIRECTION };
  const palette = mergeSection(DEFAULT_ART_DIRECTION.palette, source.palette);
  const typography = mergeSection(DEFAULT_ART_DIRECTION.typography, source.typography);
  const layout = mergeSection(DEFAULT_ART_DIRECTION.layout, source.layout);
  const background = mergeSection(DEFAULT_ART_DIRECTION.background, source.background);
  const graphics = mergeSection(DEFAULT_ART_DIRECTION.graphics, source.graphics);
  const motion = mergeSection(DEFAULT_ART_DIRECTION.motion, source.motion);
  const atmosphere = mergeSection(DEFAULT_ART_DIRECTION.atmosphere, source.atmosphere);
  const captions = mergeSection(DEFAULT_ART_DIRECTION.captions, source.captions);
  const brand = mergeSection(DEFAULT_ART_DIRECTION.brand, source.brand);
  const conceptRaw = asRecord(source.concept);
  const concept: ArtDirectionConcept = {
    title: str(conceptRaw.title, ''),
    familyLabel: str(conceptRaw.familyLabel, str(source.familyLabel, DEFAULT_ART_DIRECTION.familyLabel)),
    mood: str(conceptRaw.mood, DEFAULT_ART_DIRECTION.concept.mood),
    thesis: str(conceptRaw.thesis, ''),
    tension: str(conceptRaw.tension, ''),
    metaphor: str(conceptRaw.metaphor, ''),
    emotionalArc: stringList(conceptRaw.emotionalArc, []),
    creativeAngle: str(conceptRaw.creativeAngle, ''),
    avoid: stringList(conceptRaw.avoid, []),
  };
  const sceneDirections = Array.isArray(source.sceneDirections)
    ? source.sceneDirections.filter((item): item is SceneDesignCue => Boolean(asRecord(item).index !== undefined || asRecord(item).composition))
    : [];
  const audioRaw = asRecord(source.audio);
  return {
    version: num(source.version, 2),
    source: str(source.source, 'creative-director-v2'),
    signature: str(source.signature, 'unknown'),
    family: str(source.family, DEFAULT_ART_DIRECTION.family),
    familyLabel: str(source.familyLabel, concept.familyLabel),
    seed: str(source.seed, ''),
    format: str(source.format, ''),
    concept,
    palette,
    typography,
    layout,
    background,
    graphics,
    motion,
    atmosphere,
    captions,
    brand,
    audio: Object.keys(audioRaw).length
      ? {
          energy: str(audioRaw.energy, 'steady'),
          sound: str(audioRaw.sound, ''),
          cutEverySeconds: num(audioRaw.cutEverySeconds, 1.4),
        }
      : undefined,
    sceneDirections,
    uniqueness: asRecord(source.uniqueness) as ArtDirectionUniqueness,
    rendererTokens: asRecord(source.rendererTokens) as Record<string, string>,
  };
}

export function legacyArtDirection(input: {
  title?: string;
  scenes?: SceneItem[];
  themeColor?: string;
  brandTag?: string;
  jobId?: string;
}): ArtDirection {
  const accent = legacyAccent(input.title || '', input.scenes || [], input.themeColor || '#D4AF37');
  const base = resolveArtDirection({
    ...DEFAULT_ART_DIRECTION,
    palette: {
      ...DEFAULT_ART_DIRECTION.palette,
      accent,
      onAccent: readableOn(accent),
      brandAccent: Boolean(input.themeColor && input.themeColor === accent),
    },
    brand: {
      text: input.brandTag || '',
      placement: 'top_left',
      style: 'tracked',
      show: Boolean(input.brandTag),
    },
    signature: `legacy_${String(input.jobId || input.title || 'film').slice(0, 24)}`,
  });
  return base;
}

export const ArtDirectionContext = React.createContext<ArtDirection>(DEFAULT_ART_DIRECTION);

export const ArtDirectionProvider: React.FC<{
  value: ArtDirection;
  children: React.ReactNode;
}> = ({ value, children }) => (
  <ArtDirectionContext.Provider value={value}>{children}</ArtDirectionContext.Provider>
);

export const useArtDirection = (): ArtDirection => React.useContext(ArtDirectionContext);

// ---------------------------------------------------------------------------
// Colour and typography helpers

export function hexToRgb(value: string): [number, number, number] {
  const clean = String(value || '').trim().replace('#', '');
  if (/^[0-9a-fA-F]{3}$/.test(clean)) {
    return [
      parseInt(clean[0] + clean[0], 16),
      parseInt(clean[1] + clean[1], 16),
      parseInt(clean[2] + clean[2], 16),
    ];
  }
  if (/^[0-9a-fA-F]{6}$/.test(clean)) {
    return [
      parseInt(clean.slice(0, 2), 16),
      parseInt(clean.slice(2, 4), 16),
      parseInt(clean.slice(4, 6), 16),
    ];
  }
  return [0, 0, 0];
}

export const isHexColor = (value: unknown): value is string =>
  typeof value === 'string' && /^#[0-9a-fA-F]{6}$/.test(value);

export function withAlpha(value: string, alpha: number): string {
  const clamped = Math.max(0, Math.min(1, alpha));
  const raw = String(value || '').trim();
  if (/^rgba?\(/i.test(raw)) {
    const parts = raw.replace(/rgba?\(|\)/g, '').split(',').map((part) => part.trim());
    if (parts.length >= 3) {
      return `rgba(${parts[0]}, ${parts[1]}, ${parts[2]}, ${clamped})`;
    }
  }
  const [r, g, b] = hexToRgb(raw);
  return `rgba(${r}, ${g}, ${b}, ${clamped})`;
}

export function mixColors(first: string, second: string, amount: number): string {
  const t = Math.max(0, Math.min(1, amount));
  const a = hexToRgb(first);
  const b = hexToRgb(second);
  const channel = (index: number) =>
    Math.round(a[index] + (b[index] - a[index]) * t).toString(16).padStart(2, '0');
  return `#${channel(0)}${channel(1)}${channel(2)}`.toUpperCase();
}

function luminance(value: string): number {
  const [r, g, b] = hexToRgb(value).map((raw) => {
    const c = raw / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(first: string, second: string): number {
  const a = luminance(first);
  const b = luminance(second);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

export function isLightPalette(ad: ArtDirection): boolean {
  if (ad.palette.tone === 'light') return true;
  if (ad.palette.tone === 'dark') return false;
  return luminance(ad.palette.background) > 0.45;
}

export function readableOn(background: string): string {
  return contrastRatio(background, '#FFFFFF') >= contrastRatio(background, '#05080F')
    ? '#FFFFFF'
    : '#05080F';
}

/** Accent colour safe to use for text on the production's background. */
export function readableAccent(ad: ArtDirection): string {
  const { accent, background, ink } = ad.palette;
  if (contrastRatio(accent, background) >= 2.6) return accent;
  return mixColors(accent, ink, 0.4);
}

export function fontFor(ad: ArtDirection, role: 'display' | 'body' | 'label'): string {
  if (role === 'display') return ad.typography.displayFamily;
  if (role === 'label') return ad.typography.labelFamily;
  return ad.typography.bodyFamily;
}

export function easingConfig(name: string): [number, number, number, number] {
  switch (String(name || '').toLowerCase()) {
    case 'snap':
    case 'snappy':
      return [0.16, 1, 0.3, 1];
    case 'silky':
      return [0.22, 0.8, 0.24, 1];
    case 'spring':
      return [0.34, 1.25, 0.64, 1];
    case 'smooth':
      return [0.4, 0, 0.2, 1];
    default:
      return [0.25, 0.8, 0.25, 1];
  }
}

export function easingFor(name: string) {
  return Easing.bezier(...easingConfig(name));
}

export function sceneCueFor(
  ad: ArtDirection,
  scene: SceneItem | undefined,
  index: number,
): SceneDesignCue {
  const direct = scene?.designCue;
  if (direct && typeof direct === 'object') return direct;
  const fallback = ad.sceneDirections?.[index];
  if (fallback && typeof fallback === 'object') return fallback;
  return {
    index,
    align: ad.layout.align === 'center' ? 'center' : 'left',
    motif: ad.graphics.motif,
    accentRole: 'accent',
    transition: ad.motion.transition,
    reveal: ad.motion.reveal,
  };
}

export function sceneAccentFor(
  ad: ArtDirection,
  scene: SceneItem | undefined,
  index: number,
  fallback?: string,
): string {
  const cue = sceneCueFor(ad, scene, index);
  if (isHexColor(cue.accentColor)) return cue.accentColor;
  if (isHexColor(scene?.accentColor)) return scene.accentColor;
  if (isHexColor(fallback)) return fallback as string;
  if (cue.accentRole === 'accent2') return ad.palette.accent2;
  return ad.palette.accent;
}

export function sceneRevealFor(ad: ArtDirection, scene: SceneItem | undefined, index: number): string {
  const cue = sceneCueFor(ad, scene, index);
  return cue.reveal || ad.motion.reveal || 'rise';
}

export function sceneMotifFor(ad: ArtDirection, scene: SceneItem | undefined, index: number): string {
  const cue = sceneCueFor(ad, scene, index);
  const list = ad.graphics.sceneMotifs?.length ? ad.graphics.sceneMotifs : [ad.graphics.motif];
  return cue.motif || list[index % list.length] || ad.graphics.motif || 'none';
}

/** Surface treatment derived from the production's card system. */
export function panelSurface(
  ad: ArtDirection,
  accent: string = ad.palette.accent,
): React.CSSProperties {
  const { palette, layout } = ad;
  const light = isLightPalette(ad);
  switch (layout.cardStyle) {
    case 'solid':
      return {
        background: palette.surfaceStrong,
        borderRadius: Math.max(0, layout.cardRadius),
        boxShadow: light ? `0 18px 46px ${withAlpha(palette.ink, 0.12)}` : `0 20px 54px ${withAlpha('#000000', 0.35)}`,
      };
    case 'glass':
      return {
        background: withAlpha(palette.surface, light ? 0.82 : 0.58),
        backdropFilter: 'blur(18px)',
        borderRadius: Math.max(0, layout.cardRadius),
        border: `1px solid ${withAlpha(palette.ink, light ? 0.12 : 0.18)}`,
        boxShadow: light ? `0 18px 46px ${withAlpha(palette.ink, 0.1)}` : `0 20px 54px ${withAlpha('#000000', 0.3)}`,
      };
    case 'ruled':
      return {
        background: withAlpha(palette.surface, light ? 0.9 : 0.64),
        borderRadius: Math.min(6, Math.max(0, layout.cardRadius)),
        borderTop: `1px solid ${withAlpha(palette.ink, 0.26)}`,
        borderBottom: `1px solid ${withAlpha(palette.ink, 0.26)}`,
      };
    case 'paper':
      return {
        background: mixColors(palette.surface, palette.ink, light ? 0.0 : 0.06),
        borderRadius: Math.max(0, Math.min(8, layout.cardRadius)),
        border: `1px solid ${withAlpha(palette.ink, 0.12)}`,
        boxShadow: light ? `0 14px 34px ${withAlpha(palette.ink, 0.14)}` : `0 18px 44px ${withAlpha('#000000', 0.32)}`,
      };
    case 'ribbon':
      return {
        background: withAlpha(palette.surfaceStrong, light ? 0.94 : 0.88),
        borderRadius: Math.max(0, layout.cardRadius),
        boxShadow: `inset 14px 0 0 ${accent}`,
      };
    case 'tinted':
      return {
        background: light
          ? `linear-gradient(135deg, ${withAlpha(palette.surface, 0.95)}, ${withAlpha(accent, 0.16)})`
          : `linear-gradient(135deg, ${withAlpha(accent, 0.24)}, ${withAlpha(palette.surface, 0.82)} 62%, ${withAlpha(palette.background, 0.72)})`,
        borderRadius: Math.max(0, layout.cardRadius),
        border: `1px solid ${withAlpha(accent, 0.32)}`,
        boxShadow: light ? `0 16px 40px ${withAlpha(palette.ink, 0.1)}` : `0 18px 48px ${withAlpha('#000000', 0.32)}`,
      };
    case 'none':
    default:
      return light
        ? {
            background: `linear-gradient(100deg, ${withAlpha(palette.surface, 0.88)} 0%, ${withAlpha(palette.surface, 0.56)} 74%, ${withAlpha(palette.surface, 0)} 100%)`,
            borderRadius: 0,
          }
        : {
            background: 'transparent',
            borderRadius: 0,
          };
  }
}

/** Accent geometry derived from the art direction's layout system. */
export function accentChrome(
  ad: ArtDirection,
  accent: string,
  side: 'left' | 'right' | 'top' | 'bottom' = 'left',
): React.CSSProperties {
  const shape = ad.layout.accentShape;
  const barSide = side === 'right' ? 'borderRight' : 'borderLeft';
  switch (shape) {
    case 'bar':
    case 'tape':
      return { [barSide]: `${shape === 'tape' ? 14 : 5}px solid ${accent}` } as React.CSSProperties;
    case 'underline':
      return { borderBottom: `4px solid ${accent}` };
    case 'frame':
      return { border: `1.5px solid ${withAlpha(accent, 0.8)}`, borderRadius: Math.max(0, ad.layout.cardRadius) };
    case 'rule':
      return { borderTop: `3px solid ${accent}` };
    case 'bracket':
      return {
        [barSide]: `3px solid ${accent}`,
        [side === 'right' ? 'borderTop' : 'borderTop']: `3px solid ${accent}`,
      } as React.CSSProperties;
    case 'dot':
      return { [barSide]: `6px dotted ${accent}` } as React.CSSProperties;
    case 'none':
    default:
      return {};
  }
}

export function borderSideFor(side: 'left' | 'right'): 'left' | 'right' {
  return side;
}

export function textShadowFor(ad: ArtDirection): string {
  return isLightPalette(ad)
    ? `0 2px 10px ${withAlpha(ad.palette.surface, 0.35)}`
    : `0 4px 30px ${withAlpha('#000000', 0.9)}, 0 2px 8px ${withAlpha('#000000', 0.72)}`;
}
