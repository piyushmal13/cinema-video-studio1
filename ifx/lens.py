"""Full-frame editorial compositor. Timings come from speech, not a fixed beat grid."""
from math import sin,cos,pi
import cv2
import numpy as np
from PIL import Image,ImageDraw
from .art import label,logo
from .night import source

INK='#f9f7f1'
GOLD='#ffc161'
CORAL='#ff7968'
MINT='#84eacc'

def ramp(x):
    return max(0,min(1,x))

def ease(x):
    return 1-(1-ramp(x))**4

def smooth(x):
    u=ramp(x)
    return u*u*(3-2*u)

def card(im,x,y,w,h,title,body,color,progress,angle=0):
    """Animate card tilt, depth and shadow independently of the camera."""
    chip=Image.new('RGBA',(w+80,h+80))
    d=ImageDraw.Draw(chip)
    d.rounded_rectangle((42,56,w+40,h+57),36,'#00000066')
    d.rounded_rectangle((40,40,w+40,h+40),35,'#101a23ed',outline='#ffffff55',width=2)
    d.ellipse((79,83,97,101),fill=color)
    label(d,(117,92),title,37,'#d9e0e6',510,'lm',w-140)
    label(d,(78,h-29),body,66,color,620,'lm',w-82)
    if angle:
        chip=chip.rotate(angle,Image.Resampling.BICUBIC)
    im.alpha_composite(chip,(round(x-40),round(y-40+170*(1-ease(progress)))))

def cursor(d,x,y):
    d.polygon([(x,y),(x+13,y+75),(x+29,y+55),(x+48,y+85),(x+62,y+77),(x+42,y+47),(x+70,y+43)],
              fill=INK,outline='#0b1019',width=4)

def copy(im,c,t,secs,clock):
    d=ImageDraw.Draw(im)
    mode=c['style']
    a,b=c['first'],c['second']
    p=ease(secs*2.7)
    if mode in ('overview','pathA','pathB','compare'):
        from .product import panel
        return panel(im,c,t)
    def line(x,y,word,size,colour=INK,delay=0,align='lm',width=842,weight=540):
        if secs<delay or not word:
            return
        rise=ease((secs-delay)*3.25)
        label(d,(x,round(y+86*(1-rise))),word,size,colour,weight,align,width)
    if mode in ('question','lower','resolve'):
        y=1220 if mode!='resolve' else 1060
        d.line((104,y-107,104+int(110*p),y-107),GOLD,5)
        line(104,y,a,97)
        line(104,y+126,b,113,GOLD,.37,weight=720)
    elif mode=='word':
        line(519,851,a,84,INK,.04,'mm')
        line(519,1050,b,232,GOLD,.43,'mm',846,745)
    elif mode=='alert':
        card(im,143,1100,760,211,a,b,CORAL,secs*2.4,-3+3*p)
        d=ImageDraw.Draw(im)
        x=170+int(656*smooth(t))
        d.line((170,1355,x,1355),CORAL,3)
    elif mode=='order':
        for i in range(3):
            u=ease((secs-i*.13)*2.3)
            if not u:continue
            card(im,150+74*i+round((1-u)*460),554+i*199,665,228,
                 ['History','Order ticket','New order'][i],['Closed','Draft','Review entry'][i],
                 [CORAL,INK,GOLD][i],u,-5+3*i+2*t)
        d=ImageDraw.Draw(im)
        cursor(d,round(897-234*smooth(t*1.35)),round(1470-318*ease(t*1.5)))
    elif mode=='echo':
        line(108,745,a,108)
        line(108,905,b,107,GOLD,.56,weight=740)
        for j in range(18):
            x=123+j*45
            y=1225-42*sin(j*.86)-j*4
            h=(25+abs(42*sin(j*.63)))*ease((t-j*.027)*3)
            d.line((x,y-h,x,y+h),MINT if j%3 else CORAL,3)
            d.line((x,y-h*.43,x,y+h*.43),MINT if j%3 else CORAL,21)
    elif mode=='silence':
        line(517,955,a,103,INK,.12,'mm',836,680)
    elif mode=='strike':
        line(106,927,a,131)
        line(106,1111,b,206,CORAL,.36,weight=740)
        u=ease((t-.49)*4)
        d.line((105,1251,105+round(563*u),1251-round(45*u)),CORAL,7)
    elif mode=='pause':
        u=smooth(t)
        d.arc((425,718,625,918),-90,-90+359*u,GOLD,7)
        for x in (500,546):
            d.rounded_rectangle((x-8,783,x+8,853),4,INK)
        line(520,1050,a,85,INK,.19,'mm')
    elif mode in ('type','delete'):
        y=1050
        d.rounded_rectangle((80,800,956,1318),33,fill='#0a131cea',outline='#ffffff55',width=2)
        line(138,891,'TRADE JOURNAL',32,GOLD,weight=720)
        d.line((138,955,886,955),'#ffffff44',2)
        if mode=='type':
            line(138,y,a[:int(len(a)*ramp(t*1.72))],66)
            line(138,y+100,b[:int(len(b)*ramp((t-.42)*3.7))],76,MINT)
        else:
            line(138,y,'Because…',55)
            line(138,y+100,a[:int(len(a)*ramp(t*1.78))],66,CORAL)
            u=ease((t-.71)*5)
            d.line((131,1170,131+round(645*u),1170-round(41*u)),CORAL,7)
    elif mode=='sign':
        line(520,1050,a,77,INK,.02,'mm',830)
        line(520,1164,b,63,GOLD,.32,'mm',823,670)
        mark=logo(192)
        im.alpha_composite(mark,(424,round(829+52*(1-p))))
    elif mode=='centre':
        line(522,817,a,90,INK,.03,'mm',820)
        line(522,952,b,113,GOLD,.33,'mm',842,715)
    elif mode=='aside':
        card(im,101,1111,812,230,a,b,GOLD,secs*2.1,-2+2*p)
    else:
        line(100,460,a,93)
        line(100,580,b,106,MINT,.25,weight=705)


