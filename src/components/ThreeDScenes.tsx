import React from 'react';
import { ThreeCanvas } from '@remotion/three';
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { Edges } from '@react-three/drei';
import type { SceneType } from '../types';
import { isLightPalette, mixColors, useArtDirection, withAlpha } from '../artDirection';

const NetworkCore: React.FC<{ color: string; phase: number }> = ({ color, phase }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const shell = mixColors(ad.palette.surface, ad.palette.ink, isLightPalette(ad) ? 0.08 : 0.14);

  const scale = spring({ frame, fps, config: { damping: 14, stiffness: 85 } });
  const rotY = (frame / fps) * 0.32 + phase;
  const rotX = Math.sin(frame / 40 + phase) * 0.12;

  return (
    <group scale={scale} rotation={[rotX, rotY, 0.14]}>
      <mesh>
        <sphereGeometry args={[1.34, 36, 24]} />
        <meshStandardMaterial
          color={shell}
          metalness={0.52}
          roughness={0.46}
          emissive={color}
          emissiveIntensity={0.12}
        />
      </mesh>
      <mesh>
        <sphereGeometry args={[1.37, 24, 16]} />
        <meshBasicMaterial color={color} wireframe transparent opacity={0.32} />
      </mesh>
      <mesh rotation={[Math.PI / 2.4, 0, 0]}>
        <torusGeometry args={[1.72, 0.018, 8, 96]} />
        <meshBasicMaterial color={color} transparent opacity={0.76} />
      </mesh>
      <mesh rotation={[0.2, Math.PI / 2.2, 0]}>
        <torusGeometry args={[1.64, 0.014, 8, 96]} />
        <meshBasicMaterial color={ad.palette.accent2 || color} transparent opacity={0.72} />
      </mesh>
      <mesh rotation={[Math.PI / 2, 0.3, 0.38]}>
        <torusGeometry args={[1.52, 0.012, 8, 96]} />
        <meshBasicMaterial color={ad.palette.ink} transparent opacity={0.5} />
      </mesh>
      {[
        [-1.12, 0.42, 0.56],
        [0.72, 1.02, -0.5],
        [1.03, -0.46, 0.62],
        [-0.38, -1.08, -0.42],
      ].map(([x, y, z], index) => (
        <mesh key={index} position={[x, y, z]}>
          <sphereGeometry args={[0.07, 12, 12]} />
          <meshBasicMaterial color={index % 2 ? (ad.palette.accent2 || color) : color} />
        </mesh>
      ))}
    </group>
  );
};

export const ThreeDOrbitalScene: React.FC<{ color?: string; sceneIndex?: number }> = ({
  color = '#D4AF37',
  sceneIndex = 0,
}) => {
  const { width } = useVideoConfig();
  const ad = useArtDirection();
  const canvasW = Math.min(width - 100, 820);

  return (
    <div style={{ width: canvasW, height: 420, margin: '18px auto 0 auto' }}>
      <ThreeCanvas width={canvasW} height={420} camera={{ fov: 44, position: [0, 0.5, 5.5] }}>
        <ambientLight intensity={isLightPalette(ad) ? 1.05 : 0.7} />
        <pointLight position={[5, 6, 5]} intensity={2.6} color={color} />
        <pointLight position={[-5, -4, 4]} intensity={1.8} color={ad.palette.accent2 || color} />
        <NetworkCore color={color} phase={sceneIndex * 0.52} />
      </ThreeCanvas>
    </div>
  );
};

const BarsMesh: React.FC<{
  bars: { label: string; value: number }[];
  color: string;
  phase: number;
}> = ({ bars, color, phase }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const baseBar = mixColors(ad.palette.surface, ad.palette.ink, isLightPalette(ad) ? 0.14 : 0.2);
  const maxVal = Math.max(...bars.map((b) => b.value), 1);

  return (
    <group position={[0, -1.25, 0]} rotation={[0.18, Math.sin(frame / 42 + phase) * 0.22, phase]}>
      {bars.map((b, i) => {
        const grow = spring({
          frame: Math.max(0, frame - i * 6),
          fps,
          config: { damping: 13, stiffness: 95 },
        });
        const height = Math.max(0.28, (b.value / maxVal) * 2.7 * grow);
        const xPos = (i - (bars.length - 1) / 2) * 1.18;
        const isPeak = i === bars.length - 1;
        return (
          <mesh key={i} position={[xPos, height / 2, 0]}>
            <boxGeometry args={[0.74, height, 0.74]} />
            <meshStandardMaterial
              color={isPeak ? color : baseBar}
              metalness={0.78}
              roughness={0.2}
              emissive={isPeak ? color : (ad.palette.accent2 || color)}
              emissiveIntensity={isPeak ? 0.38 : 0.14}
            />
          </mesh>
        );
      })}
    </group>
  );
};

