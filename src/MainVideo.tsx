import {accent, screenScene} from './direction';
import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { springTiming, TransitionSeries } from '@remotion/transitions';
import { fade } from '@remotion/transitions/fade';
import { slide } from '@remotion/transitions/slide';
import { wipe } from '@remotion/transitions/wipe';
import '@fontsource/montserrat/400.css';
import '@fontsource/montserrat/600.css';
import '@fontsource/montserrat/700.css';
import '@fontsource/montserrat/800.css';
import '@fontsource/montserrat/900.css';
import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import '@fontsource/jetbrains-mono/400.css';
import '@fontsource/jetbrains-mono/700.css';
import '@fontsource/jetbrains-mono/800.css';
import '@fontsource/noto-serif/500.css';
import '@fontsource/noto-serif/700.css';
import '@fontsource/noto-serif/700-italic.css';
import '@fontsource/space-grotesk/500.css';
import '@fontsource/space-grotesk/600.css';
import '@fontsource/space-grotesk/700.css';
import '@fontsource/oswald/500.css';
import '@fontsource/oswald/600.css';
import '@fontsource/oswald/700.css';
import '@fontsource/bebas-neue/400.css';
import '@fontsource/playfair-display/600.css';
import '@fontsource/playfair-display/700.css';
import '@fontsource/playfair-display/800.css';
import '@fontsource/playfair-display/900.css';
import '@fontsource/playfair-display/600-italic.css';
import '@fontsource/playfair-display/700-italic.css';
import '@fontsource/playfair-display/800-italic.css';
import '@fontsource/playfair-display/900-italic.css';
import '@fontsource/fraunces/600.css';
import '@fontsource/fraunces/700.css';
import '@fontsource/fraunces/800.css';
import '@fontsource/fraunces/900.css';
import '@fontsource/fraunces/600-italic.css';
import '@fontsource/fraunces/700-italic.css';
import '@fontsource/fraunces/800-italic.css';
import '@fontsource/fraunces/900-italic.css';
import rawVideoData from '../public/video_data.json';
import { CinemaBackdrop } from './components/CinemaBackdrop';
import { ThreeDScenes } from './components/ThreeDScenes';
import { SceneDirector } from './components/SceneDirector';
import { ViralScene } from './components/ViralScene';
import { CharacterScene } from './components/animation/CharacterScene';
import { ShotMotion } from './components/ShotMotion';
import { SceneChoreography } from './components/SceneChoreography';
import { EditorialAtmosphere } from './components/EditorialAtmosphere';
import { ProductMotionStage } from './components/ProductMotionStage';
import { VfxOverlay } from './components/VfxOverlay';
import { ProductionSignature } from './components/ProductionSignature';
import { ArtBrandTag, ArtFrame } from './components/ArtMotif';
import { VideoProps, SceneItem } from './types';
import {
  ArtDirectionProvider,
  contrastRatio,
  isLightPalette,
  legacyArtDirection,
  mixColors,
  panelSurface,
  readableAccent,
  readableOn,
  resolveArtDirection,
  sceneAccentFor,
  sceneCueFor,
  sceneMotifFor,
  textShadowFor,
  useArtDirection,
  withAlpha,
} from './artDirection';
import { resolveSceneCraft } from './choreography/keyframes';

const defaultVideoData = rawVideoData as VideoProps;

// One production keeps one cast identity across every character shot. The job
// seed still rotates the casting between reels, while sceneIndex continues to
// drive pose, gesture, environment and camera variation inside CharacterScene.
const stableCastSeed = (value: string): number => {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
};

const CAPTION_STOPWORDS = new Set([
  'a', 'an', 'and', 'as', 'at', 'be', 'but', 'by', 'can', 'do', 'does', 'for',
  'from', 'had', 'has', 'have', 'he', 'her', 'his', 'how', 'i', 'if', 'in',
  'into', 'is', 'it', 'its', 'may', 'might', 'must', 'my', 'no', 'not', 'of',
  'on', 'or', 'our', 'she', 'should', 'so', 'than', 'that', 'the', 'their',
  'then', 'they', 'this', 'to', 'was', 'we', 'were', 'what', 'when', 'which',
  'who', 'why', 'will', 'with', 'would', 'you', 'your',
]);