class Cinema:
    def __init__(self,plan):
        self.plan=plan
        self.web={}
        self.cap=None
        self.index=-1
        self.last=None
        self.paths={} if plan.get('motion_only') else {k:str(source(k)) for k in {c['clip'] for c in plan['cues']}}
        self.vignette=np.uint8(255*np.clip(.97-.29*np.linspace(-1,1,1080)[None,:]**2-.3*np.linspace(-1,1,1920)[:,None]**2,0,1))
        self.vignette=cv2.cvtColor(self.vignette,cv2.COLOR_GRAY2RGB)
        self.lut=np.uint8(np.clip((np.arange(256)/255.)**.9*253,0,255))
        cv2.setNumThreads(3)
    def render(self,i):
        c=next(c for c in reversed(self.plan['cues']) if c['start']<=i)
        f=i-c['start']
        fps=self.plan['fps']
        t=f/c['frames']
        secs=f/fps
        if self.plan.get('motion_only'):
            from .motion import backdrop
            frame=backdrop(self.plan,c,t,i/fps)
        else:
            if self.index!=c['start']:
                if self.cap is not None:self.cap.release()
                self.index=c['start']
                cap=self.cap=cv2.VideoCapture(self.paths[c['clip']])
                frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                if frames<12:raise ValueError('Missing footage frames')
                self.rate=min(.98*cap.get(cv2.CAP_PROP_FPS)/fps,(frames-2)/c['frames'])
                start=int((frames-1-self.rate*c['frames'])*c['offset'])
                cap.set(cv2.CAP_PROP_POS_FRAMES,start)
                self.read=-1
            while self.read<int(f*self.rate):
                ok,self.pic=self.cap.read()
                if not ok:raise ValueError('Video decode stopped')
                self.read+=1
            h,w=self.pic.shape[:2]
            zoom=1.02+.087*(t if c['travel']==1 else 1-t)+.036*(1-ease(secs*2))
            hh=int(min(h,w*16/9)/zoom)
            ww=round(hh*9/16)
            center={'7578640':.489,'7033786':.545,'4496268':.522,'8554164':.47}.get(c['clip'],.5)
            x=int(np.clip(w*(center+.047*c['travel']*(t-.5))-ww/2,0,w-ww))
            y=int((h-hh)*.45)
            frame=cv2.resize(self.pic[y:y+hh,x:x+ww],(1080,1920))
            frame=cv2.cvtColor(cv2.LUT(frame,self.lut),cv2.COLOR_BGR2RGB)
        mode=c['style']
        dark=.77 if mode in ('question','alert','order','sign','lower') else .52
        if mode in ('order','alert','delete','aside','type'):
            r=1+int(4*smooth(secs*2))
            small=cv2.resize(frame,(1080//r,1920//r))
            frame=cv2.resize(cv2.GaussianBlur(small,(7,7),1.4),(1080,1920))
        frame=cv2.multiply(frame,self.vignette,scale=dark/255.)
        if self.last is not None and secs<.13:
            k=smooth(secs/.13)
            frame=cv2.addWeighted(frame,.33+.67*k,self.last,.67*(1-k),0)
        if f==c['frames']-1:
            self.last=frame
        layer=Image.new('RGBA',(1080,1920))
        if (self.plan.get('method')=='tradebook_demo' and self.plan.get('motion_only')
                and mode in ('overview','pathA','pathB','compare') and not c.get('comparison')):
            from .device_shot import shot
            shot(layer,c,t,self.plan['cues'].index(c)-2,4,1 if self.plan['edit_seed']%2 else -1)
        else:
            copy(layer,c,t,secs,i/fps)
        result=Image.fromarray(frame)
        result.paste(layer,mask=layer.getchannel('A'))
        if i==self.plan['frames']-1 and self.cap is not None:self.cap.release()
        return np.asarray(result)
