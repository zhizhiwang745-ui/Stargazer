"""Blender 4.5 LTS. Single-take master for Twinkle Duet V8.
Run: blender -b -t 8 -P bridge/orbit_run.py
Builds the long take in Stargazer.blend. The resulting scene is self-contained.
"""
import bpy, sys, math, os, random, time
from math import pi,cos,sin,exp,sqrt,radians,atan2
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion, Euler
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
ROOT=Path(__file__).resolve().parent
scene=bpy.context.scene
scene.name='01  /  Periapsis'
r=scene.render
r.engine='CYCLES'
r.resolution_x=1280; r.resolution_y=720; r.resolution_percentage=100
r.fps=30
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.compression=15
r.film_transparent=False
r.use_persistent_data=True
r.filepath='//frames/p'
r.use_file_extension=True
scene.view_settings.view_transform='Standard'
scene.cycles.samples=16
scene.cycles.use_denoising=False
scene.cycles.use_adaptive_sampling=False
scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
scene.cycles.filter_width=1.32
scene.cycles.max_bounces=0
scene.cycles.use_animated_seed=False
scene.frame_start=1;scene.frame_end=240
scene.world=bpy.data.worlds.new('Indigo space')
scene.world.color=(.008,.004,.05)
rng=random.Random(8013)
R=rng.uniform
V=Vector
tau=pi*2
def P(x,y,d):
 return V(((x-640)*d/960,d,(360-y)*d/960))
def group(s):
 global layer
 layer=bpy.data.collections.new(s)
 scene.collection.children.link(layer)
def put(name,data=None,pos=(0,0,0),parent=None):
 a=bpy.data.objects.new(name,data)
 layer.objects.link(a)
 if parent:a.parent=parent
 a.location=pos
 return a
def key(a,f,*names):
 for k in names:a.keyframe_insert(k,frame=f)
def srgb(h):
 if type(h)!=str:return h
 return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def linear(h):return tuple((c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4) for c in srgb(h))+(1.,)
def node(g,t,x,y):
 n=g.nodes.new('ShaderNode'+t);n.location=(x,y);return n
def shader(name,c):
 m=bpy.data.materials.new(name)
 m.diffuse_color=linear(c);m.use_nodes=True
 g=m.node_tree;g.nodes.clear()
 e=node(g,'Emission',680,20)
 e.inputs[0].default_value=linear(c)
 o=node(g,'OutputMaterial',875,20)
 g.links.new(e.outputs[0],o.inputs[0])
 m.cycles.emission_sampling='NONE'
 return m,g,e
palette={}
def ink(c):
 if type(c)!=str:return c
 if c not in palette:palette[c]=shader('Ink / '+c,c)[0]
 return palette[c]
def mesh(name,verts,faces,mat=None,parent=None,uv=None,smooth=False):
 b=bpy.data.meshes.new(name);b.from_pydata(verts,[],faces);b.update()
 if mat:b.materials.append(ink(mat))
 if smooth:
  for q in b.polygons:q.use_smooth=True
 if uv is not None:
  lay=b.uv_layers.new(name='Paint')
  for loop in b.loops:lay.data[loop.index].uv=uv[loop.vertex_index]
 return put(name,b,parent=parent)
def texture(name,A):
 h,w=A.shape[:2]
 im=bpy.data.images.new(name,w,h,alpha=False,float_buffer=False)
 im.colorspace_settings.name='sRGB'
 rgba=np.ones((h,w,4),np.float32)
 rgba[:,:,:3]=np.clip(A[::-1],0,1)
 im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
 return im
def texmat(name,img):
 m,g,e=shader(name,'8a76ba')
 n=node(g,'TexImage',-420,20);n.image=img
 g.links.new(n.outputs[0],e.inputs[0])
 return m
def sphere(name,pos,s,mat,parent=None,seg=36,rows=20):
 pts=[];faces=[];uv=[]
 for i in range(rows+1):
  q=pi*(i/rows-.5)
  for j in range(seg+1):
   a=j*tau/seg
   pts.append((cos(q)*sin(a),-cos(q)*cos(a),sin(q)));uv.append((j/seg,i/rows))
   k=i*(seg+1)+j
   if i*j:faces.append((k-seg-2,k-seg-1,k,k-1))
 a=mesh(name,pts,faces,mat,parent,uv,True)
 a.scale=s if isinstance(s,(list,tuple)) else (s,s,s);a.location=pos
 return a
def stroke(name,points,w,color,parent=None,cycle=False):
 cu=bpy.data.curves.new(name,'CURVE')
 cu.dimensions='3D';cu.bevel_depth=w;cu.bevel_resolution=2;cu.use_fill_caps=True
 sp=cu.splines.new("POLY");sp.points.add(len(points)-1);sp.use_cyclic_u=cycle
 for i,p in enumerate(points):sp.points[i].co=(*p,1.)
 cu.materials.append(ink(color));return put(name,cu,parent=parent)
def stamp(name,pos,s,col,parent=None,n=4,core=.22):
 x,y,z=pos
 pts=[(s*cos(k*pi/n)*(core if k%2 else 1),0,s*sin(k*pi/n)*(core if k%2 else 1)) for k in range(n*2)]
 obj=mesh(name,pts,[list(range(2*n))],col,parent)
 obj.location=pos;return obj
def ramp(g,inp,stops,x=0,y=120,style='LINEAR'):
 n=node(g,'ValToRGB',x,y);v=n.color_ramp
 v.interpolation=style
 v.elements.remove(v.elements[-1])
 for i,(t,c) in enumerate(stops):
  k=v.elements.new(t) if i else v.elements[0];k.position=t;k.color=linear(c)
 g.links.new(inp,n.inputs[0]);return n.outputs[0]
