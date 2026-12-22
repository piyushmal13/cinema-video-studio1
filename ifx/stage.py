"""Bevelled metal geometry, perspective lens, procedural strip lights and front decals."""
import sys
from math import radians, sin, cos, pi
import numpy as np
import moderngl as gl


VERTEX="""
#version 330
uniform mat3 turn;
uniform vec3 center;
uniform vec2 size;
uniform float thick;
in vec3 xyz;
in vec3 normal;
out vec3 world, N;
out vec2 uv;
out float front;
void main(){
    uv=xyz.xy+0.5;
    front=normal.z;
    N=turn*normal;
    world=center+turn*(xyz*vec3(size,thick));
    float d=2400.-world.z;
    gl_Position=vec4(world.xy/vec2(540.,960.)*2400.,(d-2400.)*.65,d);
}
"""
FRAG="""
#version 330
uniform sampler2D tex;
uniform vec3 tint;
uniform float sweep;
uniform float material;
in vec2 uv;
in vec3 N,world;
in float front;
out vec4 rgb;
void main(){
    vec3 n=normalize(N);
    vec3 eye=normalize(vec3(0.,0.,2400.)-world);
    vec3 ray=reflect(-eye,n);
    float angle=dot(ray,vec3(1.,.4,.08));
    float key=exp(-abs(angle-sweep)*8.);
    float strip=exp(-abs(ray.y-.26)*23.)+exp(-abs(angle+.56)*40.);
    float fill=smoothstep(-.42,.76,ray.y);
    float rim=pow(1.-max(0.,dot(eye,n)),3.);
    vec3 metal=tint*(.19+fill*.68+strip*1.4+key*.95+rim*.6)+.27*strip+.22*key;
    if(material>1.5 && front>.999){
        vec2 st=vec2(uv.x,1.-uv.y);
        float stamp=texture(tex,st).r;
        float bevel=texture(tex,st+vec2(.003,.002)).r-texture(tex,st-vec2(.003,.002)).r;
        float brush=fract(sin(dot(floor(st*vec2(68.,1800.)),vec2(91.3,37.2)))*4311.);
        float glint=exp(-abs(angle+sweep*.33-.14)*14.);
        float light=.64+.29*cos(angle*8.+.4)+.26*key+.18*strip+.39*glint+.006*brush;
        metal=mix(vec3(.54,.29,.055),vec3(1.2,.89,.37),light)
              +vec3(.12,.17,.37)*(glint+key+.4*strip);
        metal=metal*(1.-.64*stamp)+bevel*.43;
    } else if(front>.999 && material>.5){
        vec3 art=texture(tex,vec2(uv.x,1.-uv.y)).rgb;
        float spec=pow(key,.72);
        metal=art+(.018+.13*spec+.04*strip+.012*fill)*mix(tint,vec3(1.),.4);
    }
    rgb=vec4(metal,1.);
}
"""


def slab(w,h,d,r,b):
    # Rings around the contour. Smooth quarter-circle cross section on both lips.
    rings=[]
    for side in (1,-1):
        for j in (range(6) if side==1 else range(5,-1,-1)):
            a=j*pi/10
            radius=r-b*(1-sin(a))
            z=side*(d/2-b*(1-cos(a)))
            ring=[]
            for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(13):
                    theta=(i+k/12)*pi/2
                    x,y=cos(theta),sin(theta)
                    ring.append(((sx*(w/2-r)+x*radius)/w,(sy*(h/2-r)+y*radius)/h,z/d,
                                 sin(a)*x,sin(a)*y,side*cos(a)))
            rings.append(ring)
    vertices=[]
    for i in range(len(ring)):
        j=(i+1)%len(ring)
        for sign,face in ((1,rings[0]),(-1,rings[-1])):
            vertices.extend(((0,0,sign*.5,0,0,sign),face[i],face[j]))
        for f,g in zip(rings,rings[1:]):
            vertices.extend((f[i],f[j],g[i],g[i],f[j],g[j]))
    return np.asarray(vertices,dtype='f4')


def rotation(pitch,yaw,roll):
    a,b,c=map(radians,(pitch,yaw,roll))
    return (np.array([[cos(c),-sin(c),0],[sin(c),cos(c),0],[0,0,1]]) @
            np.array([[cos(b),0,sin(b)],[0,1,0],[-sin(b),0,cos(b)]]) @
            np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]]))


class Stage:
    def __init__(self,w,h):
        self.ctx=ctx=gl.create_context(standalone=True,**({'backend':'egl'} if sys.platform.startswith('linux') else {}))
        self.program=ctx.program(vertex_shader=VERTEX,fragment_shader=FRAG)
        self.frame=ctx.simple_framebuffer((w,h),components=4)
        self.frame.use()
        ctx.enable(gl.DEPTH_TEST)
        self.meshes={}
        for name,params in [('bullion',(410,730,85,32,16)),('ticket',(860,440,28,42,6)),('screen',(738,1040,42,54,8)),
                            ('bar',(54,240,52,5,3)),('badge',(480,480,54,90,10))]:
            self.meshes[name]=ctx.vertex_array(self.program,[(ctx.buffer(slab(*params)),'3f 3f','xyz','normal')])
        self.maps={}
        self.w,self.h=w,h

    def texture(self,key,art):
        if key in self.maps:
            tex=self.maps[key]
            tex.write(art.tobytes())
        else:
            tex=self.ctx.texture(art.size,3,art.tobytes())
            tex.repeat_x=tex.repeat_y=False
            self.maps[key]=tex
        tex.build_mipmaps()
        tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)

    def draw(self,shape,art,x,y,z,w,h,d,angles,sweep,tint=(1,.72,.32)):
        p=self.program
        p['turn'].write(rotation(*angles).T.astype('f4').tobytes())
        p['center'].value=(x-540,960-y,z)
        p['size'].value=(w,h)
        p['thick'].value=d
        p['sweep'].value=sweep
        p['tint'].value=tint
        p['material'].value=2. if art=='gold' else float(art is not None)
        if art is not None:
            self.maps[art].use()
        self.meshes[shape].render()

    def read(self):
        return np.frombuffer(self.frame.read(components=4),np.uint8).reshape(self.h,self.w,4)[::-1]
