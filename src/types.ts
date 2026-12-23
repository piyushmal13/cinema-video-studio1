import type { ArtDirection, SceneDesignCue } from './artDirection';

export type SceneType =
  | 'cinema_hero'
  | 'three_d_globe'
  | 'three_d_bars'
  | 'candlestick_chart'
  | 'split_compare'
  | 'step_list'
  | 'cinema_outro'
  | 'kinetic_type'
  | 'process_diagram'
  | 'editorial_montage'
  | 'data_viz'
  | 'character_explain'
  | 'cartoon_story'
  | 'three_d_product';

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

export type CharacterStyle = 'stickman' | 'toon' | 'silhouette';

export type CameraMotion =
  | 'zoom_in' | 'zoom_out' | 'pan_left' | 'pan_right' | 'dolly_push'
  | 'tilt_up' | 'tilt_down' | 'drift_diagonal' | 'handheld' | 'static';

export type VisualTreatment =
  | 'hero_full_bleed' | 'documentary_lower_third' | 'editorial_split'
  | 'editorial_cover' | 'kinetic_typography' | 'vertical_timeline'
  | 'process_blueprint' | 'comparative_split' | 'data_stage'
  | 'market_chart' | 'orbit_stage' | 'cinema_end_frame'
  | 'immersive_photo' | 'photo_essay' | 'cinematic_side_caption'
  | 'glass_widgets' | 'studio_console' | 'minimal_kinetic'
  | 'floating_panels' | 'feature_stack' | 'dashboard_grid' | 'demo_cta'
  | 'character_stage' | 'walk_cycle' | 'product_stage';

export interface ProductMotion {
  look?: "mobile" | "signal" | "loop";
  impactFraction?: number;
  phase: 'hook' | 'fragment' | 'action' | 'reveal' | 'detail' | 'end';
  items: string[];
  focus: number;
  exampleNote?: string;
}

export interface MotionTrack {
  start?: { x?: number; y?: number };
  end?: { x?: number; y?: number };
  zoomStart?: number;
  zoomEnd?: number;
  confidence?: number;
  source?: string;
  smoothing?: string;
  trackedAtFps?: number;
}

export interface MicroBeat {
  atSec: number;
  durationSec?: number;
  event?: string;
  intensity?: number;
  onBeat?: boolean;
}

export interface FinalCutDirection {
  desk?: string;
  primaryDesk?: string;
  storyRole?: string;
  shotSize?: string;
  lens?: string;
  lighting?: string;
  shadowStyle?: string;
  colorGrade?: string;
  palette?: string;
  cameraMotion?: string;
  motionStyle?: string;
  transitionStyle?: string;
  vfxCue?: string;
  typography?: string;
  sfxLayer?: string;
  musicDynamics?: string;
  motionTrack?: MotionTrack;
  microBeats?: MicroBeat[];
  shadowIntensity?: number;
  blendReason?: string;
}