def dp(g,s,d,x,y):
 n=node(g,'VectorMath',x,y);n.operation='DOT_PRODUCT'
 g.links.new(s,n.inputs[0])
 if isinstance(d,tuple):n.inputs[1].default_value=d
 else:g.links.new(d,n.inputs[1])
 return n.outputs[1]
def toon(name,colors,edge='211b47',shine='fff4cb',size=.17,paint=None,light=(-.61,-.30,.733)):
 m,g,e=shader(name,colors[-2])
 geo=node(g,'NewGeometry',-940,300)
 n=geo.outputs['Normal']
 incoming=geo.outputs['Incoming']
 v=dp(g,n,light,-705,325)
 v2=dp(g,n,incoming,-705,-95)
 stops=[(0,colors[0]),(.092,colors[0]),(.102,colors[1]),(.325,colors[1]),(.34,colors[2]),(.79,colors[2]),(.80,colors[3]),(1,colors[3])]
 lightmap=ramp(g,v,stops,-410,420)
 color=lightmap
 if paint:
  tex=node(g,'TexImage',-415,95);tex.image=paint
  mul=node(g,'MixRGB',-96,365);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=.91
  g.links.new(tex.outputs[0],mul.inputs[1]);g.links.new(lightmap,mul.inputs[2]);color=mul.outputs[0]
 rim=ramp(g,v2,[(0,'ffffff'),(size,'ffffff'),(size+.022,'111111'),(size+.028,'000000')],-405,-220)
 outline=ramp(g,v2,[(0,edge),(size*.58,edge),(size*.64,shine),(size,shine)],-100,-220)
 mix=node(g,'MixRGB',305,40)
 g.links.new(rim,mix.inputs[0]);g.links.new(color,mix.inputs[1]);g.links.new(outline,mix.inputs[2]);g.links.new(mix.outputs[0],e.inputs[0])
 return m
# The optical centre travels on a shallow, banked follow shot.
group('01   Camera  /  eight seconds')
data=bpy.data.cameras.new('36mm gate');data.lens=27;data.clip_end=600
cam=put('Orbit camera',data);scene.camera=cam
def camera(t):
 p=t/8
 x=1.0+2.6*sin(.77*t-1.49)
 z=.45*sin(.94*t+.12)
 y=-2.85+5.7*(.5-.5*cos(pi*p))
 a=radians(3.05)*sin(.76*t-1.62)
 bank=radians(1.6)*sin(.96*t-1)
 pitch=radians(.98)*cos(1.1*t)
 q=Euler((pi/2+pitch,bank,-a),'XYZ').to_quaternion()
 return V((x,y,z)),q
cam.rotation_mode='QUATERNION'
for f in range(1,242,3):
 cam.location,cam.rotation_quaternion=camera((f-1)/30)
 key(cam,f,'location','rotation_quaternion')
for frame,name in [(1,'Rise'),(55,'Eclipse'),(87,'First light'),(127,'Bank'),(181,'Close pass'),(226,'Departure')]:
 scene.timeline_markers.new(name,frame=frame)
def mix(a,b,x):
 return a+(b-a)*x
def col(h):return np.array(srgb(h),np.float32)
def smooth(a,b,x):
 v=np.clip((x-a)/(b-a),0.,1.)
 return v*v*(3-2*v)
def fbm(h,w,scale,seed,octaves=5):
 gen=np.random.default_rng(seed)
 Y=np.arange(h,dtype=np.float32)[:,None]
 X=np.arange(w,dtype=np.float32)[None,:]
 Z=np.zeros((h,w),dtype=np.float32)
 for i in range(octaves):
  y=Y/scale;x=X/scale
  j=y.astype(int);k=x.astype(int);y=smooth(0,1,y-j);x=smooth(0,1,x-k)
  grid=gen.uniform(-1,1,(int(h/scale)+2,int(w/scale)+2)).astype(np.float32)
  Z+=mix(mix(grid[j,k],grid[j,k+1],x),mix(grid[j+1,k],grid[j+1,k+1],x),y)*(.54**i)
  scale*=.5
 return Z
# A self-contained celestial cyclorama with brushlike ribbons, two dust clouds and pin lights.
group('02   Indigo dust  /  sky vault')
def night_map():
 h,w=1188,2112;Y,X=np.mgrid[0:h,0:w].astype(np.float32)
 x=X*1600/w-160;y=Y*900/h-90
 v=fbm(h,w,202,512)
 pos=y+31*v+27*np.sin(x*.004)+.036*(x-630)
 pts=[(-100,'111540'),(12,'211e59'),(135,'2e337c'),(265,'5b50a0'),(378,'a26eb4'),(485,'f493b3'),(565,'ffc590'),(830,'f59ba4')]
 rgb=np.stack([np.interp(pos,[p[0] for p in pts],[srgb(p[1])[i] for p in pts]) for i in range(3)],axis=-1).astype(np.float32)
 dust=y-214+.275*(x-600)+53*np.sin(x*.005-1.1)+58*v
 intensity=np.exp(-(dust/87)**2)
 rgb+=(.1*intensity*(1+.45*v))[...,None]*col('b080ff')
 rgb+=(.06*(.8+v)*np.exp(-((y-115+65*np.sin(x*.004))/95)**2))[...,None]*col('4bf5ff')
 rgb+=(.12*np.exp(-(((x-645)/292)**2+((y-174)/179)**2)))[...,None]*col('ffa5c5')
 for j in range(3):
  q=(y-270+j*22+.37*(x-590)+62*np.sin(x*.006+.47*j)+20*v)
  band=np.exp(-(q/(26.+j*8))**2)*smooth(-2,1,q)*smooth(.60,-.23,v)
  rgb+=(band*.065)[...,None]*col(('89deff','fda0e8','919eff')[j])
 gen=np.random.default_rng(713)
 for n in range(2900):
  a,b=gen.integers(4,w-5),gen.integers(4,h-5)
  v=gen.random()**2*.6+.12
  if n<1750 and intensity[b,a]<gen.random():continue
  sz=gen.uniform(.35,1.18)
  yy,xx=np.ogrid[-4:5,-4:5]; mask=np.exp(-(yy*yy+xx*xx)/sz**2)
  rgb[b-4:b+5,a-4:a+5,:]+=(mask*v)[...,None]*col(['9cdcff','ffe1ba','dadfff'][n%3])
 return texture('Dusk   /   nebula',rgb)
