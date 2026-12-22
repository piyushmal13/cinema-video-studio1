"""Shot-specific blocking, all geometry in the renderer's 1080 x 1920 stage."""
from math import pi, cos, sin
from .art import label, WHITE


def reveal(film,d,c,t):
    from .film import smooth,ease
    s=film.stage
    mode=film.plan['cut']
    color=film.accent
    shade=film.tint
    u=smooth(t)
    p=ease(t*2.6)
    first,second=c['first'],c['second']
    if mode=='clock':
        # A machined chapter ring, escapement and ticking hand. No fictitious price/time.
        for j in range(60):
            angle=j*pi/30-.23*(1-p)+.04*u
            radius=365+236*(1-p)
            major=j%5==0
            s.draw('bar',None,520+radius*sin(angle),850-radius*cos(angle),-30+80*cos(angle)*(1-u),
                   14 if major else 6,89 if major else 39,22,(0,17,-angle*180/pi),2*t-1,shade)
        n=int(t*6)
        angle=-1.68+.52*(n+smooth((t*6-n)*4))
        s.draw('bar',None,520+158*sin(angle),850-158*cos(angle),72,14,329,15,
               (0,0,-angle*180/pi),2*t-1,shade)
        s.draw('badge',None,520,850,99,52,52,27,(0,0,45),t,shade)
        label(d,(520,366),c['hero'],114,color,730,'mm',814)
        label(d,(520,1370),first,90,WHITE,670,'mm',830)
        label(d,(520,1480),second,90,color,670,'mm',830)
    elif mode=='macro':
        # Axial pullback from a fan of offset, bevelled metal blades.
        for j in range(16):
            a=2*pi*j/16+.48*p+.08*u
            r=379+167*(1-p)
            s.draw('bar',None,520+r*cos(a),1040+r*sin(a),-221+93*sin(a)+360*(1-p),
                   114,329,65,(22,-24,55-a*180/pi),2*t-1,shade)
        label(d,(520,1030),c['hero'],round(154+94*(1-p)),WHITE,680,'mm',430)
        label(d,(104,385),first,108,WHITE,710,'lm',830)
        label(d,(104,503),second,105,color,620,'lm',830)
    elif mode=='friction':
        # Collapsing error stack. Only the front sheet carries copy.
        for j in range(5,-1,-1):
            q=ease((t-j*.035)*2.3)
            s.draw('ticket',c['shot'] if not j else None,515+(-1)**j*j*(48-42*q),
                   814+j*(65-52*q),-83*j,804,411,29,(12-12*q,(-1)**j*(43-40*q),j*(6-5*q)),2*t-1,shade)
        label(d,(104,1238),first,101,WHITE,740,'lm',835)
        label(d,(104,1360),second,104,color,680,'lm',835)
    elif mode=='handoff':
        # Track a single point as it goes from input to result on an S curve.
        def point(v):
            return (int(510+330*sin(2*pi*v)),int(505+802*v))
        for j in range(30):
            x,y=point(j/29)
            s.draw('badge',None,x,y,-90,24,24,16,(15,j*9+t*65,0),2*t-1,shade if j/29<=u else (.19,.19,.20))
        x,y=point(u)
        s.draw('badge',None,x,y,60,89,89,37,(10,180*u,45),2*t-1,shade)
        label(d,(520,345),first,96,WHITE,680,'mm',834)
        label(d,(520,1470),second,96,color,700,'mm',834)
        d.rounded_rectangle((112,796,928,1016),32,'#12121afa')
        label(d,(520,906),c['hero'],142,WHITE,710,'mm',770)
    else:
        # Alternating shutters open away from a horizontal slit.
        for j in range(12):
            q=ease((t-j*.014)*2)
            for sign in (-1,1):
                s.draw('bar',None,58+j*87,954+sign*(340+322*q),-63,82,606,41,
                       (sign*(73*q),9*t,0),2*t-1,shade)
        label(d,(516,939),c['hero'],182,WHITE,780,'mm',800)
        label(d,(516,751+int(112*(1-p))),first,89,color,680,'mm',811)
        label(d,(516,1120-int(100*(1-p))),second,89,color,680,'mm',811)


def plate(layer,d,pic,c,t,color):
    from PIL import ImageOps, Image
    from .film import smooth
    # Full-width detail insert resolving into an uncropped, readable original.
    progress=smooth(t/.58)
    height=1040 if pic.height>pic.width else 780
    size=(1080,height)
    backdrop=Image.new('RGB',size,'#101014')
    fitted=ImageOps.contain(pic,size)
    scale=1.34-.34*progress
    w,h=[round(k*scale) for k in fitted.size]
    backdrop.paste(fitted.resize((w,h)),((1080-w)//2,(height-h)//2))
    layer.paste(backdrop,(0,905-height//2))
    label(d,(106,298),c['first'],88,WHITE,670,'lm',837)
    label(d,(106,1450),c['second'],90,color,660,'lm',832)
    d.line((106,1532,106+int(800*t),1532),color,5)
