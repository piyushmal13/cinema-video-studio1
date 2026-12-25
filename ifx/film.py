"""Vertical motion direction. Design coordinates are 1080 x 1920."""
import sys
from math import sin,cos,pi
import numpy as np
import cv2
from PIL import Image, ImageDraw
from .art import WHITE, GRAY, GOLD, RED, MINT, ICE, label, ticket, badge, dashboard, curve, logo, proof_card

def clamp(t):
    return min(1,max(0,t))


def ease(t):
    return 1-(1-clamp(t))**4


def smooth(t):
    t=clamp(t)
    return t*t*(3-2*t)


def banner(d,t,first,second,color):
    for i,line in enumerate((first,second)):
        p=ease((t-.028*i)*4.8)
        label(d,(519,338+112*i+int(52*(1-p))),line,103,WHITE if not i else color,630,'mm',884)


def trace(d,low,n,color,marker=True):
    line=curve(low)
    pts=[(116+round(i*813/480),934-round(v*2.13)) for i,v in enumerate(line[:n+1])]
    for k in range(6,len(pts),7):
        x,y=pts[k]
        d.line((x,y,x,934),color+'24',3)
    if len(pts)>1:
        d.line(pts,color,7,joint='curve')
    x,y=pts[-1]
    if marker:
        for r,a in [(38,'26'),(23,'60'),(11,'ff')]:
            d.ellipse((x-r,y-r,x+r,y+r),color+a)
    return x,y