def card(name,rect,d,mat):
 x,y,X,Y=rect
 return mesh(name,[P(x,Y,d),P(X,Y,d),P(X,y,d),P(x,y,d)],[(0,1,2,3)],mat,uv=[(0,0),(1,0),(1,1),(0,1)])
card('Milky way',(-160,-90,1440,810),230,texmat('Milky way',night_map()))
for j in range(128):
 x=R(-105,1385);y=R(-35,562);d=R(87,157)
 size=(R(2,5) if j>26 else R(4.8,10.4))*d/960
 c=rng.choice(['fff1b4','ffe9ca','93d8ff','f7bcdf','d8faff','fff4f1'])
 a=stamp('Scintillation',P(x,y,d),size,c)
 phi=R(0,2*pi)
 for f in range(1,248,6):
  v=.44+.76*(.5+.5*sin(j*.32+phi+f*.088))**3
  a.scale=(v*.8,v,v*1.22)
  key(a,f,'scale')
group('03   Marzipan   /   gas giant and rings')
def surface_map():
 h,w=1024,2048
 j,i=np.mgrid[:h,:w].astype('f')
 x=i/w*2*pi;y=j/h
 a=y+.009*np.sin(x*7+y*25)+.004*np.sin(x*19-y*70)+.0013*np.sin(x*43+48*y)
 pos=(a*1024)%1024
 wide=[(0,'fff4c7'),(150,'ffdb8d'),(180,'f9879a'),(235,'ffbb85'),(350,'ffd09a'),(480,'ff9985'),(570,'ec6d92'),(760,'c47aa8'),(900,'ffc495'),(1024,'fff2bc')]
 A=np.stack([np.interp(pos,[p[0] for p in wide],[srgb(p[1])[l] for p in wide]) for l in range(3)],axis=-1).astype(np.float32)
 for q,r,c,v in [(148,23,'ffeebb',.84),(182,5,'ffedbf',1),(247,10,'fff0bb',.7),(266,3,'fff2aa',.85),(302,22,'ffeac2',1),(328,11,'fff3bf',.7),(340,12,'ffb986',1),(410,19,'fff0bf',.82),(469,41,'ffcf91',1),(503,6,'ffb49a',1),(537,18,'ffe0a6',.82),(581,45,'ffa58e',.92),(720,16,'f6af91',1),(782,35,'ffb58b',1),(844,6,'ffefd4',1)]:
  A=mix(A,col(c),(smooth(q-r,q-r+1,pos)*smooth(q+r,q+r-1,pos)*v)[...,None])
 # Layered ribbons and oval storms wrapped around the sphere.
 gen=random.Random(533)
 for z in range(172):
  X=gen.randrange(0,w);Y=gen.randrange(142,890)
  W=gen.randrange(14,102);H=gen.randrange(2,10)
  if z==0:X=112;Y=525;W=101;H=29
  clip=(slice(max(Y-70,0),min(Y+70,h)),slice(max(X-W,0),min(w,X+W)))
  rad=((i[clip]-X)/W)**2+((pos[clip]-Y)/H)**2
  for s in range(3 if z%7==0 else 1):
   co=col(('fff6ce','ea657d','ffb588','ffdfa8')[(s+z)%4])
   A[clip]=mix(A[clip],co,((rad<(1.-s*.4))*(.72 if z%7==0 else .47))[...,None])
 return texture('Marzipan   /   painted winds',A)
def annulus(name,parent,ri,ro,color,start=0,end=tau,N=248,h=0):
 v=[];faces=[]
 for j in range(N+1):
  a=start+(end-start)*j/N
  for r0 in (ri,ro):v.append((cos(a)*r0,sin(a)*r0,h))
  if j:
   k=j*2;faces.append((k-2,k-1,k+1,k))
 return mesh(name,v,faces,color,parent)
planet=put('Marzipan  /  axis',None,P(642,225,48))
planet.rotation_euler=(radians(24),radians(-16),0)
rad=8.35
peach=toon('Marzipan   /   day and night',['8d83e4','c183c0','ffe3d0','ffffef'],'302659','ffe7bb',.215,surface_map(),(-.565,-.506,.651))
globe=sphere('Layered sphere',(0,0,0),rad,peach,planet,192,96)
for f,ang in [(1,-.43),(241,.65)]:
 globe.rotation_euler[2]=ang;key(globe,f,'rotation_euler')
rings=put('Ice belts',None,parent=planet)
for ri,ro,c in [
 (1.155,1.163,'f6a9b3'),(1.23,1.255,'514079'),(1.256,1.31,'db83bb'),
 (1.31,1.42,'ffba99'),(1.42,1.445,'fffabf'),(1.445,1.466,'483373'),
 (1.51,1.534,'583979'),(1.534,1.55,'fff3bb'),(1.55,1.706,'ffcd8e'),
 (1.706,1.74,'ffeab3'),(1.74,1.803,'fa9082'),(1.804,1.835,'bc6c9c'),
 (1.835,1.85,'49356c'),(1.868,1.898,'fba8c0'),(1.922,1.95,'ffecb2'),(2.06,2.073,'fbb8c9')]:
 annulus('Silk ring',rings,rad*ri,rad*ro,c)
