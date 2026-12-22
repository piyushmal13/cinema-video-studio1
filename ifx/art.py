from functools import lru_cache
from math import sin,pi
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from .assets import CACHE

WHITE='#f7f8fa'
GRAY='#a1a8b6'
GOLD='#ffcc66'
RED='#ff705f'
MINT='#78edca'
SLATE='#191d25'
ICE='#a2d8ff'


@lru_cache(192)
def font(size,weight=600):
    f=ImageFont.truetype(str(CACHE/'Inter.ttf'),int(size))
    f.set_variation_by_axes([32,weight])
    return f


def label(draw,xy,value,size,color=WHITE,weight=600,anchor='lm',limit=960):
    face=font(size,weight)
    length=face.getlength(value)
    if length>limit:
        face=font(int(size*limit/length),weight)
    draw.text(xy,value,font=face,fill=color,anchor=anchor)


@lru_cache(8)
def logo(width):
    src=Image.open(CACHE/'logo.png').convert('RGB').crop((144,320,880,636))
    src=src.resize((width,round(width*316/736)),Image.Resampling.LANCZOS)
    src.putalpha(Image.fromarray(np.uint8(np.minimum(255,np.asarray(src).max(axis=2).astype(float)*4))))
    return src


def ticket(letter,color,pl='+$100',reveal=False):
    canvas=Image.new('RGB',(1290,660),'#0e1015')
    d=ImageDraw.Draw(canvas)
    for i in range(-600,1450,11):
        d.line((i,0,i+660,660),fill='#14161b',width=2)
    d.rounded_rectangle((23,23,1266,636),45,outline='#524a3f',width=2)
    canvas.paste(logo(145),(72,68),logo(145))
    label(d,(254,101),'TRADEBOOK  /  PRO',33,GRAY)
    label(d,(1204,102),'TICKET   '+letter,38,color,660,'rm')
    d.line((76,173,1209,173),'#383941',2)
    label(d,(74,252),'CLOSED P&L',37,GRAY)
    label(d,(62,383),pl,168,MINT,580)
    label(d,(76,555),'XAUUSD      /      BUY',38,WHITE)
    for i in range(37):
        x=815+i*10
        d.line((x,523,x,587),'#98999c',1+(i*7%5))
    if reveal:
        label(d,(1190,284),'MAE',36,GRAY,550,'rm')
        label(d,(1190,385),'−$24' if letter=='A' else '−$192',88,color,590,'rm')
    else:
        # Foil guilloche seal
        for i in range(38):
            pts=[(992+int(142*sin(t+.035*i)),346+int(114*sin(t*2+.17*i))) for t in np.arange(0,2*pi+.1,.05)]
            d.line(pts,color,1)
    return canvas


def dashboard(color,selected=0):
    canvas=Image.new('RGB',(1107,1560),'#0d1017')
    d=ImageDraw.Draw(canvas)
    d.rounded_rectangle((24,24,1082,1535),66,outline='#494b53',width=2)
    canvas.paste(logo(156),(83,84),logo(156))
    label(d,(278,121),'Tradebook Pro',57)
    label(d,(1018,125),'DEMO',33,color,550,'rm')
    d.line((80,222,1027,222),'#353944',2)
    label(d,(82,317),'Execution review',75)
    label(d,(86,410),'XAUUSD     /     2 CLOSED TRADES',34,GRAY)
    for i in range(6):
        d.line((85,540+72*i,1016,540+72*i),'#242933',2)
    for i,lo in enumerate((-24,-192)):
        line=curve(lo)
        d.line([(86+int(j*930/(len(line)-1)),655-int(v*1.12)) for j,v in enumerate(line)],
               RED if i else color,7,joint='curve')
    label(d,(92,1020),'TICKET',32,GRAY)
    label(d,(635,1020),'P&L',32,GRAY,600,'rm')
    label(d,(999,1020),'MAE',32,GRAY,600,'rm')
    for i,letter in enumerate('AB'):
        y=1150+176*i
        c=RED if i else color
        d.rounded_rectangle((68,y-76,1038,y+76),24,
            fill='#25232b' if selected==i+1 else '#151920',outline=c if selected==i+1 else '#333640',width=3)
        label(d,(108,y),letter,53,c)
        label(d,(635,y),'+$100',56,MINT,600,'rm')
        label(d,(999,y),'−$24' if not i else '−$192',56,c,600,'rm')
    label(d,(95,1468),'ILLUSTRATIVE DATA',29,GRAY)
    return canvas


def badge():
    canvas=Image.new('RGB',(800,800),'#090b0d')
    d=ImageDraw.Draw(canvas)
    for a in range(35,54,7):
        d.rounded_rectangle((a,a,800-a,800-a),123,outline='#634b26',width=2)
    canvas.paste(logo(617),(92,267),logo(617))
    return canvas


@lru_cache(8)
def curve(low):
    # In dollars, same initial value and close. No interpolation overshoot.
    x=[0,12,-3,9,21,8,11,-5,-14,-9,-24,-8,13,9,36,51,40,61,45,68,74,71,92,84,100] if low==-24 else [
       0,4,-15,-7,-43,-38,-75,-52,-103,-135,-128,-178,-151,-192,-152,-83,-99,-47,-24,-33,10,25,14,79,100]
    return np.interp(np.linspace(0,24,481),np.arange(25),x)


def proof_card(cue,accent,index):
    """Printed matter on a 3D surface, typeset from the current shot only."""
    canvas=Image.new('RGB',(1290,660),'#10141c')
    d=ImageDraw.Draw(canvas)
    for j in range(74):
        x=728+j*8
        d.line([(x,624),(x+133,35)],'#1f2531',2)
    d.rounded_rectangle((20,20,1269,639),44,outline='#575761',width=3)
    canvas.paste(logo(127),(68,75),logo(127))
    label(d,(228,107),'FIELD NOTES',37,GRAY,500)
    label(d,(1215,107),f'{index:02d}',55,accent,520,'rm')
    d.line((69,187,1216,187),'#444956',2)
    label(d,(646,390),cue['hero'],225,accent,620,'mm',1080)
    for x in range(78,1216,19):
        d.line((x,589,x,563 if (x-78)%95==0 else 578),GRAY,3)
    return canvas