class Film:
    def __init__(self,plan,superres=False):
        self.plan=plan
        self.plates=[]
        self.web={}
        self.accent=ICE if plan['palette']=='silver' else GOLD
        self.tint=(.49,.81,1) if self.accent==ICE else (1,.72,.32)
        if plan.get('cut') and not plan.get('method'):
            from .direction import CUTS
            self.accent=CUTS[plan['cut']][2]
            self.tint=tuple(x/255 for x in bytes.fromhex(self.accent[1:]))
        if plan.get('world') and not plan.get('method'):
            from .direction import WORLDS
            world=WORLDS[plan['world']]
            self.accent=world['color']
            self.tint=world['tint']
        self.superres=superres
        factor=2 if sys.platform=='win32' else 1.5
        from .stage import Stage
        self.stage=s=Stage(int(1080*factor),int(1920*factor)) if superres else Stage(1080,1920)
        for i,cue in enumerate(plan['cues']):
            if cue.get('visual')=='ticket' or (cue.get('role')=='hook' and plan.get('cut')=='friction'):
                s.texture(cue['shot'],proof_card(cue,self.accent,i+1))
        if plan.get('method')=='pit_lane':
            from .pit import setup
            setup(s)
            self.tint=(1,.17,.055)
        for letter in 'AB':
            s.texture(letter,ticket(letter,self.accent if letter=='A' else ICE))
            s.texture(letter+'!',ticket(letter,self.accent if letter=='A' else RED,reveal=True))
        s.texture('logo',badge())
        if plan.get('method')=='gold_lesson':
            from .gold_art import engraving
            s.texture('gold',engraving())
        for i in range(3):
            s.texture(str(i),dashboard(self.accent,i))
        y,x=np.mgrid[0:480,0:270]/270.
        self.x=x
        self.y=y
        cv2.setNumThreads(2)

    def backdrop(self,time,red):
        x,y=self.x,self.y
        dx=x-.5-.27*cos(time*.75)
        dy=y-.84-.16*sin(time*.9)
        hue=np.array([1,.23,.10]) if red else np.array(self.tint)
        light=np.exp(-3*dx*dx-4*dy*dy)
        beams=np.exp(-abs(dx+.76*dy)*5)*light
        base=(np.array([6,8,13])+np.exp(-4*(x-.14)**2-5*(y-1.25)**2)[:,:,None]*np.array([9,16,28])+
              (light*34+beams*26)[:,:,None]*hue)
        world=self.plan.get('world','finance')
        if world=='code':
            grid=(np.sin(x*180+time*1.5)**18+np.sin(y*260-time*.8)**18)*5
            base += grid[:,:,None]*np.array([.6,.35,1.2])
        elif world=='crypto':
            ring=np.exp(-abs(np.sqrt((x-.5)**2+(y-.67)**2)-(.14+.08*sin(time*.7)))*55)*18
            base += ring[:,:,None]*np.array([.15,.45,1.0])
        elif world=='product':
            base += np.exp(-6*(x-.72)**2-9*(y-.35)**2)[:,:,None]*np.array([26,8,3])
        elif world=='documentary':
            base += np.exp(-10*(y-.78)**2)[:,:,None]*np.array([2,20,12])
        return cv2.resize(np.uint8(base),(1080,1920),interpolation=cv2.INTER_LINEAR)

    def bars(self,t,reverse=False):
        s=self.stage
        for i in range(-15,16):
            j=i+15
            h=60+190*abs(sin(j*2.33))
            x=540+i*93+(t-.5)*(720 if reverse else -470)
            y=1210-i*21+104*sin(i*.81)+55*sin(t*3+j)
            z=195*cos(i*.38+t*2)-405
            tint=self.tint if j%3 else (.4,.48,.57)
            s.draw('bar',None,x,y,z,7,h+113,8,(0,25+t*50,0),.2,tint)
            s.draw('bar',None,x,y,z,56,h,54,(0,25+t*50,0),.4+sin(t*5),tint)

    def shots(self,d,cue,t,time):
        s=self.stage
        a=self.accent
        name=cue['shot']
        e=ease(t*2.1)
        sweep=-1.2+2.7*t
        if name=='win':
            opener={'interrupt':('Another win.','+$100'),'question':('Which trade','nearly stopped out?'),
                    'challenge':('Pick the','safer trade.')}[self.plan['hook']]
            banner(d,t,*opener,a)
            self.bars(t)
            s.draw('ticket','A',504,866+140*(1-e),850*(1-e),852,436,30,
                   (24-18*e,-38+48*e,17-12*e),sweep,self.tint)
        elif name=='rewind':
            self.bars(1-t,True)
            p=smooth(t*1.5)
            s.draw('ticket','A',504-1410*p,866-330*p,620*p,852,436,30,
                   (6+70*p,10-91*p,5+28*p),sweep,self.tint)
            banner(d,t,'Wait.','Play it back.',a)
            for j in range(2):
                x=490+116*j-22*sin(15*t)
                d.polygon([(x,885),(x,1045),(x-106,965)],WHITE)
            for i in range(16):
                x=int((i*153-2000*t)%1450)
                y=672+44*i
                d.line((x,y,x-104-i*13,y),a+'63',2)
        elif name in ('both','ask','review'):
            ask=name=='ask'
            reveal=name=='review'
            title=('Same profit.','Different risk.') if not ask else ('Which one','almost hit its stop?')
            if reveal:
                title=('Compare the risk','behind each win.')
            banner(d,t,*title,a)
            for i,letter in enumerate('AB'):
                p=ease((t-i*.11)*2.45) if not ask else 1
                sign=1 if i else -1
                z=(sin((t-i*.5)*2*pi)*110 if ask else 0)+(-450*(1-p))
                if reveal:
                    z=65*cos(6*t+i*pi)
                s.draw('ticket',letter+('!' if reveal else ''),519+sign*(900*(1-p)+8),
                       794+475*i+sin(time*2+i)*13,z,789,404,26,
                       (5*sign,sign*(42*(1-p)+6*cos(time)),sign*(2+18*(1-p))),sweep-i*.26,
                       self.tint if not i else (.48,.72,.91))
            if ask:
                label(d,(520,1550),'A     /     B',48,a,620,'mm')
        elif name in ('a','b','mae'):
            b=name!='a'
            low=-192 if b else -24
            color=RED if b else a
            if name=='mae':
                if t<.38:
                    label(d,(519,384),'MAE',round(222+122*(1-ease(t*3))),a,680,'mm')
                else:
                    banner(d,t-.38,'Maximum adverse','excursion',a)
            else:
                banner(d,t,'Trade '+('B' if b else 'A'),'−$'+str(round(abs(low)*smooth(t*1.97))),color)
            for k,value in enumerate([100,50,0,-50,-100,-150,-200]):
                y=934-round(value*2.13)
                d.line((116,y,930,y),'#ffffff24',2)
            label(d,(118,672),'EXIT    +$100',32,MINT)
            label(d,(118,889),'ENTRY',30,GRAY)
            label(d,(118,1413),'STOP    −$200',34,RED)
            d.line((116,1360,930,1360),RED,3)
            if b:
                trace(d,-24,480,'#776850',False)
            n=round(smooth(t*1.18)*480) if name!='mae' else 480
            trace(d,low,n,color)
            idx=int(np.argmin(curve(low)))
            x=116+round(idx*813/480)
            y=934-round(low*2.13)
            if n>=idx:
                if name=='mae':
                    bottom=934+int((y-934)*ease(t*2.6))
                    d.rectangle((x-29,934,x+29,bottom),a+'42')
                    d.line((x,934,x,bottom),a,4)
                    for yy in [934,bottom]:
                        d.line((x-22,yy,x+22,yy),a,5)
                    d.rounded_rectangle((x+46,1085,x+240,1240),20,'#0e1016ed')
                    label(d,(x+66,1130),'MAE',43,a)
                    label(d,(x+66,1197),'$192',62,WHITE)
                else:
                    d.ellipse((x-12,y-12,x+12,y+12),WHITE)
                    if b:
                        d.line((x+12,y,x+127,y),WHITE,2)
                        d.rounded_rectangle((x+118,y-90,x+304,y+2),16,'#170e10')
                        label(d,(x+211,y-47),'−$192',50,WHITE,650,'mm')
                    else:
                        label(d,(x,y+80),'−$24',50,WHITE,650,'mm')
        elif name=='gap':
            # Macro insert. Preserve the exact dollar difference at the punch-in.
            p=ease(t*3.8)
            y=1170-270*p
            banner(d,t,'Only $8','from the stop.',RED)
            d.polygon([(-40,610),(492,y),(1120,558),(1120,585),(492,y+21),(-40,637)],RED)
            d.line((0,1200,1080,1200),RED,9)
            d.line((492,y+8,492,1200),WHITE,4)
            d.ellipse((475,y-8,509,y+26),WHITE)
            if p>.83:
                label(d,(514,1051),'$8',106,WHITE)
            label(d,(490,int(y)-88),'−$192',49,RED,600,'mm')
            label(d,(490,1270),'STOP     −$200',44,RED,600,'mm')
        elif name=='product':
            p=ease(t*2.7)
            banner(d,t,'Tradebook Pro','by IFX Trades',a)
            s.draw('screen',str(0 if t<.48 else 1 if t<.72 else 2),512,1050+400*(1-p),
                   -250+245*t,715,1008,42,(28*(1-p)+4,-48*(1-p)+11-16*t,10*(1-p)+3-5*t),
                   sweep,self.tint)
            label(d,(514,1630),'MT4    /    MT5     •     TRADE HISTORY',30,GRAY,540,'mm')
        else:
            p=ease(t*2.8)
            s.draw('badge','logo',519,658,-100+100*p,440,440,54,(16*(1-p),-77*(1-p)+6*sin(t*6),9*(1-p)),sweep,self.tint)
            label(d,(519,1040),'Tradebook Pro',102,WHITE,650,'mm')
            label(d,(519,1165),'Try 5 tickets free',69,a,550,'mm')
            label(d,(519,1354),'IFXTrades.com',51,WHITE,570,'mm')
            d.line((284,1417,284+int(468*ease(t*2)),1417),a,3)

    def render(self,i):
        cue=next(c for c in reversed(self.plan['cues']) if i>=c['start'])
        name=cue['shot']
        time=i/self.plan['fps']
        t=(i-cue['start'])/cue['frames']
        bg=self.backdrop(time,name in ('b','gap'))
        self.stage.frame.clear(0,0,0,0)
        layer=Image.new('RGBA',(1080,1920))
        d=ImageDraw.Draw(layer)
        if self.plan.get('method')=='pit_lane':
            from .pit import draw
            draw(self.stage,d,cue,t,time)
        elif name!='end' and 'ledger' not in cue and not self.plan.get('cut'):
            label(d,(519,185),'IFX TRADES     /     ILLUSTRATION',27,GRAY,510,'mm')
        if self.plan.get('method')!='pit_lane':
            if self.plan.get('kind')=='custom':
                n=self.plan['cues'].index(cue)
                if 'ledger' in cue and cue['visual']!='brand':
                    from .journal_cut import draw
                    banner(d,t,cue['first'],cue['second'],self.accent)
                    draw(d,cue,t)
                elif n in self.web and cue['visual']!='brand':
                    from .sources import show
                    show(self,d,cue,t,i,n,layer)
                elif n<len(self.plates) and n%2==0 and cue['visual']!='brand' and self.plan.get('cut'):
                    from .sequence import plate
                    plate(layer,d,self.plates[n],cue,t,self.accent)
                elif n<len(self.plates) and cue['visual']!='brand':
                    from .plates import compose
                    banner(d,t,cue['first'],cue['second'],self.accent)
                    compose(layer,self.plates[n],t,n)
                    label(d,(510,1460),cue['hero'],75,self.accent,620,'mm',826)
                elif (self.plan.get('product_style')=='device' and 0<n<=min(3,len(self.plan['cues'])-2)
                      and cue['visual']!='brand' and not self.plan.get('method')):
                    from .device_shot import shot
                    shot(layer,cue,t,n-1,min(3,len(self.plan['cues'])-2))
                else:
                    self.custom(d,cue,t,time)
            else:
                self.shots(d,cue,t,time)
        if 'ledger' in cue and cue['visual']!='brand':
            # Ledger graphics are entirely in the text layer. Skip a blank GPU readback.
            im=Image.fromarray(bg)
        elif name not in ('a','b','gap','mae'):
            geom=self.stage.read()
            if self.superres:
                geom=cv2.resize(geom,(1080,1920),interpolation=cv2.INTER_AREA)
            small=cv2.resize(geom[:,:,3],(270,480))
            shadow=cv2.resize(cv2.GaussianBlur(small,(0,0),11),(1080,1920))
            bg[28:]=cv2.multiply(bg[28:],cv2.cvtColor(255-shadow[:-28]//2,cv2.COLOR_GRAY2RGB),scale=1/255)
            im=Image.fromarray(bg)
            im.paste(Image.fromarray(geom),mask=Image.fromarray(geom[:,:,3]))
        else:
            im=Image.fromarray(bg)
        im.paste(layer,mask=layer.getchannel('A'))
        frame=np.asarray(im)
        # Soft shoulder bloom. Short directional shutters only on whip moves.
        size=(270,480)
        small=cv2.resize(frame,size,interpolation=cv2.INTER_AREA)
        bloom=cv2.GaussianBlur(cv2.subtract(small,(165,165,165,0)),(0,0),5)
        frame=cv2.addWeighted(frame,1,cv2.resize(bloom,(1080,1920)),.42,0)
        if name=='rewind' and .08<t<.62:
            frame=cv2.addWeighted(frame,.63,cv2.blur(frame,(65,1)),.37,0)
        # Lens pushes into the ticket history, then into the eight dollar gap.
        if name=='product' and t>.5:
            push=smooth((t-.50)*4)*(1-smooth((t-.91)*12))
            frame=cv2.warpAffine(frame,cv2.getRotationMatrix2D((520,1010),-1*push,1+.115*push),(1080,1920))
        if name=='b' and t>.91:
            push=smooth((t-.91)*11)
            frame=cv2.warpAffine(frame,cv2.getRotationMatrix2D((556,1343),0,1+2.6*push),(1080,1920))
        return frame

    def custom(self,d,cue,t,time):
        a=self.accent
        s=self.stage
        visual=cue['visual']
        world=self.plan.get('world','finance')
        if world=='code' and visual in ('type','focus'):
            for j in range(10):
                y=580+j*92
                d.line((90,y,990,y),a+'38',2)
                d.line((110+(j*57)%360,y,220+(j*83)%510,y),a+'aa',5)
        elif world=='crypto' and visual in ('candles','dial','focus'):
            for j in range(12):
                x=130+j*73
                h=40+int(120*(.5+.5*sin(time*2+j)))
                d.line((x,1110-h,x,1110+h),a+'90',3)
                d.rectangle((x-15,1110-h//2,x+15,1110+h//3),a+'66')
        elif world=='product' and visual in ('ticket','screen','focus'):
            d.rounded_rectangle((92,560,948,1380),42,'#0a0c12aa',outline=a+'88',width=4)
        elif world=='documentary' and visual in ('focus','tiles'):
            for j in range(6):
                d.arc((110+j*35,650+j*35,930-j*35,1460-j*35),190,350,a+'62',3)
        if self.plan.get('method')=='gold_lesson':
            from .gold_art import lesson
            return lesson(s,d,visual,t,time)
        if cue.get('role')=='hook':
            from .sequence import reveal
            return reveal(self,d,cue,t)
        if cue.get('role')=='payoff' and visual in ('focus','type','dial'):
            p=smooth(t*1.9)
            for j in range(20):
                s.draw('bar',None,82+46*j,1189+60*sin(j*.34+t*2),-35,32,58+60*p,28,
                       (9,74*p+4*j,0),t,self.tint)
            label(d,(520,657),cue['first'],98,WHITE,660,'mm',825)
            label(d,(520,892),cue['hero'],round(229+90*(1-p)),a,770,'mm',834)
            label(d,(520,1410),cue['second'],101,WHITE,660,'mm',820)
            return
        banner(d,t,cue['first'],cue['second'],a)
        p=ease(t*2.4)
        if visual=='brand':
            s.draw('badge','logo',518,946,(1-p)*320,474,474,60,(16*(1-p),-66*(1-p)+4,0),2.5*t-1,self.tint)
            label(d,(518,1380),'IFXTrades.com',67,WHITE,610,'mm')
            return
        if visual=='ticket':
            q=smooth((t-.78)*4.55)
            s.draw('ticket',cue['shot'],517+120*(1-p)-85*q,992+18*sin(time*2),
                   -250+300*p+175*q,824,422,32,(9-10*p,-21*(1-p)+9*t-5-12*q,10*(1-p)-4*t),
                   2*t-1,self.tint)
            return
        if visual=='spread':
            gap=44+185*ease(t*2)-139*smooth((t-.57)*3)
            for sign,color,tint,word in [(-1,MINT,(.27,.84,.64),'BID'),(1,RED,(1,.26,.17),'ASK')]:
                x=519+sign*gap
                s.draw('bar',None,x,990,-40,42,467,50,(9,32*sin(3*t),0),2*t-1,tint)
                label(d,(x,667),word,41,color,620,'mm')
            d.line((550-gap,987,488+gap,987),a,4)
            label(d,(519,1411),cue['hero'],127,a,660,'mm',829)
            return
        if visual=='focus':
            x,y=519+243*(1-p),1000-258*(1-p)
            for j in range(17):
                k=122+j*50
                d.line((k,617,k,1417),'#77859c35',2)
                d.line((122,k+495,922,k+495),'#77859c35',2)
            for sign in (-1,1):
                d.line((x+sign*320,y,x+sign*400,y),a,3)
                d.line((x,y+sign*160,x,y+sign*399),a,3)
            for j in range(4):
                angle=90*j+90*(1-p)+12*t
                d.arc((x-345,y-345,x+345,y+345),angle+17,angle+74,a,6)
            label(d,(519,1000),cue['hero'],145,WHITE,670,'mm',571)
            return
        if visual=='tiles':
            for row in range(6):
                for col in range(7):
                    k=row*7+col
                    x,y=520+(col-3)*118,935+(row-2.5)*101
                    f=ease((t-k*.006)*2.65)
                    tint=self.tint if k%4 else (.36,.43,.55)
                    z=145*sin(t*5+col*.44+row*.73)-120
                    s.draw('bar',None,x,y+600*(1-f),z,73,71,70,(45*f+8,16+60*t,15),2*t-1,tint)
        if visual=='candles':
            self.bars(t)
        if visual=='dial':
            for i in range(91):
                theta=pi*(.75+1.5*i/90)
                x,y=cos(theta),sin(theta)
                size=276 if i%5==0 else 296
                d.line((520+x*size,1000+y*size,520+x*322,1000+y*322),a if i<=90*p else GRAY,6)
        if visual=='type':
            # Counter-rotating blades frame the keyword without passing over the text.
            # The central mask keeps the typography legible even on bright speculars.
            sign=-1 if self.plan.get('cut') in ('clock','handoff') else 1
            for j in range(32):
                angle=2*pi*j/32+sign*(.37*(1-p)+.12*t)
                radius=354+64*(1-p)+16*sin(2*angle+4*t)
                s.draw('bar',None,519+radius*cos(angle),1005+radius*sin(angle),-104,
                       43,138,35,(18,21+35*sin(3*t+j*.4),90-angle*180/pi),
                       2*t-1,self.tint if j%4 else (.39,.48,.56))
            d.rounded_rectangle((82,879,956,1141),42,fill='#090f19f4',outline=a+'6b',width=2)
        large=visual in ('type','dial')
        label(d,(520,1010 if large else 1440),cue['hero'],round((184 if large else 93)*(1+.32*(1-p))),
              a if large else WHITE,690,'mm',547 if visual=='dial' else 834)
