"""Project an extruded handset and a separate live display through one camera."""
from math import sin, cos, pi
import cv2
import numpy as np
from PIL import Image, ImageDraw
from .art import label, WHITE, MINT, RED, GOLD


def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def pose(progress, side):
    # A continuous dolly through detail shots, then pull back on the payoff.
    keys=[(.88,.87,.13,-.12),(.99,.19,.035,-.03),(1.09,-.11,-.04,.035),
          (1.04,-.23,.04,.06),(.93,0,0,0)]
    i=min(3,int(progress))
    u=ease(progress-i)
    zoom,yaw,pitch,roll=np.array(keys[i])*(1-u)+np.array(keys[i+1])*u
    rotation=cv2.Rodrigues(np.array([pitch,yaw*side,roll*side]))[0]
    def project(xy,z):
        pts=np.column_stack((xy,np.full(len(xy),z)))@rotation.T
        return np.float32(pts[:,:2]*(zoom*2200/(2200+pts[:,2:]))+[514,1002])
    return project


def outline():
    for x,y,a in [(250,520,0),(-250,520,90),(-250,-520,180),(250,-520,270)]:
        for angle in np.linspace(a,a+90,16):
            yield x+82*cos(angle*pi/180),y+82*sin(angle*pi/180)


EDGE=np.array(list(outline()))
RECT=np.array([[-320,-590],[320,-590],[320,590],[-320,590]])


def shot(layer,cue,t,index,count,side=1):
    progress=4*(index+t)/count
    project=pose(progress,side)
    canvas=np.zeros((1920,1080,4),np.uint8)
    for z,v in [(46,41),(43,151),(39,76),(27,44),(12,125),(6,220),(2,85),(0,10)]:
        pts=np.rint(project(EDGE,z)).astype(np.int32)
        cv2.fillConvexPoly(canvas,pts,(v,v+4,v+11,255),cv2.LINE_AA)
    screen=Image.new('RGBA',(640,1180))
    d=ImageDraw.Draw(screen)
    d.rounded_rectangle((0,0,639,1179),70,'#09111d',outline='#3b4b5a',width=2)
    d.rounded_rectangle((245,20,395,61),24,'#010205')
    d.rounded_rectangle((210,1146,430,1153),4,WHITE)
    demo=cue.get('style') in ('overview','pathA','pathB','compare')
    if demo:
        label(d,(46,145),'Tradebook Pro',45,WHITE,650,'lm',545)
        label(d,(46,232),'Example',32,MINT,570,'lm',540)
    if demo:
        mode=cue['style']
        for y in range(410,831,105):
            d.line((45,y,595,y),'#263546',2)
        d.line((45,830,595,830),'#9c4e57',3)
        label(d,(46,875),'Stop   -$200',31,RED)
        for j,(low,color) in enumerate([(24,MINT),(192,RED)]):
            active=mode==('pathA','pathB')[j]
            dim=mode in ('pathA','pathB') and not active
            values=[0,13,5,21,-low*.5,-low*.37,-low,-low*.75,-low*.82,3,28,15,61,55,100]
            points=[(47+39*k,550-v*1.4) for k,v in enumerate(values)]
            u=14*ease(t*1.45) if mode=='overview' else 14
            k=int(u)
            x,y=points[k]
            if k<14:
                x+=(points[k+1][0]-x)*(u-k)
                y+=(points[k+1][1]-y)*(u-k)
            d.line(points[:k+1]+[(x,y)],'#344453' if dim else color,7,joint='curve')
            if active or mode=='compare' and j:
                x,y=points[6]
                r=13+19*ease(t*2)
                d.ellipse((x-r,y-r,x+r,y+r),outline=color,width=4)
                d.ellipse((x-9,y-9,x+9,y+9),color)
            label(d,(46+j*287,998),('A' if not j else 'B')+'   -$'+str(low),42,color,640)
    else:
        # Snap the active control into the focal plane on each spoken action.
        enter=ease(t/.18)
        active=ease((t-.2)/.14)
        y=round(401+204*(1-enter))
        d.rounded_rectangle((32,y,608,y+336),54,'#193049',outline=MINT,width=4)
        label(d,(320,y+168),cue['hero'],142,WHITE,740,'mm',536)
        radius=round(28+88*active)
        if 0<active<1:
            d.ellipse((481-radius,706-radius,481+radius,706+radius),outline=MINT,width=8)
        d.rounded_rectangle((60,798,60+round(520*ease(t*2)),806),3,MINT)
        label(d,(320,939),cue['second'],46,WHITE,550,'mm',532)
    if demo and mode=='compare':
        lift=round(130*ease((t-.08)*2.4))
        if lift:
            d.rounded_rectangle((26,1100-lift,614,1100),26,'#192937')
            if lift>=100:
                label(d,(320,1037),'$200 - $192 = $8',53,GOLD,690,'mm',536)
    # Restrict the projective texture lookup to the handset bounds.
    corners=project(RECT,-1)
    x,y,w,h=cv2.boundingRect(corners)
    matrix=cv2.getPerspectiveTransform(np.float32([[0,0],[639,0],[639,1179],[0,1179]]),
                                       corners-np.float32([x,y]))
    cv2.warpPerspective(np.asarray(screen),matrix,(w,h),dst=canvas[y:y+h,x:x+w],
                        borderMode=cv2.BORDER_TRANSPARENT)
    # Restore rounded bezel corners where the display is transparent.
    face=Image.fromarray(canvas)
    under=Image.new('RGBA',layer.size)
    ImageDraw.Draw(under).polygon([tuple(p) for p in project(EDGE,0)],'#0a0e15')
    layer.alpha_composite(under)
    layer.alpha_composite(face)
    title=ImageDraw.Draw(layer)
    label(title,(516,202),cue['first'],42,GOLD,570,'mm',830)
    if demo:
        label(title,(516,295),cue['second'],78,WHITE,710,'mm',860)