const isCaptionStopword = (word: string) =>
  CAPTION_STOPWORDS.has(word.toLowerCase().replace(/[^a-z0-9']/g, ''));

const phraseRange = (
  words: VideoProps['words'],
  activeIndex: number,
  maxWords: number,
) => {
  let start = activeIndex;
  while (
    start > 0
    && activeIndex - start + 1 < maxWords
    && words[start].start - words[start - 1].end <= 0.42
    && !/[.!?।]$/.test(words[start - 1].word)
  ) {
    start -= 1;
  }
  let end = activeIndex + 1;
  while (
    end < words.length
    && end - start < maxWords
    && words[end].start - words[end - 1].end <= 0.42
    && !/[.!?।]$/.test(words[end - 1].word)
  ) {
    end += 1;
  }
  // Do not strand a phrase on a connector such as "the" or "of". Pull in the
  // next content word, and pull back one word if the phrase starts on a connector.
  while (
    end < words.length
    && end - start < maxWords + 1
    && isCaptionStopword(words[end - 1].word)
    && words[end].start - words[end - 1].end <= 0.42
    && !/[.!?।]$/.test(words[end - 1].word)
  ) {
    end += 1;
  }
  if (
    start > 0
    && end - start < maxWords + 1
    && isCaptionStopword(words[start].word)
    && words[start].start - words[start - 1].end <= 0.42
    && !/[.!?।]$/.test(words[start - 1].word)
  ) {
    start -= 1;
  }
  return { start, end };
};

const CAPTION_STYLES = new Set(['clean', 'documentary', 'editorial', 'karaoke', 'ticker', 'box']);

const SubtitleOverlay: React.FC<{
  words: VideoProps['words'];
  scenes: SceneItem[];
  themeColor: string;
  isLandscape?: boolean;
  useAuthored?: boolean;
}> = ({ words, scenes, themeColor, isLandscape = false, useAuthored = false }) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const { fps, height } = useVideoConfig();
  const currentSec = frame / fps;
  if (!words || words.length === 0) return null;

  let activeIndex = words.findIndex(
    (word) => currentSec >= word.start - 0.1 && currentSec <= word.end + 0.18
  );
  if (activeIndex < 0) {
    const upcoming = words.findIndex((word) => word.start > currentSec);
    activeIndex = upcoming < 0 ? words.length - 1 : Math.max(0, upcoming - 1);
  }
  if (activeIndex < 0 || currentSec < words[activeIndex].start - 0.2
    || currentSec > words[activeIndex].end + 0.34) return null;

  const scene = scenes.find(
    (item) => currentSec >= item.startSec && currentSec <= item.endSec
  );
  const caps = ad.captions;
  const legacyStyle = scene?.captionStyle || '';
  const rawStyle = useAuthored ? (caps.style || 'clean') : (legacyStyle || caps.style || 'clean');
  const style = CAPTION_STYLES.has(rawStyle) ? rawStyle : 'clean';
  const karaoke = style === 'karaoke';
  const documentary = style === 'documentary';
  const editorial = style === 'editorial';
  const ticker = style === 'ticker';
  const box = style === 'box';
  const maxWords = isLandscape ? (ticker ? 5 : 4) : (ticker ? 4 : 3);
  const { start, end } = phraseRange(words, activeIndex, maxWords);
  const visibleWords = words.slice(start, end);
  const baseSize = height * (isLandscape ? 0.028 : 0.026);
  const fontSize = Math.max(30, Math.min(
    karaoke ? 56 : ticker ? 32 : editorial ? 48 : 50,
    baseSize * (editorial ? 1.04 : 1),
  ));

  const light = isLightPalette(ad);
  const role = ticker ? 'label' : editorial ? 'display' : caps.font;
  const family = role === 'display'
    ? ad.typography.displayFamily
    : role === 'label'
      ? ad.typography.labelFamily
      : ad.typography.bodyFamily;
  const weight = ticker
    ? ad.typography.labelWeight
    : editorial
      ? Math.min(ad.typography.displayWeight, 700)
      : (caps.weight || 700);
  const uppercase = ticker || editorial ? false : Boolean(caps.uppercase);
  const letterSpacing = ticker
    ? (caps.letterSpacing || '0.02em')
    : editorial
      ? '0em'
      : (caps.letterSpacing || '0.01em');
  const activeMode = karaoke || ticker
    ? 'onAccent'
    : box
      ? 'highlight'
      : (caps.activeColorMode || 'accent');
  const bgMode = ticker
    ? 'bar'
    : documentary
      ? (caps.background || 'underline')
      : karaoke || box
        ? 'pill'
        : editorial
          ? 'none'
          : (caps.background || 'shadow');
  const position = caps.position || 'low';
  const bottomPct = position === 'mid_low'
    ? (isLandscape ? '8%' : '15%')
    : position === 'lower'
      ? (isLandscape ? '5.4%' : '10.4%')
      : (isLandscape ? '4.6%' : '8.4%');
  const boxRadius = Math.max(0, typeof caps.boxRadius === 'number' ? caps.boxRadius : (karaoke ? 7 : 4));
  const accent = themeColor || ad.palette.accent;
  const onAccent = ad.palette.onAccent || readableOn(accent);
  const highlight = contrastRatio(ad.palette.highlight, ad.palette.background) >= 2.2
    ? ad.palette.highlight
    : mixColors(accent, ad.palette.ink, 0.45);
  const activeColor = activeMode === 'onAccent'
    ? onAccent
    : activeMode === 'highlight'
      ? highlight
      : accent;
  const pillActive = activeMode === 'onAccent';
  const underlineActive = !pillActive && (documentary || bgMode === 'underline');

  const containerBg = bgMode === 'bar'
    ? withAlpha(light ? ad.palette.surfaceStrong : mixColors(ad.palette.surfaceStrong, '#05080F', 0.45), 0.94)
    : bgMode === 'pill'
      ? withAlpha(light ? ad.palette.surfaceStrong : ad.palette.surface, 0.84)
      : 'transparent';
  const containerPadding = bgMode === 'bar'
    ? '7px 13px'
    : bgMode === 'pill'
      ? '7px 14px'
      : bgMode === 'underline'
        ? '4px 10px'
        : '0 4px';
  const containerRadius = bgMode === 'bar'
    ? Math.min(10, Math.max(2, boxRadius))
    : bgMode === 'pill'
      ? Math.max(8, boxRadius)
      : 0;
  const containerShadow = bgMode === 'bar' || bgMode === 'pill'
    ? (light ? `0 10px 28px ${withAlpha(ad.palette.ink, 0.12)}` : '0 12px 30px rgba(0,0,0,0.35)')
    : undefined;

  return (
    <div style={{
      position: 'absolute',
      bottom: bottomPct,
      left: '5%',
      right: '5%',
      display: 'flex',
      justifyContent: 'center',
      zIndex: 35,
      pointerEvents: 'none',
    }}>
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: karaoke ? '2px 7px' : '2px 6px',
        maxWidth: isLandscape ? '84%' : '92%',
        padding: containerPadding,
        borderLeft: bgMode === 'bar' ? `3px solid ${accent}` : undefined,
        border: bgMode === 'pill' ? `1px solid ${withAlpha(ad.palette.ink, light ? 0.14 : 0.18)}` : undefined,
        borderBottom: bgMode === 'underline' ? `1.5px solid ${withAlpha(accent, 0.55)}` : undefined,
        background: containerBg,
        borderRadius: containerRadius,
        boxShadow: containerShadow,
      }}>
        {visibleWords.map((item, index) => {
          const absoluteIndex = start + index;
          const isActive = absoluteIndex === activeIndex;
          const isPast = item.end < currentSec - 0.05;
          const wordProgress = spring({
            frame: frame - Math.round(item.start * fps),
            fps,
            config: { damping: 15, stiffness: 190, mass: 0.45 },
          });
          const pop = isActive ? 0.94 + wordProgress * 0.06 : 1;
          const wordShadow = bgMode === 'shadow' || bgMode === 'none' || bgMode === 'underline'
            ? textShadowFor(ad)
            : undefined;
          return (
            <span key={`${item.word}-${item.start}`} style={{
              display: 'inline-block',
              fontFamily: family,
              fontSize: isActive ? fontSize : fontSize * 0.94,
              fontWeight: isActive ? weight : Math.max(400, weight - (weight >= 700 ? 100 : 0)),
              letterSpacing,
              textTransform: uppercase ? 'uppercase' : 'none',
              color: isActive
                ? activeColor
                : isPast
                  ? withAlpha(ad.palette.ink, 0.55)
                  : ad.palette.ink,
              background: isActive && pillActive ? accent : 'transparent',
              padding: isActive && pillActive ? '2px 9px' : '2px 2px',
              borderRadius: isActive && pillActive ? Math.max(2, boxRadius || 6) : 3,
              borderBottom: underlineActive && isActive ? `2px solid ${accent}` : undefined,
              textShadow: wordShadow,
              transform: isActive
                ? `translateY(${(1 - wordProgress) * -3}px) scale(${pop})`
                : 'none',
              boxShadow: isActive && pillActive ? `0 0 26px ${withAlpha(accent, 0.34)}` : undefined,
              transition: 'none',
            }}>{item.word}</span>
          );
        })}
      </div>
    </div>
  );
};

