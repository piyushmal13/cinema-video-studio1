import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';

type Props = {
  scene: SceneItem;
  themeColor: string;
  sceneIndex: number;
  isLandscape?: boolean;
};

const Kicker: React.FC<{ children: React.ReactNode; color: string; muted?: boolean }> = ({
  children, color, muted = false,
}) => (
  <div style={{
    color: muted ? '#CBD5E1' : color,
    font: '700 13px "JetBrains Mono", monospace',
    letterSpacing: '0.18em',
    textTransform: 'uppercase',
    marginBottom: 10,
    textShadow: '0 2px 10px rgba(0,0,0,0.85)',
  }}>{children}</div>
);

const Headline: React.FC<{
  children: string;
  size: number;
  align?: 'left' | 'center' | 'right';
  uppercase?: boolean;
  color?: string;
  accentColor?: string;
  fontFamily?: string;
}> = ({
  children,
  size,
  align = 'left',
  uppercase = false,
  color = '#F8FAFC',
  accentColor = '#D4AF37',
  fontFamily = '"Montserrat", "Arial Black", system-ui, sans-serif',
}) => {
  const words = children.trim().split(/\s+/);
  const firstWord = words[0] || '';
  const restWords = words.slice(1).join(' ');

  return (
    <h1 style={{
      fontFamily,
      fontSize: size,
      fontWeight: 900,
      lineHeight: 1.05,
      letterSpacing: '-0.035em',
      color,
      textAlign: align,
      textTransform: uppercase ? 'uppercase' : 'none',
      textWrap: 'balance',
      overflowWrap: 'break-word',
      wordBreak: 'normal',
      maxWidth: '100%',
      textShadow: '0 4px 28px rgba(0,0,0,0.92), 0 2px 8px rgba(0,0,0,0.8)',
      margin: 0,
    }}>
      <span style={{ color: accentColor }}>{firstWord}</span>
      {restWords ? ` ${restWords}` : ''}
    </h1>
  );
};

const Subline: React.FC<{ children?: string; size: number; align?: 'left' | 'center' | 'right' }> = ({
  children, size, align = 'left',
}) => (
  children ? (
    <p style={{
      color: 'rgba(241,245,249,0.92)',
      font: `500 ${size}px "Inter", system-ui, sans-serif`,
      lineHeight: 1.35,
      maxWidth: '52em',
      margin: '10px 0 0',
      textAlign: align,
      textShadow: '0 3px 16px rgba(0,0,0,0.95)',
    }}>{children}</p>
  ) : null
);

const BulletList: React.FC<{ items?: string[]; color: string; horizontal?: boolean }> = ({
  items, color, horizontal = false,
}) => {
  if (!items?.length) return null;
  return (
    <div style={{
      display: horizontal ? 'flex' : 'grid',
      gridTemplateColumns: horizontal ? undefined : '1fr',
      flexDirection: horizontal ? 'row' : undefined,
      gap: horizontal ? 12 : 8,
      width: '100%',
      marginTop: 16,
      alignItems: 'stretch',
    }}>
      {items.slice(0, 3).map((item, index) => (
        <div key={`${index}-${item}`} style={{
          flex: horizontal ? 1 : undefined,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          minWidth: 0,
          padding: horizontal ? '12px 14px' : '10px 14px',
          borderLeft: `3px solid ${color}`,
          background: 'rgba(3,7,13,0.78)',
          borderRadius: '0 8px 8px 0',
          color: '#F1F5F9',
          fontSize: horizontal ? 16 : 18,
          fontWeight: 650,
          lineHeight: 1.25,
          backdropFilter: 'blur(8px)',
        }}>
          <span style={{
            color,
            font: '800 13px "JetBrains Mono", monospace',
            flexShrink: 0,
          }}>{String(index + 1).padStart(2, '0')}</span>
          <span style={{ overflowWrap: 'break-word' }}>{item}</span>
        </div>
      ))}
    </div>
  );
};