for ri,ro,color in [(1.256,1.442,'b276a9'),(1.534,1.705,'bc83b1'),(1.705,1.835,'775c9e'),(1.881,1.897,'ae84c7')]:
 annulus('Shadow cast',rings,rad*ri,rad*ro,color,-.48,.25,34,.029)
for n in range(42):
 a=R(-pi,pi);b=R(.018,.21);v=R(1.53,1.79)
 annulus('Threads',rings,rad*v,rad*(v+R(.005,.019)),rng.choice(['ffeed1','fff5ca','ffae93']),a,a+b,9,.018)
for q in range(19):
 u=put('Orbiting chips',None,parent=planet)
 a=R(0,tau);b=R(1.8,4.8)
 radius=rad*R(1.9,2.14)
 ob=sphere('Ice crystal',(radius,0,R(-.23,.17)),R(.05,.19),rng.choice(['fffae2','ffc480','fff2b2','bdcafa']),u,12,6)
 for f,ang in [(1,a),(241,a+b)]:
  u.rotation_euler[2]=ang;key(u,f,'rotation_euler')
# Minor moons with curved crater patches and lit lips.
group('04   Satellites  /  craters')
moon1=toon('Blueberry moon',['39316f','55498f','7289d7','9fe6f7'],'272856','c1f4ff',.245,light=(.78,-.1,.62))
moon2=toon('Rose moon',['70447f','b4679f','f894ae','ffccb8'],'4a3678','fff6bb',.25)
def crater(p,normal,rr,a,b):
 n=V(normal).normalized();u=n.cross(V((0,0,1))).normalized();v=n.cross(u)
 for phase,col in [(0,a),(.14,b)]:
  rad=rr*(1-.13*(phase>0))
  points=[];faces=[]
  for k in range(7):
   for i in range(32):
    g=i*tau/32
    shift=rad*k/6
    points.append((n+u*(shift*cos(g)+rr*.07*(phase>0))+v*(shift*sin(g)-phase*rr)).normalized()*(1.003+phase*.025))
    if k:
     A,B=(k-1)*32+i,(k-1)*32+(i+1)%32
     faces.append((A,B,B+32,A+32))
  mesh('Crater lip',points,faces,col,p)
def moon(x,y,d,radius,mat,orient):
 p=put('Satellite',None,P(x,y,d));p.scale=[radius*d/960]*3
 sphere('Moon',(0,0,0),1,mat,p,60,40)
 for n,rad in [((-.42,-.76,.53),.17),((.05,-1,.25),.073),((.51,-1,-.43),.30),((.64,-.61,.29),.128),((-.6,-1,-.46),.19),((.06,-1,-.71),.073)]:
  crater(p,n,rad,*(['8781cb','554883'] if mat==moon1 else ['efa3c1','ad5993']))
 for f in [1,241]:
  p.rotation_euler[2]=orient+(f-121)*.0027;key(p,f,'rotation_euler')
 return p
blue_sphere=moon(218,252,30,54,moon1,.15)
moon(1051,100,71,37,moon2,-.47)
moon(902,345,53,16,moon1,-.35)
# Streaks seen beyond the moons.
group('05   Meteor shower')
for j,(beat,x,y,w) in enumerate([(.43,885,30,99),(1.58,1170,154,133),(1.85,1270,170,92),(3.1,330,175,115),(3.28,230,100,73),(4.6,791,5,85),(6.54,1128,210,172),(6.88,1035,185,104),(7.21,535,32,112)]):
 d=77+j
 a=put('Meteor',None)
 size=d/960.
 for k,(length,weight,col0) in enumerate([(w,1.62,'80b6ee'),(.63*w,.85,'fff8da')]):
  mesh('Meteor tail',[(0,-.008*k,weight*size),(length*size,-.008*k,length*size*.39),(0,-.008*k,-weight*size)],[(0,1,2)],col0,a)
 star=stamp('Meteor',(0,-.03,0),5.3*size,'fffacb',a)
 for u,g in [(0,0),(.12,1),(.48,1),(.76,0)]:
  a.location=P(x-389*u,y+152*u,d);a.scale=[g]*3;key(a,1+round(30*(beat+u)),'location','scale')
# Multiple overlapping banks of scalloped clouds at different distances.
group('06   Sea of clouds  /  five planes')
def bank(j,depth,base,pal,off,amp):
 bumps=[]
 x=-692
 while x<1950:
  radius=R(34,135)
  y=base+R(-27,52)+amp*sin(x*.005+off)-abs(x-640)*.075
  bumps.append((x,y,radius))
  for k in range(6):
   a=pi*(k+.2)/6
   bumps.append((x+radius*.85*cos(a),y-radius*.85*sin(a),radius*R(.21,.52)))
  x+=radius*R(.85,1.5)
 def outline(x,s,dx):
  lowest=base+180
  for a,b,r in bumps:
   q=x-a-dx
   if abs(q)<r*s:
    lowest=min(lowest,b-sqrt((r*s)**2-q*q)*.78)
  return lowest
 for i,(shift,sc,offset) in enumerate([(0,1,0),(4,.993,-3),(20,.944,-18),(50,.925,20)]):
  pts=[];f=[]
  for k,x in enumerate(range(-560,1842,2)):
   y=outline(x,sc,offset)+shift
   pts.extend([P(x,y,depth-i*.056),P(x,1200,depth-i*.056)])
   m=k*2
   if k:f.append((m-2,m-1,m+1,m))
  obj=mesh('Cloud bank '+str(j)+'   /   '+str(i),pts,f,pal[i])
  for t in [0,8]:
   obj.location=(depth/960*(-t*(4+j*2)),0,0);key(obj,1+t*30,'location')
 for i in range(13):
  x=R(-120,1400);y=R(base-146,base-81)
  rad=R(16,89)
  sphere('Lit thread',P(x,y,depth+.082),(rad*depth/960,.008,R(.7,2.9)*depth/960),pal[i%2],None,20,8)