const CaptionInterrupt: React.FC<{
  sceneStartSec: number;
  themeColor: string;
  craft?: import('./choreography/keyframes').SceneCraft;
}> = ({ sceneStartSec, themeColor, craft }) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const { fps } = useVideoConfig();
  const event = craft?.captionInterrupt;
  if (!event) return null;
  const atSec = sceneStartSec + frame / fps;
  const elapsed = atSec - event.atSec;
  if (elapsed < 0 || elapsed > event.durationSec) return null;
  const progress = elapsed / event.durationSec;
  const opacity = progress < 0.18
    ? progress / 0.18
    : progress > 0.75 ? (1 - progress) / 0.25 : 1;
  return (
    <div style={{
      position: 'absolute',
      left: '8%',
      right: '8%',
      top: '31%',
      textAlign: 'center',
      zIndex: 36,
      pointerEvents: 'none',
      opacity: Math.max(0, Math.min(1, opacity)),
      transform: `scale(${0.94 + (1 - Math.abs(progress - 0.45)) * 0.06})`,
      fontFamily: ad.typography.displayFamily,
      fontWeight: ad.typography.displayWeight,
      fontSize: 'clamp(22px, 4.4vw, 40px)' as unknown as number,
      letterSpacing: ad.typography.displayTracking,
      color: ad.palette.ink,
      textShadow: textShadowFor(ad),
    }}>
      <span style={{
        ...panelSurface(ad, themeColor),
        display: 'inline-block',
        padding: '8px 16px',
        borderBottom: `4px solid ${themeColor}`,
      }}>{event.line}</span>
    </div>
  );
};