export const SceneDirector: React.FC<Props> = ({
  scene, themeColor, sceneIndex, isLandscape = false,
}) => {
  const frame = useCurrentFrame();
  const { height, width, fps } = useVideoConfig();
  const treatment = scene.visualTreatment || 'documentary_lower_third';

  const displayFontFamily =
    treatment === 'editorial_cover'
      ? '"Noto Serif", Georgia, serif'
      : treatment === 'photo_essay' || treatment === 'immersive_photo' || treatment === 'documentary_lower_third'
        ? '"Montserrat", "Noto Sans", sans-serif'
        : '"Montserrat", "Arial Black", system-ui, sans-serif';

  const enter = interpolate(frame, [0, Math.max(6, fps * 0.45)], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  const lift = interpolate(frame, [0, Math.max(6, fps * 0.55)], [20, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });

  const baseTitleSize = Math.max(32, Math.min(
    isLandscape ? 68 : 62,
    height * (isLandscape ? 0.062 : 0.046),
  ));
  const smallSize = Math.max(20, Math.min(28, height * 0.017));
  const maxWidth = Math.min(width * (isLandscape ? 0.72 : 0.88), 1160);

  const title = scene.headline || '';
  const kicker = scene.kicker || '';
  const subline = scene.subline;
  const titleLength = title.trim().length;
  const fittedTitleSize = Math.max(
    isLandscape ? 30 : 28,
    Math.round(baseTitleSize * Math.min(1, Math.pow(36 / Math.max(1, titleLength), 0.38))),
  );

  // Standard Unified Broadcast Anchor:
  // All titles are anchored in the Upper-Third Safe Zone (top: 11% portrait, 8% landscape).
  // This keeps the center screen completely unobstructed for real video motion / 3D scenes,
  // and keeps the lower third (bottom 18%) completely unobstructed for word-synced subtitles.
  const titleSafeTop = isLandscape ? '8%' : '11%';
  const titleSafePadding = isLandscape ? '0 7%' : '0 6%';

  const containerBase: React.CSSProperties = {
    opacity: enter,
    transform: `translateY(${lift}px)`,
    pointerEvents: 'none',
    boxSizing: 'border-box',
    width: '100%',
    padding: titleSafePadding,
    position: 'absolute',
    left: 0,
    right: 0,
    zIndex: 25,
  };

  // 1. Kinetic Typography (Impact sequence, centered)
  if (treatment === 'kinetic_typography') {
    const scale = interpolate(frame, [0, Math.max(8, fps * 0.6)], [0.92, 1], {
      extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
    });
    return (
      <AbsoluteFill style={{
        ...containerBase,
        top: isLandscape ? '16%' : '20%',
        bottom: '24%',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
      }}>
        <div style={{ width: '100%', maxWidth, transform: `scale(${scale})`, textAlign: 'center' }}>
          {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
          <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={Math.max(38, Math.min(isLandscape ? 84 : 72, fittedTitleSize * 1.2))} align="center" uppercase>
            {title}
          </Headline>
          <div style={{ width: 80, height: 4, margin: '20px auto 0', background: themeColor, borderRadius: 2 }} />
          <Subline size={smallSize} align="center">{subline}</Subline>
        </div>
      </AbsoluteFill>
    );
  }

  // 2. Cinema Outro / End Frame (Closing call to action, centered)
  if (treatment === 'cinema_end_frame' || scene.type === 'cinema_outro') {
    return (
      <AbsoluteFill style={{
        ...containerBase,
        top: isLandscape ? '18%' : '22%',
        bottom: '22%',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        textAlign: 'center',
      }}>
        <div style={{ maxWidth: maxWidth * 0.9 }}>
          <div style={{ width: 60, height: 3, background: themeColor, margin: '0 auto 20px', borderRadius: 2 }} />
          {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
          <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={Math.max(36, Math.min(76, fittedTitleSize * 1.15))} align="center">
            {title}
          </Headline>
          <div style={{ width: 120, height: 1, background: 'rgba(255,255,255,0.3)', margin: '18px auto' }} />
          <Subline size={smallSize} align="center">{subline}</Subline>
        </div>
      </AbsoluteFill>
    );
  }

  // 3. Process Blueprint & Vertical Timeline (Title anchored at top safe zone, bullets stacked below)
  if (treatment === 'process_blueprint' || treatment === 'vertical_timeline' || scene.type === 'process_diagram' || scene.type === 'step_list') {
    return (
      <div style={{ ...containerBase, top: titleSafeTop }}>
        <div style={{ width: '100%', maxWidth }}>
          <div style={{
            borderLeft: `4px solid ${themeColor}`,
            paddingLeft: 16,
            background: 'linear-gradient(90deg, rgba(3,7,13,0.72) 0%, transparent 100%)',
            paddingTop: 4,
            paddingBottom: 4,
            borderRadius: '0 8px 8px 0',
          }}>
            {kicker && <Kicker color={themeColor}>{kicker} / SYSTEM FLOW</Kicker>}
            <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={fittedTitleSize}>{title}</Headline>
            <Subline size={smallSize}>{subline}</Subline>
          </div>
          <BulletList items={scene.bullets} color={themeColor} horizontal={isLandscape} />
        </div>
      </div>
    );
  }

  // 4. Comparative Split (Side A vs Side B)
  if (treatment === 'comparative_split' || scene.type === 'split_compare') {
    return (
      <div style={{ ...containerBase, top: titleSafeTop }}>
        <div style={{ width: '100%', maxWidth }}>
          <div style={{
            borderLeft: `4px solid ${themeColor}`,
            paddingLeft: 16,
            background: 'linear-gradient(90deg, rgba(3,7,13,0.72) 0%, transparent 100%)',
            paddingTop: 4,
            paddingBottom: 4,
            borderRadius: '0 8px 8px 0',
          }}>
            {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
            <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={fittedTitleSize}>{title}</Headline>
          </div>
          <div style={{
            display: 'flex', flexDirection: isLandscape ? 'row' : 'column',
            gap: 10, marginTop: 16,
          }}>
            <div style={{
              flex: 1, padding: 16, borderRadius: 8,
              border: '1px solid rgba(248,113,113,0.6)',
              background: 'linear-gradient(135deg, rgba(127,29,29,0.75), rgba(10,14,22,0.88))',
              backdropFilter: 'blur(6px)',
            }}>
              <Kicker color="#FCA5A5">{scene.leftLabel || 'CONVENTIONAL TRAP'}</Kicker>
              <div style={{ color: '#F8FAFC', fontSize: smallSize, fontWeight: 750 }}>
                {subline || 'Reactive uninformed decisions'}
              </div>
            </div>
            <div style={{
              flex: 1, padding: 16, borderRadius: 8,
              border: `1px solid ${themeColor}`,
              background: `linear-gradient(135deg, ${themeColor}33, rgba(10,14,22,0.92))`,
              backdropFilter: 'blur(6px)',
            }}>
              <Kicker color={themeColor}>{scene.rightLabel || 'STRATEGIC EDGE'}</Kicker>
              <div style={{ color: '#FFFFFF', fontSize: smallSize, fontWeight: 750 }}>
                {scene.bullets?.[0] || 'Systematic institutional execution'}
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // 5. Data Stage & Market Chart (Title anchored at top safe zone, metrics below)
  if (treatment === 'data_stage' || treatment === 'market_chart' || scene.type === 'data_viz') {
    const bars = scene.barValues?.filter((bar) => Number.isFinite(bar.value) && bar.value >= 0) || [];
    const maxValue = Math.max(1, ...bars.map((bar) => bar.value));

    return (
      <div style={{ ...containerBase, top: titleSafeTop }}>
        <div style={{ width: '100%', maxWidth }}>
          <div style={{
            borderLeft: `4px solid ${themeColor}`,
            paddingLeft: 16,
            background: 'linear-gradient(90deg, rgba(3,7,13,0.72) 0%, transparent 100%)',
            paddingTop: 4,
            paddingBottom: 4,
            borderRadius: '0 8px 8px 0',
          }}>
            {kicker && <Kicker color={themeColor}>{kicker} / {bars.length ? 'VERIFIED METRICS' : 'ANALYSIS'}</Kicker>}
            <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={fittedTitleSize}>{title}</Headline>
            <Subline size={smallSize}>{subline}</Subline>
          </div>

          {scene.statValue && (
            <div style={{
              font: `900 ${Math.max(42, Math.min(76, height * 0.055))}px "Montserrat", sans-serif`,
              color: themeColor,
              marginTop: 14,
              textShadow: `0 0 24px ${themeColor}66`,
            }}>
              {scene.statValue}
            </div>
          )}

          {bars.length > 0 && (
            <div style={{ display: 'flex', gap: 12, alignItems: 'end', height: isLandscape ? 160 : 180, marginTop: 18 }}>
              {bars.slice(0, 5).map((bar, index) => (
                <div key={bar.label + index} style={{ flex: 1, minWidth: 0, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'end' }}>
                  <div style={{ color: '#F8FAFC', fontSize: 13, marginBottom: 4, fontWeight: 700 }}>{bar.value}</div>
                  <div style={{
                    height: `${Math.max(6, (bar.value / maxValue) * 75)}%`,
                    background: index === bars.length - 1 ? themeColor : 'linear-gradient(180deg, rgba(148,163,184,0.9), rgba(51,65,85,0.75))',
                    borderTop: `2px solid ${index === bars.length - 1 ? '#FFFFFF' : themeColor}`,
                    borderRadius: '3px 3px 0 0',
                  }} />
                  <div style={{ color: '#CBD5E1', fontSize: 12, lineHeight: 1.1, marginTop: 6, overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>
                    {bar.label}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  // 6. Editorial Split / Side Caption
  if (treatment === 'editorial_split' || treatment === 'cinematic_side_caption') {
    const isRight = scene.textSide === 'right';
    return (
      <div style={{
        ...containerBase,
        top: titleSafeTop,
        display: 'flex',
        justifyContent: isRight ? 'flex-end' : 'flex-start',
      }}>
        <div style={{
          maxWidth: isLandscape ? maxWidth * 0.6 : maxWidth * 0.88,
          borderLeft: isRight ? undefined : `4px solid ${themeColor}`,
          borderRight: isRight ? `4px solid ${themeColor}` : undefined,
          paddingLeft: isRight ? undefined : 18,
          paddingRight: isRight ? 18 : undefined,
          background: 'linear-gradient(90deg, rgba(3,7,13,0.85) 0%, rgba(3,7,13,0.3) 100%)',
          borderRadius: 8,
          paddingTop: 10,
          paddingBottom: 10,
        }}>
          {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
          <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={fittedTitleSize}>{title}</Headline>
          <Subline size={smallSize}>{subline}</Subline>
          <BulletList items={scene.bullets} color={themeColor} />
        </div>
      </div>
    );
  }

  // 7. Editorial Cover & Hero Full Bleed (High impact opening or section title)
  if (treatment === 'editorial_cover' || treatment === 'hero_full_bleed' || scene.type === 'cinema_hero') {
    return (
      <div style={{ ...containerBase, top: titleSafeTop }}>
        <div style={{
          maxWidth: maxWidth * 0.94,
          borderLeft: `5px solid ${themeColor}`,
          paddingLeft: 18,
          background: 'linear-gradient(90deg, rgba(3,7,13,0.82) 0%, rgba(3,7,13,0.35) 85%, transparent 100%)',
          paddingTop: 10,
          paddingBottom: 12,
          borderRadius: '0 8px 8px 0',
        }}>
          {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
          <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={Math.max(34, fittedTitleSize * 1.08)} uppercase={treatment === 'editorial_cover'}>
            {title}
          </Headline>
          <Subline size={smallSize}>{subline}</Subline>
        </div>
      </div>
    );
  }

  // 8. Documentary Upper-Third / Default Production Standard
  // Clean, consistent, beautiful documentary title card in the Upper-Third safe zone.
  return (
    <div style={{ ...containerBase, top: titleSafeTop }}>
      <div style={{
        maxWidth: maxWidth * 0.88,
        borderLeft: `4px solid ${themeColor}`,
        paddingLeft: 18,
        background: 'linear-gradient(90deg, rgba(3,7,13,0.78) 0%, rgba(3,7,13,0.2) 90%, transparent 100%)',
        paddingTop: 8,
        paddingBottom: 10,
        borderRadius: '0 8px 8px 0',
      }}>
        {kicker && <Kicker color={themeColor}>{kicker}</Kicker>}
        <Headline accentColor={themeColor} fontFamily={displayFontFamily} size={fittedTitleSize}>{title}</Headline>
        <Subline size={smallSize}>{subline}</Subline>
      </div>
    </div>
  );
};
