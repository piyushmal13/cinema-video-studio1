"""Original pit-lane explainer, with a lathed slick, rim, hub and centre lock."""
import re

COPY=[
 ('race','Four tyres. One stop. Why so fast?', 'FOUR TYRES.', 'ONE STOP.'),
 ('parallel','Each corner has its own crew. All four work at once.', 'FOUR CREWS', 'IN PARALLEL'),
 ('lift','The jacks lift the car, freeing the wheels.', 'LIFT', 'Clear the ground'),
 ('nut','A powered gun releases one central nut on each wheel.', 'ONE NUT', 'per wheel'),
 ('swap','One mechanic pulls the old wheel off. Another slides the new one on.', 'OFF', 'ON'),
 ('secure','The gun tightens the nut. Each corner signals when secure.', 'LOCK', 'Confirm all four'),
 ('release','Jacks down. When the lane is clear, the driver gets the signal.', 'CLEAR LANE', 'Release'),
 ('brand','The secret? Four jobs running on the same clock.', 'ONE CLOCK.', 'Four corners.'),
]


def plan(text,target):
    if not 25<=target<=42 or not re.fullmatch(
        r'(?:(?:make|a|create|cinematic|vertical|explain|reel|on|about|the|how|does|do|an|\d{2}[ -]?seconds?|in)\s+)*(?:f1|formula ?1|formula one) (?:pit stops?|(?:pit )?crew change (?:all )?(?:four |4 )?t[iy]res|t[iy]re change)(?: work)?(?: in \d{2} seconds)?[.? !]*',text.strip(),re.I):
        return
    return dict(kind='custom',method='pit_lane',target=target,palette='gold',title='Four corners',
                cues=[dict(shot='scene'+str(i),visual='brand' if v=='brand' else ('focus','type','ticket')[i%3],
                           line=line,first=a,second=b,hero=v.upper(),voice='am_michael',speed=1.04,minimum=1.65)
                      for i,(v,line,a,b) in enumerate(COPY)])


def mesh(profile,n=96):
    import numpy as np
    from math import sin,cos,tau,hypot
    vertices=[]
    for (r,z),(R,Z) in zip(profile,profile[1:]):
        dr,dz=R-r,Z-z
        norm=hypot(dr,dz)
        def point(angle,radius,depth):
            x,y=cos(angle),sin(angle)
            return radius*x,radius*y,depth,-dz*x/norm,-dz*y/norm,dr/norm
        for i in range(n):
            a,b=tau*i/n,tau*(i+1)/n
            u,v,w,q=point(a,r,z),point(b,r,z),point(b,R,Z),point(a,R,Z)
            vertices.extend((u,v,w,u,w,q))
    return np.asarray(vertices,dtype='f4')


def setup(s):
    shapes={'slick':[(.32,.45),(.44,.5),(.48,.46),(.5,.38),(.5,-.38),(.48,-.46),(.44,-.5),(.32,-.45),(.32,.45)],
            'rim':[(.28,.42),(.30,.48),(.326,.46),(.33,-.46),(.28,-.46),(.28,.42)],
            'hub':[(0,.48),(.45,.48),(.5,.34),(.5,-.5),(0,-.5)]}
    for name,p in shapes.items():
        s.meshes[name]=s.ctx.vertex_array(s.program,[(s.ctx.buffer(mesh(p)),'3f 3f','xyz','normal')])
    s.meshes['lock']=s.ctx.vertex_array(s.program,[(s.ctx.buffer(mesh(shapes['hub'],6)),'3f 3f','xyz','normal')])


def draw(s,d,c,t,time):
    from .art import label,WHITE
    from .stage import rotation
    from math import cos,sin,pi
    v=c['hero'].lower()
    red='#ff5034'
    def smooth(x):
        x=max(0,min(1,x))
        return x*x*(3-2*x)
    def title(y,line,size,color=WHITE):
        label(d,(510,y),line,size,color,810,'mm',858)
    def wheel(x,y,size,yaw,spin,offset=0,lock=0):
        rot=rotation(0,yaw,spin)
        def part(name,dx,dy,z,w,h,depth,color,roll=0):
            a,b,k=rot@([dx*size,dy*size,z*size])
            s.draw(name,None,x+a,y-b,k,w*size,h*size,depth*size,(0,yaw,spin+roll),t*2-1,color)
        steel=(.52,.53,.54)
        rubber=(.07,.073,.078)
        part('hub',0,0,-.08,.55,.55,.08,steel)
        part('slick',0,0,offset,1,1,.42,rubber)
        part('rim',0,0,offset,.998,.998,.42,(.95,.12,.04))
        for j in range(12):
            a=j*pi/6
            part('bar',.16*cos(a),.16*sin(a),offset+.12,.28,.033,.045,steel,j*30)
        part('hub',0,0,offset+.12,.225,.225,.16,rubber)
        part('lock',0,0,offset+.225+lock,.14,.14,.09,(1,.54,.11),lock*530)
    p=smooth(t*1.6)
    if v in ('parallel','secure'):
        title(325,c['first'],110)
        title(460,c['second'],74,red)
        for i in range(4):
            x,y=282+i%2*458,801+i//2*454
            wheel(x,y,348,(-1)**i*14,70*p)
            u=smooth((t-.22-i*.045)*2)
            if u:
                d.arc((x-201,y-201,x+201,y+201),-90,-90+359*u,red if v=='parallel' else '#a2fc90',8)
    elif v=='brand':
        title(482,c['second'],88)
        title(671,c['first'],147,red)
        s.draw('badge','logo',515,1110,0,365,365,40,(0,-25+36*t,0),2*t-1)
        title(1440,'IFXTrades.com',46)
    elif v=='swap':
        u=smooth((t-.16)*1.8)
        wheel(568,963,543,-54+9*t,27*p,.48*sin(pi*u))
        title(389,'OFF' if t<.5 else 'ON',198,red)
        title(1510,'Remove the wheel' if t<.5 else 'Fit the replacement',62)
    else:
        title(339,c['first'],120)
        title(478,c['second'],85,red)
        y=1070
        if v=='lift':
            y=1140-154*p
            d.line((113,1467,917,1467),WHITE,3)
            d.line((886,1467,886,1467-144*p),red,12)
        if v=='release':
            for i in range(5):
                d.ellipse((346+i*80,1460,389+i*80,1503),'#9bed80' if t>.47 else red)
        wheel(501+1240*smooth((t-.55)*2.4) if v=='release' else (623 if v=='nut' else 501),y,660 if v!='nut' else 688,
              -24+36*t if v!='nut' else -52,158*(1-p) if v=='race' else -270*smooth((t-.55)*2.4) if v=='release' else 8*t,
              lock=.33*p if v=='nut' else 0)