export interface SceneItem {
  type: SceneType;
  startSec: number;
  endSec: number;
  kicker: string;
  headline: string;
  subline?: string;
  statValue?: string;
  bullets?: string[];
  leftLabel?: string;
  rightLabel?: string;
  barValues?: { label: string; value: number }[];
  visualQuery?: string;
  /** Production-scoped seed from the storyboard; keeps repeated headlines from
   * producing identical generated artwork. */
  visualSeed?: number;
  mediaFile?: string;
  mediaFiles?: string[];
  mediaKind?: 'video' | 'image' | 'none';
  mediaMode?: 'video' | 'image' | 'still' | 'graphic';
  /** Provenance for media-free graphics. Emergency rescue must remain
   * distinguishable from a graphic intentionally authored by the director. */
  productMotion?: ProductMotion;
  graphicIntent?: 'director' | 'user' | 'fallback' | 'rescue';
  visualTreatment?: VisualTreatment;
  shotSize?: string;
  textSide?: 'left' | 'right';
  captionStyle?: 'ticker' | 'minimal' | 'documentary' | 'karaoke';
  mediaCredit?: string;
  transitionStyle?: 'cut' | 'dissolve' | 'push' | 'wipe' | 'flash';
  composition?: 'portrait' | 'widescreen';
  cameraMotion?: CameraMotion;
  sfxCue?: 'boom' | 'whoosh' | 'riser' | 'pulse';
  accentColor?: string;
  sourceNote?: string;
  editNote?: string;
  /** Verified IFX market fields. Present only when a live quote exists. */
  marketSymbol?: string;
  marketPrice?: number;
  marketChangePct?: number;
  marketPrevClose?: number;
  marketHigh?: number;
  marketLow?: number;
  marketAsOf?: string;
  marketSource?: string;
  dataSource?: string;
  /** Wire attribution for an attached news photograph. */
  newsHeadline?: string;
  newsSource?: string;
  newsTimestamp?: string;
  /** Explicit keyframe choreography produced by scripts/viral_craft.py. */
  craft?: import('./choreography/keyframes').SceneCraft;
  /** Master-director art direction (bounded strings, no facts). */
  lens?: string;
  lighting?: string;
  mood?: string;
  shot?: string;
  effects?: string[];
  artDirection?: string;
  /** Production art-direction cue for this scene (accent role, motif, reveal, composition). */
  designCue?: SceneDesignCue;
  /** Playbook story role, beat label and VFX cue from scripts/format_playbooks.py. */
  storyRole?: string;
  beatLabel?: string;
  vfxCue?: string;
  playbookKey?: string;
  /** Final-cut direction from scripts/cinematic_studio.py. */
  finalCut?: FinalCutDirection;
  /** Master approval score from scripts/master_approval.py. */
  masterApproval?: { approved?: boolean; score?: number; repairsApplied?: string[] };
  /** Animated character direction for character_explain / cartoon_story. */
  characterAction?: CharacterAction;
  characterStyle?: CharacterStyle;
  characterCount?: number;
  /** Illustrated prop family for the animated set. */
  motif?: string;
}

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export interface WordAnalysis {
  word: string;
  meaning?: string;
  source?: string;
  photoUrl?: string;
  necessary?: boolean;
}

export interface VideoProps extends Record<string, unknown> {
  title: string;
  hook?: string;
  hookType?: 'question' | 'contradiction' | 'stake' | 'reveal' | 'demo';
  brandTag: string;
  themeColor: string;
  mode: 'cinema' | 'shorts';
  format?: 'vertical' | 'landscape';
  viralMode?: 'phonk' | 'meme' | 'cinema' | 'newsroom' | 'commercial' | 'explainer' | 'travel' | 'story' | 'technology' | 'editorial';
  editingStyle?: string;
  /** Complete renderer-ready design system from scripts/art_direction.py. */
  artDirection?: ArtDirection;
  artDirectionSignature?: string;
  topicBrief?: Record<string, unknown>;
  masterDirection?: {
    source?: string;
    visualSystem?: { style?: string; medium?: string; palette?: string; typography?: string; mood?: string };
    camera?: { lens?: string; movementGrammar?: string; framing?: string; depthOfField?: string };
    marketing?: { caption?: string; hashtags?: string[]; cta?: string; coverIdea?: string };
  };
  storyShape?: string;
  playbookKey?: string;
  playbookTitle?: string;
  finalCut?: { winner?: string; winnerTitle?: string; winnerScore?: number; blends?: unknown[] };
  masterApproval?: { approved?: boolean; score?: number; repairsApplied?: string[] };
  motionSignature?: string;
  motionMotifs?: string[];
  beatSync?: boolean;
  beatTimestamps?: number[];
  /** Deterministic keyframe/choreography plan from scripts/viral_craft.py. */
  editPlan?: {
    version: number;
    jobId: string;
    totalDurationSec: number;
    patternInterruptScenes: number[];
    loopRhyme: boolean;
  };
  totalDurationSec: number;
  jobId?: string;
  scenes: SceneItem[];
  words: WordTiming[];
  wordAnalysis?: WordAnalysis[];
  editorDirection?: string[];
  voiceoverFile?: string;
  ambientScoreFile?: string;
  masterAudioFile?: string;
  sfxBoomFile?: string;
  sfxWhooshFile?: string;
  sfxPopFile?: string;
  sfxFiles?: Partial<Record<'boom' | 'whoosh' | 'pulse', string[]>>;
  isLandscape?: boolean;
}
