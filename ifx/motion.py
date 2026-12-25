"""Procedural macro graphics for the documentary and product cuts."""
import cv2
import numpy as np
from math import sin,cos


def backdrop(plan,c,t,seconds):
    seed=plan['edit_seed']
    index=plan['cues'].index(c)
    phase=seconds*.55+seed%79
    x,y=np.ogrid[:480,:270]
    tone=[(44,133,165),(180,82,29),(87,76,183),(21,143,123)][(seed+index//3)%4]
    center=(135+145*sin(phase),130+180*cos(phase*.71))
    radius=((x-center[1])/155)**2+((y-center[0])/115)**2
    image=np.uint8(np.array([9,15,26])+np.exp(-radius[:,:,None])*np.array(tone))
    mode=(index+seed)%3
    for j in range(18):
        a=j/18
        color=tuple(int(25+v*(.18+.36*a)) for v in tone)
        if mode==0:
            r=round(31+11*j+14*t)
            cv2.ellipse(image,(int(center[0]),int(center[1])),(r,r),phase*45+j*3,0,245,color,1,cv2.LINE_AA)
        elif mode==1:
            k=int((j*32+seconds*32)%576)-48
            cv2.line(image,(0,k),(270,k-116),color,1,cv2.LINE_AA)
        else:
            xx=np.arange(270)
            yy=246+14*j+58*np.sin(xx*.019+phase+a*2)+30*np.cos(xx*.011-phase)
            cv2.polylines(image,[np.int32(np.column_stack((xx,yy)))],False,color,1,cv2.LINE_AA)
    return cv2.resize(image,(1080,1920),interpolation=cv2.INTER_CUBIC)
