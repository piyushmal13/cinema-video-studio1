import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { clamp01, expoOut } from './motion';
import type { SceneItem } from '../../types';
import { CartoonWorld, resolveMotif } from './CartoonWorld';
import { Character } from './Character';
import type { CharacterAction, CharacterStyle } from './rig';
import { panelSurface, textShadowFor, useArtDirection, withAlpha } from '../../artDirection';

const ACTIONS: CharacterAction[] = ['present', 'point', 'think', 'celebrate'];
const CASTS_LENGTH = 5;

const asAction = (value: string | undefined): CharacterAction | undefined => {
  if (!value) return undefined;
  return ACTIONS.includes(value as CharacterAction) ? (value as CharacterAction) : undefined;
};

/**
 * A fully animated character scene.
 *
 * The actor walks into frame on the reel's own ground plane, settles into a
 * scripted gesture, and reacts on a beat. A supporting character enters from
 * the other side so the shot has a conversation rather than a talking statue.
 * This is the scene family that makes the studio produce animation instead of
 * stock footage with a headline.
 */
export const CharacterScene: React.FC<{
  scene: SceneItem;
  sceneIndex?: number;
  accentColor: string;
  isLandscape?: boolean;
  castSeed?: number;
}> = ({ scene, sceneIndex = 0, accentColor, isLandscape = false, castSeed = 0 }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const ad = useArtDirection();
  const t = frame / fps;
  const duration = Math.max(1, (scene.endSec ?? 0) - (scene.startSec ?? 0));
  // Stick figures read as a placeholder on a phone. Keep the authored
  // silhouette treatment, otherwise always draw the full cast.
  const variant: CharacterStyle = scene.characterStyle === 'silhouette' ? 'silhouette' : 'toon';
  const motif = scene.motif ? resolveMotif(scene.motif) : resolveMotif(
    `${scene.visualQuery ?? ''} ${scene.headline ?? ''} ${scene.kicker ?? ''}`,
  );

  const count = scene.characterCount === 1 ? 1 : 2;
  const walkIn = Math.min(1, t / 0.85);
  const entrance = expoOut(walkIn);

  const scripted = asAction(scene.characterAction) ?? ACTIONS[sceneIndex % ACTIONS.length] ?? 'present';
  const beats: CharacterAction[] = [
    'walk',
    scripted,
    // The old middle beat used `present`, whose short arm target made the
    // character look like it was standing with a hand on its hip. Pointing and
    // thinking read clearly at reel speed.
    scripted === 'point' ? 'think' : 'point',
    'celebrate',
  ];
  const beatLength = Math.max(1.3, duration / 3.1);
  const beatIndex = t < 0.85 ? 0 : Math.min(beats.length - 1, 1 + Math.floor((t - 0.85) / beatLength));
  // Blend from the previous beat over ~0.4s. Without this the actor snapped
  // between a walk and a gesture on a single frame.
  const beatStart = beatIndex === 0 ? 0 : 0.85 + (beatIndex - 1) * beatLength;
  const previousAction = beatIndex === 0 ? undefined : beats[beatIndex - 1];
  const actionBlend = beatIndex === 0 ? 1 : clamp01((t - beatStart) / 0.42);

  // A two-up needs smaller actors and a real size difference, otherwise the
  // pair reads as one wide character with twice as many limbs.
  const twoUp = count > 1;
  const mainHeight = height * (isLandscape ? 0.56 : twoUp ? 0.375 : 0.42);
  const secondHeight = mainHeight * 0.7;

  const mainStart = isLandscape ? 0.72 : twoUp ? 0.32 : 0.42;
  const mainEnd = isLandscape ? 0.63 : twoUp ? 0.36 : 0.46;
  const mainX = mainStart + (mainEnd - mainStart) * entrance;

  const secondStart = isLandscape ? 1.04 : 1.06;
  const secondEnd = isLandscape ? 0.86 : twoUp ? 0.78 : 0.78;
  const secondX = secondStart + (secondEnd - secondStart) * entrance;
  const secondFacing: 1 | -1 = -1;

  const calloutText = (scene.statValue || scene.bullets?.[0] || '').trim();
  const calloutIn = expoOut(clamp01((t - 1.25) / 0.5));

  // A very slow push adds life without the per-frame wobble that made the
  // finished reel shake.
  const cameraScale = 1 + (frame / Math.max(1, duration * fps)) * 0.018;

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        overflow: 'hidden',
        transform: `scale(${cameraScale})`,
        transformOrigin: '50% 68%',
      }}
    >
      <CartoonWorld accentColor={accentColor} sceneIndex={sceneIndex} motif={motif} />

      {/* Rim light behind the actors separates them from the skyline. */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          bottom: '12%',
          width: '78%',
          height: '46%',
          transform: 'translateX(-50%)',
          background: `radial-gradient(ellipse at 50% 78%, ${withAlpha(accentColor, 0.22)} 0%, transparent 64%)`,
          filter: 'blur(14px)',
          pointerEvents: 'none',
        }}
      />

      {count > 1 && (
        <div
          style={{
            position: 'absolute',
            left: `${secondX * 100}%`,
            bottom: '16.4%',
            transform: 'translateX(-50%)',
            opacity: 0.96,
          }}
        >
          <Character
            accentColor={accentColor}
            cast={(castSeed + 1) % CASTS_LENGTH}
            action={t < 0.85 ? 'walk' : t > 1.5 && t < 2.4 ? 'think' : 'idle'}
            cycleOffset={0.4}
            expression={t > 2.4 ? 'happy' : 'neutral'}
            facing={secondFacing}
            height={secondHeight}
            speed={0.92}
            variant={variant}
          />
        </div>
      )}

      <div
        style={{
          position: 'absolute',
          left: `${mainX * 100}%`,
          bottom: '16.6%',
          transform: 'translateX(-50%)',
        }}
      >
        <Character
          accentColor={accentColor}
          cast={castSeed}
          action={beats[beatIndex]}
          previousAction={previousAction}
          actionBlend={actionBlend}
          facing={1}
          height={mainHeight}
          variant={variant}
        />
      </div>

      {calloutText && (
        <div
          style={{
            position: 'absolute',
            right: isLandscape ? '6%' : '7%',
            top: isLandscape ? '58%' : '46%',
              maxWidth: isLandscape ? '30%' : '40%',
            ...panelSurface(ad, accentColor),
            padding: '14px 18px',
            border: `1px solid ${withAlpha(accentColor, 0.5)}`,
            boxShadow: `0 18px 46px ${withAlpha(ad.palette.ink, 0.22)}, 0 0 30px ${withAlpha(accentColor, 0.2)}`,
            color: ad.palette.ink,
            fontFamily: ad.typography.bodyFamily,
            fontSize: 21,
            fontWeight: 700,
            lineHeight: 1.25,
            letterSpacing: '0.005em',
            textShadow: textShadowFor(ad),
            opacity: calloutIn,
            transform: `translateY(${(1 - calloutIn) * 16}px) scale(${0.94 + calloutIn * 0.06})`,
          }}
        >
          <div
            style={{
              position: 'absolute',
              right: '100%',
              top: '50%',
              width: 26,
              height: 2,
              background: accentColor,
              opacity: 0.8,
            }}
          />
          {calloutText}
        </div>
      )}
    </div>
  );
};