const TransitionFlash: React.FC = () => {
  const ad = useArtDirection();
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 1, 4], [0, 0.2, 0], {
    extrapolateRight: 'clamp',
    extrapolateLeft: 'clamp',
  });
  const scale = interpolate(frame, [0, 4], [1.035, 1], {
    extrapolateRight: 'clamp',
    extrapolateLeft: 'clamp',
  });
  if (frame >= 4) return null;
  return (
    <AbsoluteFill
      style={{
        backgroundColor: ad.palette.highlight || '#FFFFFF',
        opacity,
        transform: `scale(${scale})`,
        mixBlendMode: 'screen',
        pointerEvents: 'none',
        zIndex: 35,
      }}
    />
  );
};

export const MainVideo: React.FC<VideoProps> = (props) => {
  const videoData = { ...defaultVideoData, ...props };
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  const scenes = (videoData.scenes || []).map(screenScene);
  const legacyThemeColor = accent(videoData.title, videoData.scenes || [], videoData.themeColor || '#D4AF37');
  const authoredArtDirection = Boolean(
    videoData.artDirection && typeof videoData.artDirection === 'object',
  );
  const ad = authoredArtDirection
    ? resolveArtDirection(videoData.artDirection)
    : legacyArtDirection({
        title: videoData.title,
        scenes,
        themeColor: videoData.themeColor,
        brandTag: videoData.brandTag,
        jobId: videoData.jobId,
      });
  const themeColor = readableAccent(ad) || legacyThemeColor;
  const landscape = Boolean(videoData.isLandscape || videoData.format === 'landscape');
  const sceneAccents = scenes.map((scene, index) =>
    sceneAccentFor(ad, scene, index, legacyThemeColor)
  );
  const cueTransitions = scenes.map((scene, index) => {
    const authored = sceneCueFor(ad, scene, index).transition;
    return (authoredArtDirection ? (authored || scene.transitionStyle) : (scene.transitionStyle || authored))
      || ad.motion.transition
      || 'cut';
  });
  const editingStyle = String(videoData.editingStyle || '');
  const serifHeading = ['premium_minimal', 'photo_essay', 'cinematic_documentary'].includes(editingStyle);
  const selfContainedGraphicActive = scenes.some((scene) => (scene.productMotion || String(scene.mediaMode || '').toLowerCase() === 'graphic')
    && frame >= Math.round(scene.startSec * fps) && frame < Math.round(scene.endSec * fps));
  const productionCastSeed = stableCastSeed(
    `${String(videoData.jobId || videoData.title || 'studio')}|${videoData.brandTag || 'brand'}`,
  );
  // Portrait reels are full frame. The scene director still chooses the
  // authored treatment (editorial cover, photo essay, data stage, etc.) for
  // each beat; routing every portrait scene through one centered card was
  // flattening those choices into the same-looking video.
  const graphicMode = !landscape;
  // Respect the transition chosen by the visual director. Short, deliberate
  // overlaps preserve the authored rhythm without adding a long dissolve to
  // every boundary. A clean cut remains the default when no style is set.
  const transitionFrames = (style: SceneItem['transitionStyle'] | string) => {
    switch (style) {
      case 'dissolve': return 8;
      case 'push':
      case 'wipe': return 10;
      case 'flash': return 4;
      case 'cut':
      default: return 0;
    }
  };
  const boundaryFrames = scenes.slice(0, -1).map((_scene, index) =>
    transitionFrames(cueTransitions[index])
  );
  const sceneDurations = scenes.map((scene) =>
    Math.max(1, Math.round(scene.endSec * fps) - Math.round(scene.startSec * fps))
  );
  const paddedDurations = sceneDurations.map((duration, index) => {
    const incoming = index > 0 ? Math.floor(boundaryFrames[index - 1] / 2) : 0;
    const outgoing = index < scenes.length - 1 ? Math.ceil(boundaryFrames[index] / 2) : 0;
    return duration + incoming + outgoing;
  });
  const activeSceneIndexRaw = scenes.findIndex((scene) =>
    frame >= Math.round(scene.startSec * fps) && frame < Math.round(scene.endSec * fps)
  );
  const activeSceneIndex = activeSceneIndexRaw >= 0 ? activeSceneIndexRaw : 0;
  const activeScene = scenes[activeSceneIndex];
  const activeMotif = activeScene
    ? sceneMotifFor(ad, activeScene, activeSceneIndex)
    : (ad.graphics.motif || 'grid');
  const activeAccent = sceneAccents[activeSceneIndex] || themeColor;

  return (
    <ArtDirectionProvider value={ad}>
      <AbsoluteFill style={{ backgroundColor: ad.palette.background }}>
      {videoData.masterAudioFile && (
        <Audio src={staticFile(videoData.masterAudioFile)} volume={1} />
      )}
      {!videoData.masterAudioFile && videoData.voiceoverFile && (
        <Audio src={staticFile(videoData.voiceoverFile)} volume={1} />
      )}
      {!videoData.masterAudioFile && videoData.ambientScoreFile && (
        <Audio src={staticFile(videoData.ambientScoreFile)} volume={0.22} />
      )}

      <TransitionSeries>
        {scenes.map((scene, index) => {
          const durationFrames = paddedDurations[index];
          const sceneThemeColor = sceneAccents[index] || themeColor;
          const transitionStyle = cueTransitions[index];
          // Every scene animates. A production without an authored edit plan
          // gets the same keyframe grammar derived from its own timing.
          const craft = resolveSceneCraft(scene, index, scenes.length);
          const textOnly = scene.visualTreatment === 'kinetic_typography'
            || scene.visualTreatment === 'minimal_kinetic'
            || scene.type === 'kinetic_type';
          // Animated scenes are drawn from scratch; a stock plate behind the
          // cast is what makes a cartoon look like a mistake.
          const animated =
            scene.type === 'character_explain' || scene.type === 'cartoon_story';
          // Missing footage is rescued as an explicitly authored graphic scene.
          // Those scenes need a full-frame semantic visual, not the normal
          // lower-third director laid over an empty gradient. ViralScene owns
          // the complete composition and selects diagrams, comparisons,
          // supplied data and type choreography from the
          // scene's meaning without inventing market data.
          const authoredGraphic = String(scene.mediaMode || '').toLowerCase() === 'graphic';
          // Cap the cast at two appearances per film: after that the beat
          // becomes a graphic scene, so the same actor does not carry the reel.
          const castOrdinal = scenes
            .slice(0, index)
            .filter((item) => item.type === 'character_explain' || item.type === 'cartoon_story').length;
          const showCast = animated && castOrdinal < 2;
          const cleanMedia = textOnly || animated ? '' : (scene.mediaFile || '').replace(/^\/?public\//, '');
          const cue =
            scene.sfxCue === 'boom'
              ? 'boom'
              : scene.sfxCue === 'pulse'
                ? 'pulse'
                : 'whoosh';
          const legacySfx =
            cue === 'boom'
              ? videoData.sfxBoomFile
              : cue === 'pulse'
                ? videoData.sfxPopFile
                : videoData.sfxWhooshFile;
          const sfxVariants = videoData.sfxFiles?.[cue] ?? (legacySfx ? [legacySfx] : []);
          const sfxFile = sfxVariants.length
            ? sfxVariants[(index + scene.headline.length) % sfxVariants.length]
            : undefined;

          return (
            <React.Fragment key={`scene-${index}`}>
              <TransitionSeries.Sequence durationInFrames={durationFrames}>
                <AbsoluteFill>
                  {scene.productMotion ? (
                    <SceneChoreography
                      sceneIndex={index}
                      sceneStartSec={scene.startSec}
                      durationInFrames={durationFrames}
                      cameraMotion={scene.cameraMotion}
                      beatTimestamps={videoData.beatTimestamps}
                      craft={craft}
                      accentColor={sceneThemeColor}
                      mood={scene.mood}
                      effects={scene.effects}
                    >
                      <ProductMotionStage
                        scene={scene}
                        motion={scene.productMotion}
                        previous={scenes[index - 1]?.productMotion}
                        duration={durationFrames}
                        themeColor={sceneThemeColor}
                        brand={videoData.brandTag}
                        motionTrack={scene.finalCut?.motionTrack}
                        shadowIntensity={scene.finalCut?.shadowIntensity}
                        sceneIndex={index}
                      />
                    </SceneChoreography>
                  ) : (
                  <SceneChoreography
                    sceneIndex={index}
                    sceneStartSec={scene.startSec}
                    durationInFrames={durationFrames}
                    cameraMotion={scene.cameraMotion}
                    beatTimestamps={videoData.beatTimestamps}
                    craft={craft}
                    accentColor={sceneThemeColor}
                    mood={scene.mood}
                    effects={scene.effects}
                  >
                  <CinemaBackdrop
                    mediaFile={textOnly || animated ? '' : cleanMedia}
                    mediaKind={textOnly || animated ? 'none' : scene.mediaKind}
                    cameraMotion={scene.cameraMotion}
                    sceneType={scene.type}
                    visualTreatment={scene.visualTreatment}
                    mediaFiles={textOnly || animated ? [] : scene.mediaFiles}
                    sceneIndex={index}
                    motionDurationInFrames={durationFrames}
                    beatSync={videoData.beatSync}
                    beatTimestamps={videoData.beatTimestamps}
                    accentColor={sceneThemeColor}
                    isCinemaMode={Boolean(videoData.isLandscape && videoData.mode === 'cinema')}
                    motionTrack={scene.finalCut?.motionTrack}
                    colorGrade={scene.finalCut?.colorGrade}
                  />
                  {!authoredGraphic && (!graphicMode || scene.type === 'three_d_globe' || scene.type === 'three_d_product') && (
                    <ThreeDScenes
                      sceneType={scene.type}
                      themeColor={sceneThemeColor}
                      barValues={scene.barValues}
                      sceneIndex={index}
                    />
                  )}
                  {!authoredGraphic && showCast && (
                    <CharacterScene
                      accentColor={sceneThemeColor}
                      isLandscape={landscape}
                      scene={scene}
                      sceneIndex={index}
                      castSeed={productionCastSeed}
                    />
                  )}
                  {authoredGraphic ? (
                    <ViralScene
                      scene={{ ...scene, craft }}
                      themeColor={sceneThemeColor}
                      index={index}
                      count={scenes.length}
                      seed={String(videoData.jobId || videoData.title || 'studio')}
                      craft={craft}
                    />
                  ) : (
                    <ShotMotion
                      sceneIndex={index}
                      sceneStartSec={scene.startSec}
                      durationInFrames={durationFrames}
                      cameraMotion={scene.cameraMotion}
                      accent={textOnly}
                      craft={craft}
                    >
                      <SceneDirector
                        scene={{ ...scene, craft }}
                        themeColor={sceneThemeColor}
                        sceneIndex={index}
                        sceneCount={scenes.length}
                        isLandscape={landscape}
                        headingFont={serifHeading ? 'serif' : 'sans'}
                      />
                    </ShotMotion>
                  )}
                  {/* The interrupt line is a landscape/lower-third device. In the
                      full-frame vertical layout it painted over the headline.
                      Supplied scripts keep only script words and captions. */}
                  {!graphicMode && !animated && String(videoData.inputMode || '') !== 'script' && (
                    <CaptionInterrupt
                      sceneStartSec={scene.startSec}
                      themeColor={sceneThemeColor}
                      craft={craft}
                    />
                  )}
                  {index === scenes.length - 1 && scene.sourceNote && (
                    <div style={{
                      position: 'absolute', left: '8%', right: '8%', bottom: '13%',
                      color: withAlpha(ad.palette.ink, 0.68),
                      fontFamily: ad.typography.labelFamily,
                      fontWeight: 600,
                      fontSize: 10,
                      letterSpacing: '0.06em',
                      textAlign: 'left', zIndex: 25,
                      overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis',
                      pointerEvents: 'none',
                    }}>{scene.sourceNote}</div>
                  )}
                  </SceneChoreography>
                  )}
                  <VfxOverlay
                    scene={scene}
                    themeColor={sceneThemeColor}
                    isLandscape={landscape}
                  />
                  {index > 0 && !videoData.masterAudioFile && sfxFile && (
                    <Sequence
                      from={0}
                      durationInFrames={Math.min(durationFrames, Math.ceil(fps * 1.6))}
                      layout="none"
                    >
                      <Audio
                        src={staticFile(sfxFile)}
                        volume={cue === 'boom' ? 0.52 : cue === 'pulse' ? 0.42 : 0.42}
                      />
                    </Sequence>
                  )}
                </AbsoluteFill>
              </TransitionSeries.Sequence>
              {index < scenes.length - 1 && boundaryFrames[index] > 0 && (
                transitionStyle === 'push' ? (
                  <TransitionSeries.Transition
                    presentation={slide({ direction: scene.textSide === 'right' ? 'from-left' : 'from-right' })}
                    timing={springTiming({ durationInFrames: boundaryFrames[index], config: { damping: 200 } })}
                  />
                ) : transitionStyle === 'wipe' ? (
                  <TransitionSeries.Transition
                    presentation={wipe({ direction: 'from-left' })}
                    timing={springTiming({ durationInFrames: boundaryFrames[index], config: { damping: 200 } })}
                  />
                ) : transitionStyle === 'flash' ? (
                  <TransitionSeries.Transition
                    presentation={wipe({ direction: 'from-bottom' })}
                    timing={springTiming({ durationInFrames: boundaryFrames[index], config: { damping: 120 } })}
                  />
                ) : (
                  <TransitionSeries.Transition
                    presentation={fade()}
                    timing={springTiming({ durationInFrames: boundaryFrames[index], config: { damping: 200 } })}
                  />
                )
              )}
            </React.Fragment>
          );
        })}
      </TransitionSeries>

      {!selfContainedGraphicActive && (
        <ProductionSignature
          primaryMotif={activeMotif}
          accentColor={activeAccent}
          sceneIndex={activeSceneIndex}
        />
      )}
      <EditorialAtmosphere />
      <ArtFrame accent={activeAccent} isLandscape={landscape} />

      {Boolean(videoData.brandTag || ad.brand.text) && !selfContainedGraphicActive && (
        <ArtBrandTag brandText={videoData.brandTag || ad.brand.text} accent={themeColor} isLandscape={landscape} />
      )}

      <SubtitleOverlay
        words={videoData.words || []}
        scenes={scenes}
        themeColor={themeColor}
        isLandscape={landscape}
        useAuthored={authoredArtDirection}
      />
    </AbsoluteFill>
    </ArtDirectionProvider>
  );
};