bank(0,66,519,['ffdec3','ffb9b4','ed90ab','c37db8'],1,.0+28)
bank(1,42,590,['ffebbf','ffb5b9','df88af','9e68aa'],2.1,38)
bank(2,29,667,['ffbed4','c283c5','965fae','7257a3'],-.3,46)
bank(3,22,753,['ffb9dd','ae8eda','7b71c1','564999'],2.2,43)
bank(4,16,834,['ab9ee9','7366ae','4e4987','343274'],.2,71)
# A handmade open-cockpit star courier. The pilot looks at the audience
# independently from the hull while the ship banks around the planet.
group('07   Clover  /  the courier')
def spline(table,t):
 j=0
 while j<len(table)-2 and table[j+1][0]<t:j+=1
 i0,i1,i2,i3=table[max(j-1,0)],table[j],table[j+1],table[min(j+2,len(table)-1)]
 a,b,c,d=[V(k[1:]) for k in [i0,i1,i2,i3]]
 dt=i2[0]-i1[0];s=(t-i1[0])/dt
 return mix(b,c,s*s*(3-2*s))+(c-a)*(dt/(i2[0]-i0[0]))*(s-1)**2*s+(d-b)*(dt/(i3[0]-i1[0]))*s*s*(s-1)
route=[(-3,-1410,585,81),(-1,-637,479,77),(0,-81,342,72),(.85,255,201,67),(1.62,542,158,63),(2.32,733,190,61),(3.26,989,146,54),(3.86,1108,164,44),(4.48,1115,224,31),(5.2,969,300,21),(5.88,740,359,15.4),(6.41,511,374,13.25),(7.13,196,306,13),(7.95,-176,131,17),(9,-605,-148,21)]
def spacepoint(t):
 x,y,d=spline(route,t)
 pos,q=camera(t)
 return pos+q@V(((x-640)*d/960,(360-y)*d/960,-d))
def flight(t):
 pos=spacepoint(t)
 direction=(spacepoint(t+.028)-spacepoint(t-.028)).normalized()
 # Keep the fuselage legible through the turn.
 yaw=atan2(direction.y,direction.x)
 pitch=math.asin(direction.z)*.62
 bank=radians(5+sin(t*2.56)*6+16*exp(-((t-4.45)/.48)**2)-27*exp(-((t-6.06)/.70)**2))
 rot=Euler((bank,-pitch,yaw),'XYZ').to_quaternion()
 return pos,rot
hull=put('Clover   /   flight rig')
hull.rotation_mode='QUATERNION'
def tint(s,arr,edge='20193c'):
 return toon(s,arr,edge,arr[-1],.279,light=(-.432,-.46,.775))
milk=tint('Porcelain',['9784bc','cbbee1','fff3df','fffdf1'])
frost=tint('Pearl',['6962a4','aab6e4','ddf6ff','fffbe4'])
lilac=tint('Ear shade',['8578b9','c4b1d8','ffecf6','fff5ea'])
cherry=tint('Vermilion',['852859','c63868','fc5277','ff9786'])
gold=tint('Mango',['ab4350','e47d49','ffc459','fff6b1'])
blue=tint('Pool blue',['392e6f','2879ab','53d7eb','c5fff6'])
navy=tint('Chrome',['1b173c','3b335d','516295','8a90c3'])
D='211837';S='fff6d1'
def oval(name,at,sc,m,root=hull,rot=None,seg=40):
 a=sphere(name,at,sc,m,root,seg,24)
 if rot:a.rotation_euler=rot
 return a
def hoop(name,pos,axis,rx,ry,w,c,p):
 pts=[]
 for j in range(64):
  b=tau*j/64
  q=(0,rx*cos(b),ry*sin(b)) if axis==0 else ((rx*cos(b),0,ry*sin(b)) if axis==1 else (rx*cos(b),ry*sin(b),0))
  pts.append(V(pos)+V(q))
 return stroke(name,pts,w,c,p,True)
def panel(name,points,thick,mat,root=hull,bevel=.044):
 # Wings with a bevel catching light on the leading edge.
 n=len(points)
 verts=[V(p)+V(thick)*s for s in [-.5,.5] for p in points]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 for i in range(n):faces.append((i,(i+1)%n,(i+1)%n+n,n+i))
 a=mesh(name,verts,faces,mat,root)
 b=a.modifiers.new('Round hem','BEVEL');b.width=bevel;b.segments=3
 return a
oval('Ship  /  lower hull',(.02,0,0),(1.58,.817,.699),milk,seg=64)
oval('Sapphire belly',(-.13,0,-.212),(1.415,.766,.545),blue)
oval('Wide cockpit seal',(.01,0,.532),(.908,.67,.237),navy)
oval('Aqua collar',(.04,0,.57),(.892,.678,.235),blue)
oval('Seat',(.02,0,.669),(.77,.577,.169),D)
hoop('Cockpit seam',(.035,0,.679),2,.79,.572,.033,'d8fcff',hull)
# Stripes wrap completely around the curved fuselage.
for x0,wid,c in [(1.04,.033,D),(1.09,.051,cherry),(1.184,.030,gold),(-.927,.032,D),(-.99,.066,cherry),(-1.10,.035,gold)]:
 sc=math.sqrt(1-((x0-.02)/1.58)**2)
 hoop('Paint stripe',(x0,0,0),0,sc*.818,sc*.701,wid,c,hull)