export const ThreeDBarChartScene: React.FC<{
  bars?: { label: string; value: number }[];
  color?: string;
  sceneIndex?: number;
}> = ({
  bars,
  color = '#D4AF37',
  sceneIndex = 0,
}) => {
  const { width } = useVideoConfig();
  const ad = useArtDirection();
  const canvasW = Math.min(width - 100, 820);
  const hasData = Boolean(bars && bars.length > 0);
  if (!hasData) return null;
  const chartBars = bars ?? [];

  return (
    <div style={{ width: canvasW, height: 390, margin: '14px auto 0 auto', position: 'relative' }}>
      <ThreeCanvas width={canvasW} height={390} camera={{ fov: 44, position: [0, 0.8, 5.2] }}>
        <ambientLight intensity={isLightPalette(ad) ? 1.05 : 0.75} />
        <directionalLight position={[4, 7, 5]} intensity={2.5} color={ad.palette.ink} />
        <pointLight position={[-4, 3, 4]} intensity={1.7} color={color} />
        <BarsMesh bars={chartBars} color={color} phase={sceneIndex * 0.41} />
      </ThreeCanvas>
      {hasData && (
        <div style={{ display: 'flex', justifyContent: 'space-around', padding: '0 40px', marginTop: -16 }}>
          {chartBars.map((bar, index) => (
            <div key={index} style={{ textAlign: 'center' }}>
              <div style={{ color: ad.palette.ink, fontSize: 25, fontWeight: 900 }}>{bar.value}</div>
              <div style={{ color: ad.palette.muted, fontSize: 20, fontWeight: 700 }}>{bar.label}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const ProductHero: React.FC<{ color: string; phase: number }> = ({ color, phase }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const bodyTone = mixColors(ad.palette.surface, ad.palette.ink, isLightPalette(ad) ? 0.22 : 0.3);
  const faceTone = mixColors(ad.palette.surfaceStrong, ad.palette.background, 0.45);
  const t = frame / fps + phase;
  // A full turntable turns the product edge-on and shows its back for half the
  // shot. A physical-shoot swing keeps the face toward camera the whole time.
  const swing = Math.sin(t * 0.52) * 0.55;
  const floatY = Math.sin(t * 1.15) * 0.07;

  return (
    <group position={[0, 0.1 + floatY, 0]} rotation={[0.06, swing, 0]}>
      <mesh>
        <boxGeometry args={[1.82, 2.78, 0.14]} />
        <meshPhysicalMaterial
          color={bodyTone}
          metalness={0.92}
          roughness={0.16}
          clearcoat={1}
          clearcoatRoughness={0.08}
        />
        {/* A lit edge separates the chassis from a dark plate. */}
        <Edges color={color} threshold={15} />
      </mesh>
      <mesh position={[0, 0, 0.078]}>
        <boxGeometry args={[1.66, 2.62, 0.02]} />
        <meshBasicMaterial color={faceTone} />
      </mesh>
      <mesh position={[0, 0.34, 0.14]} scale={0.3}>
        <torusKnotGeometry args={[0.72, 0.2, 160, 28]} />
        <meshStandardMaterial
          color={color}
          metalness={1}
          roughness={0.16}
          emissive={color}
          emissiveIntensity={0.7}
        />
      </mesh>
      <mesh position={[0, -0.92, 0.145]}>
        <boxGeometry args={[0.9, 0.02, 0.01]} />
        <meshBasicMaterial color={ad.palette.ink} transparent opacity={0.4} />
      </mesh>
      {[0, 1].map((index) => (
        <mesh
          key={index}
          rotation={[Math.PI / 2 + (index ? 0.5 : 0.12), index ? 0.6 : 0, t * (index ? -0.4 : 0.32)]}
        >
          <torusGeometry args={[2.15 + index * 0.22, 0.012, 8, 128]} />
          <meshBasicMaterial
            color={index ? ad.palette.ink : color}
            transparent
            opacity={index ? 0.35 : 0.75}
          />
        </mesh>
      ))}
      {[0, 1, 2].map((index) => {
        const angle = t * 0.85 + (index * Math.PI * 2) / 3;
        return (
          <mesh
            key={`dot-${index}`}
            position={[Math.cos(angle) * 2.2, Math.sin(angle * 1.3) * 0.85, Math.sin(angle) * 0.9]}
          >
            <sphereGeometry args={[0.045, 16, 16]} />
            <meshBasicMaterial color={index === 0 ? color : ad.palette.accent2 || ad.palette.ink} />
          </mesh>
        );
      })}
    </group>
  );
};

/** A rendered product hero on its own studio stage, framed for a reel. */
const ProductStage: React.FC<{ color: string; sceneIndex: number }> = ({ color, sceneIndex }) => {
  const { width, height } = useVideoConfig();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const canvasWidth = Math.round(Math.min(width * 0.94, 1040));
  const canvasHeight = Math.round(Math.min(height * 0.46, canvasWidth * 0.9));
  const stageTop = light
    ? mixColors(ad.palette.surfaceStrong, color, 0.1)
    : mixColors(ad.palette.surface, ad.palette.ink, 0.14);
  const stageMid = mixColors(ad.palette.background, ad.palette.surface, 0.45);
  const stageFloor = mixColors(ad.palette.background, '#000000', light ? 0.04 : 0.3);

  return (
    <AbsoluteFill style={{
      justifyContent: 'center',
      alignItems: 'center',
      paddingBottom: '11%',
      pointerEvents: 'none',
      background:
        `radial-gradient(ellipse 68% 54% at 50% 40%, ${stageTop} 0%, ${stageMid} 46%, ${stageFloor} 100%)`,
    }}>
      <div
        style={{
          position: 'relative',
          width: canvasWidth,
          height: canvasHeight,
          overflow: 'hidden',
        }}
      >
        <ThreeCanvas
          width={canvasWidth}
          height={canvasHeight}
          camera={{ fov: 34, position: [0, 0.2, 7.1] }}
        >
          <ambientLight intensity={light ? 0.9 : 0.5} />
          <directionalLight position={[4, 6, 5]} intensity={3.6} color={ad.palette.ink} />
          <pointLight position={[-4.5, 2.4, 4]} intensity={6} color={color} />
          <pointLight position={[3.4, -2.6, 3]} intensity={2.4} color={ad.palette.accent2 || ad.palette.highlight} />
          <spotLight position={[0, 7, 3]} angle={0.8} penumbra={1} intensity={12} color={ad.palette.highlight} />
          <pointLight position={[0, 1.2, -4]} intensity={5} color={color} />

          <group scale={1.04}>
            <ProductHero color={color} phase={sceneIndex * 0.7} />
          </group>

          {/* No floor disc: its edge cut a hard band across the studio. */}
        </ThreeCanvas>
      </div>
    </AbsoluteFill>
  );
};

export const ThreeDScenes: React.FC<{
  sceneType: SceneType;
  themeColor: string;
  barValues?: { label: string; value: number }[];
  sceneIndex: number;
}> = ({ sceneType, themeColor, barValues, sceneIndex }) => {
  if (sceneType === 'three_d_product') {
    return <ProductStage color={themeColor} sceneIndex={sceneIndex} />;
  }

  if (sceneType === 'three_d_globe') {
    return <ThreeDOrbitalScene color={themeColor} sceneIndex={sceneIndex} />;
  }

  if (sceneType === 'three_d_bars' || sceneType === 'data_viz') {
    return barValues?.length
      ? <ThreeDBarChartScene bars={barValues} color={themeColor} sceneIndex={sceneIndex} />
      : null;
  }

  return null;
};
