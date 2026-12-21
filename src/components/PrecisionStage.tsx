import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import type {ProductMotion} from '../types';

const curve = Easing.bezier(.19,.82,.24,1);
const ramp = (t:number, a:number, b:number) => interpolate(t,[a,b],[0,1],{
  extrapolateLeft:'clamp', extrapolateRight:'clamp', easing:curve,
});
const mono = '"JetBrains Mono", monospace';

// Each path is an illustration. No market values or performance claims.
const level = (lane:number,i:number) => 290 - i*1.6 + 38*Math.sin(i*.14+lane) + 13*Math.cos(i*.47+lane)
    + 6*Math.sin(i*1.7+lane) + lane*14;
const trace = (lane:number) => Array.from({length:121}, (_,i) => {
  const y = level(lane,i);
  return (i ? 'L':'M') + i*6 + ' ' + y;
}).join(' ');

const Scope:React.FC<{paths:number; accent:string; progress:number; pulse:number}> =
({paths,accent,progress,pulse}) => (
  <svg viewBox="0 0 720 440" style={{width:'100%',overflow:'visible'}}>
    {Array.from({length:13},(_,i)=><path key={i} d={`M${i*60} 0v420 M0 ${i*35}h720`} stroke="#ffffff15"/>)}
    {paths === 1 && Array.from({length:40},(_,i)=>{
      const open=level(0,i*3), close=level(0,i*3+3);
      const color=open>close ? accent : '#ff7798';
      return <g key={i} transform={`translate(${18*i+9} 0)`} opacity={ramp(progress,i/40,(i+1)/40)}>
        <path d={`M0 ${Math.min(open,close)-10} V${Math.max(open,close)+10}`} stroke={color} strokeWidth={2}/>
        <rect x={-5} y={Math.min(open,close)} width={10} height={Math.max(3,Math.abs(open-close))} fill={color}/>
      </g>;
    })}
    {paths > 1 && Array.from({length:paths},(_,i)=><path key={i} d={trace(i)} stroke={i ? '#bfdafe':'#fff'}
      opacity={i ? .35 : 1} strokeWidth={i ? 1.6:4} fill="none" pathLength={1}
      strokeDasharray="1 1" strokeDashoffset={1-Math.max(0,progress-i*.024)}/>)}
    <g transform={`translate(${720*progress} 0)`}>
      <rect width={40+pulse*85} x={-20-pulse*42.5} height="420" fill={accent} opacity=".12"/>
      <path d="M0 0v420" stroke={accent} strokeWidth="3"/>
      <circle cy="420" r={6+pulse*9} fill={accent}/>
    </g>
  </svg>
);

export const PrecisionStage:React.FC<{
  motion:ProductMotion; headline:string; duration:number; themeColor:string; brand?:string;
}> = ({motion,headline,duration,themeColor,brand}) => {
  const {width,height}=useVideoConfig();
  const t=useCurrentFrame()/Math.max(1,duration-1);
  const {phase,items,focus,look}=motion;
  const tall=height>width;
  const mobile=look==='mobile';
  const end=phase==='end';
  const hook=phase==='hook';
  const detail=phase==='detail';
  const flip=detail && !tall;
  const accent=/^#[a-f0-9]{6}$/i.test(themeColor) ? themeColor : '#77f5ce';
  const hit=motion.impactFraction ?? .44;
  const pulse=ramp(t,hit-.045,hit)*(1-ramp(t,hit,hit+.24));
  const arrive=ramp(t,0,.36);
  const leave=end ? 0 : ramp(t,.9,1);
  const progress=.08+.89*ramp(t,0,.94);
  const w=tall?1080:1920, h=tall?1920:1080;
  const title=(end && brand) || headline || items[focus];
  const size=Math.min(tall?102:110,Math.floor(580/Math.sqrt(Math.max(1,title.length))),
    1220/Math.max(...title.split(/\s+/).map(word=>word.length)));
  return <AbsoluteFill style={{overflow:'hidden',background:'#07090f'}}>
    <div style={{position:'absolute',width:w,height:h,transformOrigin:'0 0',transform:`scale(${width/w},${height/h})`,
      background:`radial-gradient(ellipse at ${flip?25:76}% ${tall?62:50}%,${accent}38,transparent 56%),#07090f`,
      color:'#f8f9ff',fontFamily:'Inter, sans-serif',perspective:1900}}>
      <div style={{position:'absolute',left:end?'50%':tall?'48%':flip?'72%':'27%',top:end?'47%':tall?'21%':'49%',
        width:end?w*.8:800,textAlign:tall||end?'center':'left',transform:'translate(-50%,-50%)'}}>
        <div style={{fontFamily:mono,fontSize:25,letterSpacing:4,color:accent,marginBottom:30}}>
          {end ? (brand ? headline : items[focus]) : items[focus]}
        </div>
        <div style={{fontSize:size,fontWeight:650,lineHeight:1.06,letterSpacing:'-.055em',textWrap:'balance'}}>
          {title.split(/\s+/).map((word,i,words)=>{
            const a=.14*i/words.length;
            const enter=ramp(t,a,a+.23);
            return <React.Fragment key={i}><span style={{display:'inline-block',opacity:enter,
              transform:`translateY(${(1-enter)*52}px)`,filter:`blur(${(1-enter)*10}px)`}}>{word}</span>{' '}</React.Fragment>;
          })}
        </div>
      </div>
      {!end && <div style={{position:'absolute',left:tall?'48%':flip?'27%':'72%',top:tall?'58%':'50%',
        width:mobile?440:800,height:mobile?860:620,boxSizing:'border-box',overflow:'hidden',
        padding:mobile?'84px 29px':'48px 42px',borderRadius:mobile?72:32,
        background:'linear-gradient(135deg,#1a202c,#080b12 70%)',border:mobile?'8px solid #858994':'1px solid #ffffff40',
        boxShadow:'inset 0 0 0 4px #07080c,0 60px 110px #0009',
        transform:`translate(-50%,-50%) rotateY(${(1-arrive)*(flip?26:-26)+leave*12}deg) rotateX(${(1-arrive)*12}deg) scale(${1+(hook?.48:-.1)*(1-arrive)+.035*pulse+.08*leave})`}}>
        {mobile && <div style={{position:'absolute',top:18,left:'35%',width:'30%',height:36,borderRadius:22,background:'black'}}/>}
        <div style={{fontSize:24,fontFamily:mono,display:'flex',justifyContent:'space-between',marginBottom:24}}>
          <span>{brand}</span><span style={{color:accent}}>DEMO</span>
        </div>
        <div style={{overflow:"hidden"}}><div style={{transformOrigin:'70% 50%',transform:`scale(${detail?1+.32*arrive:1})`}}>
          <Scope paths={look==='loop'?9:1} accent={accent} progress={progress} pulse={pulse}/>
        </div></div>
        {mobile ? items.map((item,i)=><div key={i} style={{padding:'23px 10px',fontSize:24,
          borderBottom:'1px solid #ffffff26',color:i===focus?accent:'#ddd',
          transform:`translateX(${(1-ramp(t,i*.035,i*.035+.23))*70}px)`,
          background:i===focus?`${accent}18`:'transparent'}}>{item}</div>) :
          <div style={{fontSize:29,color:accent,marginTop:10}}>{items[focus]}</div>}
        <div style={{position:'absolute',inset:0,background:'linear-gradient(110deg,transparent 34%,#ffffff16,transparent 64%)',
          transform:`translateX(${200*ramp(t,0,.59)-100}%)`}}/>
      </div>}
    </div>
  </AbsoluteFill>;
};