oval('Jet socket',(-1.38,0,-.04),(.35,.484,.472),navy)
hoop('Nozzle band',(-1.533,0,-.04),0,.391,.38,.068,gold,hull)
oval('Lamp',(1.48,0,0),(.159,.30,.273),cherry)
oval('Lamp gleam',(1.594,-.017,.056),(.055,.121,.116),S)
panel('Tail fin',[(-1.28,0,.18),(-.72,0,.37),(-1.42,0,1.10),(-1.92,0,1.14),(-1.97,0,1.04)],(0,.147,0),cherry)
for side in (-1,1):
 wing=panel('Swept wing',[(-.12,.58*side,-.18),(-1.04,1.789*side,-.232),(-1.66,1.73*side,-.19),(-.91,.453*side,-.12)],(0,0,.117),cherry)
 oval('Wing cap',(-1.26,1.60*side,-.19),(.56,.134,.167),gold)
 oval('Wing light',(-.91,1.63*side,-.18),(.204,.119,.115),milk)
 oval('Tail marker',(-1.589,side*.093,.898),(.143,.036,.142),milk)
 oval('Side panel',(.105,.744*side,.0),(.46,.127,.40),D)
 oval('Blue enamel',(.105,.775*side,.0),(.427,.117,.367),blue)
 for k in range(2):
  a=stamp('Gold wing star',(.08,(.897+.009*k)*side,.006),.308-.054*k,[D,'ffe379'][k],hull,5,.56);a.rotation_euler[1]=-pi/2
 for k in range(2):
  oval('Rivet',(.647+k*.162,.738*side-k*.044,.092),(.047,.044,.047),D,seg=16)
for k,(x,s,m) in enumerate([(-2.14,.36,'48ccee'),(-2.32,.257,'cefeff'),(-2.51,.18,'fffabe')]):
 a=oval('Ion pulse',(x,0,-.04),(.782,s,s),m)
 for f in range(0,245,4):
  pulse=.9+.11*cos(f*pi/10)+.105*sin(f*.82)
  a.scale.x=.788*pulse
  key(a,f,'scale')
group('08   Pilot  /  marshmallow rabbit')
pilot=put('Bunny pilot',None,(.01,0,.72),hull)
head=oval('Mochi',(0,0,.469),(.655,.545,.57),milk,pilot,seg=56)
ears=[];eyes=[]
for hand in (-1,1):
 e=put('Ear pivot',None,(hand*.292,.028,.849),pilot);ears.append(e)
 oval('Ear',(0,0,.317),(.185,.147,.486),lilac,e)
 oval('Velvet',(0,-.119,.344),(.096,.034,.356),'f594aa',e)
 oval('Headset',(hand*.629,.01,.435),(.148,.251,.263),navy,pilot)
 oval('Headset',(hand*.686,.007,.454),(.127,.234,.223),blue,pilot)
 oval('Pad',(hand*.614,-.143,.511),(.098,.081,.09),gold,pilot)
 oval('Blush',(hand*.385,-.426,.371),(.115,.049,.055),'fa94a8',pilot,(0,0,.5*hand))
 eye=put('Blink',None,(hand*.248,-.507,.495),pilot)
 oval('Eye',(0,0,0),(.056,.035,.103),D,eye,seg=24)
 oval('Catchlight',(-.012,-.035,.047),(.018,.009,.024),'fffced',eye,seg=16)
 eyes.append(eye)
 paw=oval('Paw',(hand*.358,-.485,.04),(.156,.149,.147),milk,pilot)
 for f in range(0,245,4):
  paw.location.z=.04+(.17+.133*sin(f*.53))*(hand==1)*exp(-((f-185)/16.)**2)
  key(paw,f,'location')
 stroke('Smile',[(hand*k*.004,-.546+.009*(k/26)**2,.437-.037*sin(pi*k/26)-.017*sin(pi*k/52)) for k in range(27)],.014,D,pilot)
oval('Tiny nose',(0,-.548,.447),(.037,.018,.021),'542048',pilot)
# The pilot's head turns to follow the lens. A soft secondary rotation trails the bank.
prev=None;headangle=0
for f in range(1,290,2):
 t=(f-1)/30
 p,q=flight(t)
 if prev and q.dot(prev)<0:q.negate()
 prev=q;hull.location=p;hull.rotation_quaternion=q;key(hull,f,'location','rotation_quaternion')
 aim=q.inverted()@(camera(t)[0]-p)
 headangle+=(atan2(aim.x,-aim.y)-headangle+pi)%tau-pi
 pilot.rotation_euler=(.035*sin(t*4),.073*sin(t*5),headangle)
 pilot.location.z=.715+.043*cos(pi*3*t)
 key(pilot,f,'rotation_euler','location')
 for j,e in enumerate(ears):
  e.rotation_euler=(-.15+.06*sin(t*4),(.18+.08*cos(t*4+j))*(2*j-1)+.137*sin(t*3-.47),0)
  key(e,f,'rotation_euler')
 for eye in eyes:
  eye.scale.z=max(.084,1.-max(exp(-((f-k)/1.55)**2) for k in (21,101,147,197,225)))
  key(eye,f,'scale')
