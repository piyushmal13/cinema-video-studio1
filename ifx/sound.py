import hashlib
import math
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
from scipy.io import wavfile
from .assets import CACHE
RATE=48000


def synthesize(plan, fps=30):
    from kokoro_onnx import Kokoro
    import onnxruntime as ort
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    opts.inter_op_num_threads=1
    engine=None
    folder=CACHE/'takes'
    folder.mkdir(exist_ok=True)
    pos=0
    takes=[]
    profile=plan.get('performance','male')
    for j,cue in enumerate(plan['cues']):
        question=cue['line'].endswith('?')
        lead=profile=='female' or (profile=='duet' and (question or j==0 or j==len(plan['cues'])-1))
        cue['voice']='af_bella' if lead else 'am_michael'
        if plan.get('world'):
            pair={'code':('af_nova','am_onyx'),'crypto':('af_sarah','am_adam'),
                  'finance':('af_bella','am_michael'),'product':('af_heart','am_fenrir'),
                  'documentary':('af_jessica','am_liam')}[plan['world']]
            cue['voice']=pair[0 if lead else 1]
        if plan.get('cut') and not plan.get('world'):
            pair={'clock':('af_heart','am_fenrir'),'macro':('af_bella','am_michael'),
                  'handoff':('af_nova','am_onyx'),'friction':('af_heart','am_michael'),
                  'montage':('af_bella','am_fenrir')}[plan['cut']]
            cue['voice']=pair[0 if lead else 1]
        base={'warm':1.06,'energy':1.19}.get(plan.get('tone'),1.13)
        cue['speed']=round(base+(.045 if question else -.045 if j==len(plan['cues'])-1 else 0),3)
        if cue.get('role'):
            inflection={'hook':.055,'proof':.015,'payoff':-.04,'close':-.055}[cue['role']]
            cue['speed']=round(min(1.27,base+inflection+(.025 if question else 0)),3)
        key=hashlib.sha256(str((cue['voice'],cue['line'],cue['speed'])).encode()).hexdigest()
        path=folder/(key+'.npy')
        if not path.exists():
            if engine is None:
                engine=Kokoro.from_session(ort.InferenceSession(str(CACHE/'kokoro-v1.0.onnx'),opts,
                    providers=['CPUExecutionProvider']),str(CACHE/'voices-v1.0.bin'))
            data,sr=engine.create(cue['line'],voice=cue['voice'],speed=cue['speed'],lang='en-us')
            if sr!=24000 or not np.isfinite(data).all() or np.max(abs(data))<.02:
                raise ValueError('Bad voice take')
            idx=np.where(np.abs(data)>.007)[0]
            data=data[max(0,idx[0]-600):idx[-1]+1800]
            np.save(path,data)
        x=resample_poly(np.load(path,allow_pickle=False),2,1)
        x=sosfilt(butter(2,78,fs=RATE,btype='highpass',output='sos'),x)
        x+=.06*sosfilt(butter(2,[1600,5600],fs=RATE,btype='bandpass',output='sos'),x)
        x=np.tanh(x*(.18/(np.mean(x*x)**.5+1e-6)))
        if cue.get('role') and len(x)>RATE:
            # Even out breathy/sustained phrases without shifting pitch or stereo position.
            from scipy.ndimage import uniform_filter1d
            level=np.sqrt(np.maximum(0,uniform_filter1d(x*x,RATE//10)))
            x*=np.clip((.155/(.001+level))**.36,.75,1.19)
        x[:300]*=np.linspace(0,1,300)
        x[-600:]*=np.linspace(1,0,600)
        frames=math.ceil(max(cue['minimum'],len(x)/RATE+.36)*fps)
        cue.update(start=pos,frames=frames,voice_seconds=round(len(x)/RATE,3))
        takes.append(x)
        pos+=frames
    if plan.get('target'):
        target=plan['target']*fps
        if plan.get('tight'):
            target=min(target,pos+round(.16*fps*len(takes)))
        if pos>target:
            # Never truncate a take. Permit limited natural overrun.
            if pos>target+max(3*fps,target*.12):
                raise ValueError('Spoken script exceeds brief')
        else:
            for i,c in enumerate(plan['cues']):
                before=round((target-pos)*i/len(takes))
                after=round((target-pos)*(i+1)/len(takes))
                c['start']+=before
                c['frames']+=after-before
            pos=target
    plan.update(fps=fps,frames=pos)
    return takes


def mix(plan,takes,path):
    """An original score in D minor. All cues are relative to picture, never wall time."""
    sr=RATE
    total=plan['frames']*sr//plan['fps']
    voice=np.zeros(total)
    music=np.zeros((total,2))
    fx=np.zeros_like(music)
    rng=np.random.default_rng(772)
    tau=2*np.pi
    def put(track,at,x,pan=0):
        i=int(at*sr)
        if i<0:
            x=x[-i:]
            i=0
        if i<total:
            track[i:i+len(x)]+=x[:total-i,None]*np.sqrt([1-pan,1+pan])
    def clock(length):
        return np.arange(round(length*sr))/sr
    def chime(at,hz,amp,pan):
        t=clock(1.24)
        wave=np.sin(tau*hz*t)+.28*np.sin(tau*2.007*hz*t)
        put(fx,at,amp*wave*(1-np.exp(-900*t))*np.exp(-7*t),pan)
    def slam(at,amp):
        t=clock(1.6)
        put(fx,at,amp*np.sin(tau*(43*t+6*(1-np.exp(-37*t))))*np.exp(-5*t))
        put(fx,at,amp*.37*rng.normal(size=len(t))*np.exp(-129*t))
    def swipe(at,pan):
        t=clock(.62)
        wind=sosfilt(butter(2,[240,3200],btype='bandpass',fs=sr,output='sos'),rng.normal(size=len(t)))
        put(fx,at-.37,.14*wind*np.exp(-((t-.32)/.114)**2),pan)
    cues=plan['cues']
    starts={c['shot']:c['start']/plan['fps'] for c in cues}
    for c,x in zip(cues,takes):
        at=starts[c['shot']]
        i=round((at+.125)*sr)
        voice[i:i+len(x)]=x
        if c['shot'] in ('both','a','b','product','review','end'):
            swipe(at,(-1)**c['frames']*.59)
        if c['shot'] in ('win','both','b','gap','product','end'):
            slam(at,.34)
    if plan.get('kind')=='custom':
        for i,c in enumerate(cues):
            at=starts[c['shot']]
            if c.get('role'):
                duration=c['frames']/plan['fps']
                if c['role']=='hook' and plan['cut']=='clock':
                    for k in range(6):
                        chime(at+k*duration/6,1150 if k%2 else 840,.06,.16*(-1)**k)
                elif c['role']=='hook' and plan['cut']=='montage':
                    for k in range(3):
                        slam(at+k*.099,.18)
                elif c['role']=='payoff':
                    slam(at,.35)
                    chime(at+.075,880,.07,0)
                elif c['role']=='hook':
                    slam(at,.26)
                elif c['visual']=='ticket':
                    swipe(at,.22)
                elif c['visual']=='spread':
                    for k in (-1,1):
                        chime(at+.21+k*.06,730+120*k,.06,.33*k)
                continue
            if i%2:
                swipe(at,.41)
            else:
                slam(at,.25)
            chime(at+.22,[440,660,880][i%3],.05,.2)
        starts.update(rewind=-2,both=-1,gap=-2,mae=-1,end=cues[-1]['start']/plan['fps'])
        if plan.get('method')=='gold_lesson':
            for c in cues:
                at=starts[c['shot']]
                length=c['frames']/plan['fps']
                v=c['visual']
                if v=='ingot':
                    for j,hz in enumerate((587,1175,1766,2359)):
                        chime(at+.29*length+.011*j,hz,.082/(1+j),.28*(-1)**j)
                if v=='fall':
                    for j in range(10):
                        chime(at+length*(.39+.039*j),780-44*j,.024,.45-j*.09)
                    slam(at+.78*length,.28)
                if v in ('single','ten'):
                    for j in range(1 if v=='single' else 10):
                        chime(at+length*(.107+j*.044),[587,659,698,880,1175][j%5],.048,(j%5-2)*.31)
                    slam(at+.57*length,.29)
                    if v=='ten':
                        starts.update(gap=at+.38*length,mae=at+.68*length)
                if v=='size':
                    chime(at+.54*length,1046,.054,.42)
    else:
        for at in (.15,starts['both']+.1,starts['both']+.48):
            chime(at,880,.098,-.33)
            chime(at+.095,1318.5,.09,.37)
        t=clock(.63)
        put(fx,starts['rewind']-.115,.093*np.sin(tau*(184*t+584*t*t))*np.sin(np.pi*t/.63)**3)
        put(fx,starts['rewind']+.44,takes[0][::-1][:sr] *.117)
        for shot in ('a','b'):
            at=starts[shot]
            length=next(c['frames'] for c in cues if c['shot']==shot)/plan['fps']
            for j in range(14):
                chime(at+j*.052*length,680-23*j,.017,.45*(-1)**j)
            slam(at+length*.43,.19)
        for j in range(3):
            slam(starts['gap']+.34+j*.56,.19)
    for j in range(3):
        chime(starts['end']+.11+.161*j,[293.66,440,659.25][j],.093,.48*(j-1))
    # Separate the voices from the bass pulse, stereo plucks and pad.
    beat=60/plan.get('bpm',113)
    release=cues[-2]['start']/plan['fps']
    transposition={'clock':2,'macro':-2,'montage':5,'friction':-3}.get(plan.get('cut'),0)
    transposition += {'code':7,'crypto':-1,'finance':0,'product':4,'documentary':-5}.get(plan.get('world'),0)
    world=plan.get('world','finance')
    for j in range(int(total/sr/beat)+1):
        at=beat*j
        if starts['rewind']-.1<at<starts['both'] or starts['gap']-.1<at<starts['mae']:
            continue
        if plan.get('cut') and release-.7<at<release:
            continue
        root=[73.416,58.27,65.406,55][(j//4)%4]*2**(transposition/12)
        t=clock(beat*2.6)
        if j%2==0:
            env=np.sin(np.pi*t/t[-1])**2
            for k,r in enumerate([1,2,3,4.5]):
                put(music,at,.041*env*np.sin(tau*(root*r+.13*k)*t),.37*(k-1.5))
        if at<starts['end']:
            put(music,at,.15*np.sin(tau*(51*t+2*(1-np.exp(-60*t))))*np.exp(-12*t))
            for k in range(2):
                high=np.diff(rng.normal(size=len(t)),prepend=0)
                put(music,at+k*.5*beat,.019*high*np.exp(-82*t),.54*(-1)**k)
            hz=root*[6,4,8,4.5][j%4]
            put(music,at+.75*beat,.042*np.sin(tau*hz*t)*(1-np.exp(-600*t))*np.exp(-8*t),.41*(-1)**j)
            if world=='code' and j%4==3:
                put(fx,at+.31*beat,.034*np.sin(tau*root*8*t)*np.exp(-12*t),-.25)
            elif world=='crypto' and j%4==0:
                put(fx,at,.045*np.sin(tau*(root*.5*t+18*t*t))*np.exp(-4*t),.3)
            elif world=='product' and j%8==0:
                chime(at+.18,root*8,.07,.25)
            elif world=='documentary' and j%4==0:
                put(music,at,.024*np.sin(tau*root*.5*t)*np.exp(-3*t),0)
    # Voice-following bed duck with lookahead at 10ms resolution.
    level=np.max(abs(np.pad(voice,(0,(-total)%480))).reshape(-1,480),axis=1)
    env=np.convolve(np.minimum(1,level*5),np.ones(23)/23,mode='same')
    duck=1-.44*np.interp(np.arange(total)/480+4,np.arange(len(env)),env)
    mix=.90*voice[:,None]+(.80*music+.58*fx)*duck[:,None]
    mix[-sr//2:]*=np.linspace(1,0,sr//2)[:,None]
    wavfile.write(path,sr,np.int16(30500*np.tanh(mix)))
