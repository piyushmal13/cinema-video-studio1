import React from 'react';
import {Composition, Sequence, registerRoot} from 'remotion';
import '@fontsource/inter/600.css';
import '@fontsource/jetbrains-mono/400.css';
import {PrecisionStage} from './components/PrecisionStage';

const shots = [
  ['hook','signal','Follow the signal.',0,'#85ffce'],
  ['action','mobile','Take it with you.',1,'#ffab72'],
  ['detail','loop','Compare every run.',2,'#9ed2ff'],
  ['end','signal','Explore the demo',2,'#85ffce'],
] as const;

const Proof=()=> <>{shots.map(([phase,look,headline,focus,themeColor],i)=>
  <Sequence key={phase} from={75*i} durationInFrames={75}>
    <PrecisionStage duration={75} brand="Orbit" {...{headline,themeColor}}
      motion={{phase,look,focus,items:['Signal view','Watchlist','Backtest'],impactFraction:i===1||i===2?.44:.18}}/>
  </Sequence>)}</>;

const Root=()=> <>{[true,false].map(tall=>
  <Composition key={String(tall)} id={tall?'Reel':'Wide'} component={Proof} durationInFrames={300}
    fps={30} width={tall?1080:1920} height={tall?1920:1080}/>)}</>;
registerRoot(Root);