# Draw a navy silhouette at the true depth of each piece.
im,gg,ee=shader('Ink   /   reverse shell','251939')
bb=node(gg,'BsdfTransparent',440,-159)
ff=node(gg,'NewGeometry',173,257)
mm=node(gg,'MixShader',920,0)
gg.links.new(ff.outputs['Backfacing'],mm.inputs[0])
gg.links.new(bb.outputs[0],mm.inputs[1]);gg.links.new(ee.outputs[0],mm.inputs[2])
oo=next(z for z in gg.nodes if z.type=='OUTPUT_MATERIAL')
oo.location=(1150,0);gg.links.new(mm.outputs[0],oo.inputs[0])
scene.cycles.transparent_max_bounces=20
for a in list(bpy.data.objects):
 if not a.type=='MESH' or not a.users_collection or not a.users_collection[0].name.startswith(('07','08')):continue
 if min(a.scale)<.064 or len(a.data.vertices)<100 or a.name.startswith('Ion pulse'):continue
 thick=.025 if a.name.startswith(('Ship','Sapphire','Mochi','Wing cap','Ear.','Ear','Headset','Lamp','Paw','Wide','Jet')) else .013
 hullobj=put('Inks - '+a.name,a.data.copy(),parent=a)
 hullobj.data.materials[0]=im
 hullobj.display_type='WIRE'
 hullobj.scale=tuple(1.+thick/v for v in a.scale)
# The trail follows the actual route in world space. Shape keys store its
# changing cross-section so the scene remains editable with no Python handlers.
group('09   Twin comet ribbons')
def exhaust(t):
 pos,q=flight(t)
 return pos+q@V((-1.739,0,-.04))
def trailshape(t,sign,width,duration,bias):
 v=[]
 for i in range(57):
  u=i/56;T=t-u*duration
  p=exhaust(T)
  tangent=(exhaust(T+.002)-exhaust(T-.002)).normalized()
  z=V((0,0,1))
  top=(z-z.dot(tangent)*tangent).normalized()
  p+=top*(sign*(.05+.54*sin(u*1.38))+.051*sin(14*u+6*t)*u)
  p+=V((0,bias,0))
  w=width*(1-u**1.53)*(.78+.18*sin(12*u-5*t))
  v.extend([p+top*w,p-top*w])
 return v
for v,w,d,off,c in [(0,.265,1.04,.00,'4ce6fb'),(0,.102,.79,-.046,'fff8d0'),(1,.099,1.197,.016,'ff8fa7'),(-1,.087,1.29,.02,'93a2fb')]:
 face=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(56)]
 ob=mesh('Ribbon '+c,trailshape(0,v,w,d,off),face,c)
 ob.shape_key_add(name='Basis')
 for f in range(1,290,4):
  kb=ob.shape_key_add(name='Wake %03d'%f,from_mix=False)
  values=trailshape((f-1)/30,v,w,d,off)
  for n,val in enumerate(values):kb.data[n].co=val
  for a,b in [(f-4,0.),(f,1.),(f+4,0.)]:
   kb.value=b;kb.keyframe_insert('value',frame=a)
 for curve in ob.data.shape_keys.animation_data.action.fcurves:
  for pt in curve.keyframe_points:pt.interpolation='LINEAR'
for j in range(123):
 t=R(-.4,7.88);duration=R(.44,1.16)
 p=exhaust(t);rand=V((R(-.7,.7),R(-.66,.66),R(-1.65,1.65)))
 a=stamp('Candy sparks',p,R(.026,.133),rng.choice(['ffefac','ff99c6','98e6ff','fffdea']))
 for k,s in [(0,0),(.28,1.0),(.67,.67),(1,0)]:
  a.location=p+rand*(.75*k+.32)
  a.scale=(s*.71,s,s)
  key(a,1+round(30*(t+duration*k)),'location','scale')

for obj in bpy.data.objects:
 if obj.animation_data and obj.animation_data.action:
  for curve in obj.animation_data.action.fcurves:
   for pt in curve.keyframe_points:
    pt.interpolation='LINEAR'

# Place all three spaces on the same 60 Hz timeline, with one optical axis.
def adjust(actions,rate,shift):
 for action in actions:
  for fc in action.fcurves:
   pts=fc.keyframe_points
   for attr in ('co','handle_left','handle_right'):
    a=np.empty(len(pts)*2,'f')
    pts.foreach_get(attr,a);a[::2]=a[::2]*rate+shift
    pts.foreach_set(attr,a)
   fc.update()
adjust(bpy.data.actions,2,-1)
for m in scene.timeline_markers:m.frame=2*m.frame-1
r.fps=60
scene.name='Stargazer   /   Long take'
scene.frame_end=1760
r.filepath='//frames/p'
scene.cycles.transparent_max_bounces=28
scene.cycles.transparent_min_bounces=16
scene.cycles.samples=12
keys=set(bpy.data.actions)
objs=list(scene.objects)
scene.frame_set(481)
P0,Q0=camera(8.)
blue=blue_sphere
start=Q0.inverted()@(blue.location-P0)
M0=blue.rotation_euler.copy()
with bpy.data.libraries.load(str(ROOT.parent/'source'/'Crossing.blend'),link=False) as (data_from,data_to):
 data_to.scenes=data_from.scenes[:1]
src=data_to.scenes[0]
src.frame_set(1)
P1=src.camera.location.copy();Q1=src.camera.rotation_quaternion.copy()
rig=src.camera
bodies=list(src.objects)
for c in src.collection.children:scene.collection.children.link(c)
for m in src.timeline_markers:scene.timeline_markers.new(m.name,frame=m.frame+640)
adjust(set(bpy.data.actions)-keys,1,640)
# Keep the camera-relative light bloom layers on the master camera.
for ob in bodies:
 if ob.parent==rig:ob.parent=cam
 if ob.type in ('MESH','CURVE'):
  old=ob.hide_render
  if ob.animation_data and ob.animation_data.action:
   hc=ob.animation_data.action.fcurves.find("hide_render")
   if hc:old=bool(hc.evaluate(641))
  ob.hide_render=True;key(ob,560,'hide_render')
  ob.hide_render=old;key(ob,561,'hide_render')
# Transfer camera keys, preserving the exact evaluations on the way through.
act=rig.animation_data.action
co=[act.fcurves.find("location",index=i) for i in range(3)]
qu=[act.fcurves.find("rotation_quaternion",index=i) for i in range(4)]
P1=V([c.evaluate(641) for c in co]);Q1=Quaternion([c.evaluate(641) for c in qu])
for f in range(641,1762):
 cam.location=V([k.evaluate(f) for k in co])
 cam.rotation_quaternion=Quaternion([k.evaluate(f) for k in qu])
 key(cam,f,'location','rotation_quaternion')
bpy.data.scenes.remove(src)
bpy.data.objects.remove(rig,do_unlink=True)
scene.camera=cam
cam.data.clip_start=.025;cam.data.clip_end=1200
for ob in objs:
 if ob.type in ('MESH','CURVE') and ob.parent!=blue:
  ob.hide_render=False;key(ob,560,'hide_render')
  ob.hide_render=True;key(ob,561,'hide_render')
for f,title in [(481,'Wake'),(521,'Slingshot'),(561,'Lunar limb'),(601,'Arrival at Aster')]:
 scene.timeline_markers.new(title,frame=f)
def ease(a,b,t):
 x=min(1.,max(0.,(t-a)/(b-a)))
 return x*x*(3-2*x)
def view(t):
 s=ease(0,1,t)
 pos=P0.lerp(P1,s)+V((-2.5*sin(pi*t)**2,.52*sin(t*tau)*sin(t*pi),.43*sin(t*pi)**2))
 q=Q0.slerp(Q1,s)
 tilt=radians(9)*sin(pi*t)**2*cos(4.3*t-.28)
 q=q@Quaternion((0,0,1),tilt)@Quaternion((0,1,0),-.085*sin(2*pi*t)*sin(pi*t))@Quaternion((1,0,0),.034*sin(pi*t)**2)
 return pos,q
# Pass by the actual satellite from shot one. The near side of the moon is
# closer than every other mesh and fills the entire frustum during conjunction.
path=[(-.1,start.x/-start.z,start.y/-start.z,math.log(-start.z)),
(0,start.x/-start.z,start.y/-start.z,math.log(-start.z)),
(.18,-.304,.118,math.log(16.)),(.33,-.204,.078,math.log(5.6)),
(.43,-.107,.043,math.log(2.78)),(.50,0,.014,math.log(2.09)),
(.57,.315,-.033,math.log(2.48)),(.69,.836,-.101,math.log(5.91)),
(.83,1.21,-.126,math.log(13.)),(1.,1.54,-.14,math.log(21.))]
crater(blue,(-1.,.38,.39),.205,'9795e5','454180')
crater(blue,(-1.,.29,.10),.086,'9d95da','4d4482')
crater(blue,(-1.,.63,-.18),.16,'8286d0','474483')
for f in range(481,642):
 t=(f-481)/160
 pos,q=view(t)
 cam.location=pos;cam.rotation_quaternion=q
 key(cam,f,'location','rotation_quaternion')
 u,v,L=spline(path,t)
 blue.location=pos+q@(V((u,v,-1.))*exp(L))
 blue.rotation_euler=(M0.x+.37*ease(.12,.83,t),.24*sin(pi*t)**2,M0.z+.216*t+2.54*ease(.12,.9,t))
 key(blue,f,'location','rotation_euler')
for ob in blue.children:
 ob.hide_render=False;key(ob,639,'hide_render')
 ob.hide_render=True;key(ob,640,'hide_render')
group('05B   Lunar passage   /   star wake')
rng.seed(254)
# Very close arcs and flecks preserve optical flow at the lunar limb.
for i in range(158):
 x0=R(-710,1480); y0=R(-126,854);l=R(19,221)
 col=rng.choice(['9ae1ff','ffc8ee','fff3ba','b1bcff'])
 size=R(.43,2.45)
 if i%5==0:a=stamp('Passing star',(0,0,0),R(3,11),col,cam)
 else:a=mesh('Glide',[(0,0,0),(-l*.09,size,0),(-l,0,0),(-l*.09,-size,0)],[(0,1,2,3)],col,cam)
 a.rotation_euler.z=.22*sin(i*.417)-.14
 phase=R(.12,.64);length=R(.21,.42); vel=R(460,1490)
 for f in range(481,642,3):
  t=(f-481)/160
  p=(t-phase)/length
  factor=sin(pi*max(0,min(1,p)))**1.55*ease(.05,.3,t)*(1.-ease(.71,.98,t))
  x=x0+vel*(p-.5)
  y=y0+vel*(p-.5)*sin(a.rotation_euler.z)
  a.location=V((x-640,y-360,-960))*(.21/960)
  a.scale=(factor*.21/960,)*3
  key(a,f,'location','scale')
for ob in [cam,blue,*layer.objects]:
 if ob.animation_data:
  for fc in ob.animation_data.action.fcurves:
   for pt in fc.keyframe_points:pt.interpolation='LINEAR'
scene.frame_set(544)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_perspective='CAMERA'
  area.spaces.active.overlay.show_overlays=False
scene.cycles.device='CPU'
print('MASTER',len(scene.objects),P0,Q0,P1,Q1,start,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Stargazer.blend'),compress=True)
