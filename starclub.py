"""Twinkle Duet / one evening at the hill observatory. Render the animated set, with no actors or HUD.
All distances are in room coordinates, before the live V8 pan.
The same clock drives both play and film. Only the 2D scenery is sampled on twos.
"""
from pathlib import Path
import os, json, struct, math, random
from math import pi,cos,sin,tau,sqrt,exp
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
HERE=Path(__file__).resolve().parent
GAME=HERE/'StarDuet'
WIDTH,HEIGHT=1024,488
def S(a,b,x):
 u=max(0.,min(1.,(x-a)/(b-a)))
 return u*u*(3.-2.*u)
def band(t,a,b,c,d):return S(a,b,t)*S(d,c,t)
# Inclusive of the two transition handles. One clock for the whole night.
RANGES=((0,4496),(6254,8528))
COUNT=sum((b-a)//2 for a,b in RANGES)
def index(i):
 if 0<=i<4495:return i//2
 if 6254<=i<8528:return 2248+(i-6254)//2
 return -1
@lru_cache(maxsize=512)
def C(c):
 return tuple(bytes.fromhex(c)) if isinstance(c,str) else c
def mix(a,b,t):
 return tuple(round(x+(y-x)*t) for x,y in zip(C(a),C(b)))
INK='251a42';NAV='282346';W='fff4d9';Y='ffdb79';M='ff8da5';P='ff7bb5';B='70dcff';A='8ef9ef';V='b291ff'
FX=[B,M,Y,A,V]
def pos(x,y):return round(16*x),round(16*y)
def vec(ps):return np.int32([(round(x*16),round(y*16)) for x,y in ps])
def use(im,x=0,y=0,scale=1,a=0):
 return G(im,x,y,scale,a)
class G:
 def __init__(self,img,x=0,y=0,k=1,a=0):
  self.img=img; self.x=x;self.y=y;self.k=k
  self.c=k*cos(a);self.s=k*sin(a)
 def pt(self,x,y):return (self.x+x*self.c-y*self.s,self.y+x*self.s+y*self.c)
 def sub(self,x,y,k=1,a=0):return G(self.img,*self.pt(x,y),k*self.k,a+math.atan2(self.s,self.c))
 def pts(self,pp):return vec([self.pt(x,y) for x,y in pp])
 def line(self,pp,c,w=1):
  cv.polylines(self.img,[self.pts(pp)],False,C(c),max(1,round(w*self.k)),cv.LINE_AA,4)
 def poly(self,pp,c,l=0,edge=INK):
  p=self.pts(pp)
  cv.fillPoly(self.img,[p],C(c),cv.LINE_AA,4)
  if l:cv.polylines(self.img,[p],True,C(edge),max(1,round(l*self.k)),cv.LINE_AA,4)
 def oval(self,x,y,a,b,c,l=0,edge=INK,rot=0):
  center=pos(*self.pt(x,y));rr=pos(a*self.k,b*self.k)
  angle=(math.atan2(self.s,self.c)+rot)*180/pi
  cv.ellipse(self.img,center,rr,angle,0,360,C(c),-1,cv.LINE_AA,4)
  if l:cv.ellipse(self.img,center,rr,angle,0,360,C(edge),max(1,round(l*self.k)),cv.LINE_AA,4)
 def dot(self,x,y,r,c,l=0,edge=INK):
  pt=pos(*self.pt(x,y));rr=round(r*16*self.k)
  cv.circle(self.img,pt,rr,C(c),-1,cv.LINE_AA,4)
  if l:cv.circle(self.img,pt,rr,C(edge),max(1,round(l*self.k)),cv.LINE_AA,4)
 def rect(self,x,y,w,h,c,r=0,l=0,edge=INK):
  if r:
   r=min(w/2,h/2,r)
   pp=[(u+r*cos((i*5+j)*pi/10),v+r*sin((i*5+j)*pi/10)) for i,(u,v) in enumerate([(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r),(x+w-r,y+r)]) for j in range(6)]
  else:pp=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
  self.poly(pp,c,l,edge)
 def arc(self,x,y,r,aa,bb,c,w=1,ry=None):
  self.line([(x+r*cos(aa+(bb-aa)*i/26),y+(ry or r)*sin(aa+(bb-aa)*i/26)) for i in range(27)],c,w)
 def star(self,x,y,r,c,n=4,l=0,rot=0):
  if r*self.k<.5:return
  pp=[]
  for k in range(2*n):
   a=-pi/2+k*pi/n+rot;d=r*(1 if k%2==0 else (.27 if n==4 else .51))
   pp.append((x+d*cos(a),y+d*sin(a)))
  self.poly(pp,c,l)
 def glow(self,x,y,r,c,g=.24):
  x,y=map(round,self.pt(x,y));r=min(330,max(2,round(self.k*r)))
  x0=max(0,x-r);y0=max(0,y-r);x1=min(WIDTH,x+r);y1=min(HEIGHT,y+r)
  if x0>=x1 or y0>=y1:return
  m=halo(r,C(c))[y0-y+r:y1-y+r,x0-x+r:x1-x+r]
  roi=self.img[y0:y1,x0:x1]
  cv.addWeighted(roi,1,m,g,0,dst=roi)
 def note(self,x,y,k,a,c):
  q=self.sub(x,y,k,a)
  for shade,l in [(INK,6),(c,3)]:
   q.line([(0,1),(0,-21),(8,-16),(11,-11)],shade,l)
  q.oval(-5,1,7.5,5.2,c,2,rot=-.34);q.dot(-7,-.4,1.65,W)
 def heart(self,x,y,r,c,a=0):
  self.sub(x,y,r,a).poly(HEART,c,1.8/r)
  self.oval(x-.45*r,y-.37*r,.2*r,.11*r,W,rot=-.55)
HEART=[(sin(i*tau/36)**3,(-13*cos(i*tau/36)+5*cos(2*i*tau/36)+2*cos(3*i*tau/36)+cos(4*i*tau/36))/16) for i in range(36)]
@lru_cache(maxsize=100)
def halo(r,col):
 y,x=np.ogrid[-r:r,-r:r];d=(x*x+y*y).astype('f')/(r*r)
 return np.uint8((np.exp(-4.9*d)*(1.-np.minimum(1.,d)))[...,None]*np.array(col,dtype='f'))
def overlay(im,back,a):
 if a<=0:return back
 if a>=1:return im
 return cv.addWeighted(im,a,back,1-a,0)
def sky(top,mid,last):
 rows=np.arange(HEIGHT)
 values=np.array([np.interp(rows,[0,202,341],[u,v,w]) for u,v,w in zip(C(top),C(mid),C(last))],dtype=np.uint8).T
 return np.repeat(values[:,None,:],WIDTH,axis=1)
def rounded_star():
 corners=[(sin(i*pi/5)*(48 if i%2==0 else 27),-cos(i*pi/5)*(48 if i%2==0 else 27)) for i in range(10)]
 pts=[]
 for i,p in enumerate(corners):
  for j in range(7):
   u=j/7
   pts.append(tuple(p[z]+.245*((1-u)**2*(corners[i-1][z]-p[z])+u*u*(corners[(i+1)%10][z]-p[z])) for z in range(2)))
 return pts
PUFF=rounded_star()
def visitor(g,f,sing,look,pulse,face,party):
 # A tiny performer with alternating earmuffs, arms and mouth shapes.
 g.glow(0,2,83,'f5b967',.32)
 g.arc(0,3,37,pi,tau,INK,8,32)
 g.arc(0,3,37,pi,tau,'8a85c3',3,32)
 for j in (-1,1):
  yy=16+7*sin((f-12)*pi/40+j*1.3)
  xx=29
  if party:yy=-15-8*pulse;xx=42
  g.line([(j*21,13),(j*xx,yy)],INK,6)
  g.oval(j*(xx+3),yy,7,6,W,2.4,rot=.8*j)
 g.poly(PUFF,'f88b48',3)
 g.poly([(a*.93,b*.87-3.6) for a,b in PUFF],'ffdd58')
 g.poly([(-34,-10),(-14,-14),(-5,-30),(-10,-10)],W)
 g.oval(1,-31,2.5,4,W,rot=-.23)
 for j,c in [(-1,B),(1,P)]:
  h=g.sub(35*j,0,1,j*.13)
  h.rect(-7,-11,14,24,NAV,5,2)
  h.rect(j*4.3-5,-10,10,21,c,4,2)
  h.line([(j*5,-5),(j*5,3)],W,2)
  x=look*3.7+j*11
  if face=='sleep':g.arc(x,1,4.4,.2,pi-.2,INK,2.4,2.7)
  elif face=='yay' or face=='wink' and j==1:g.arc(x,3,4,pi+.16,tau-.16,INK,2.7,4.7)
  else:
   g.oval(x,1.5,3.2,5.35,INK);g.dot(x-.8,-.8,1.18,W)
  g.oval(17*j+look*2,8.4,4.4,2.25,'fe9087')
 if face=='sleep':g.oval(0,10,2.6,1.85,INK)
 elif sing>.46 or face=='yay':
  r=2.3+3.3*sing
  g.oval(look*3,8.6,4.8,r,'6c2b51',1.7);g.oval(look*3,8.6+r*.49,3,r*.33,'ff8b9d')
 else:g.arc(look*3,7,4.1,0,pi,INK,2.2,3.7)
motions=np.array(json.loads((GAME/'motion.json').read_text('utf-8')),dtype='f')
voices=np.zeros((8528,2),np.float32)
for time,side,col,duration in json.loads((GAME/'notes.json').read_text('utf-8')):
 i=round(time*60)
 le=round(duration*60)
 for h in range(-4,le+18):
  if 0<=i+h<len(voices):voices[i+h,side]=max(voices[i+h,side],S(-4,2,h)*S(le+18,le+3,h))
def indoors(g,f,beat,loud):
 # Mullions take the skyline out of the foreground. Reflections remain
 # behind the singer and the lane renderer.
 for x in (288,722):
  g.rect(x,0,25,335,'1f1a3a')
  g.rect(x+4,0,16,334,'393355')
  g.rect(x+4,0,3,334,'7c6890')
 g.rect(0,37,1024,16,'211a3a');g.rect(0,41,1024,9,'403558')
 for x in [0,1020]:g.rect(x,0,4,339,NAV)
 # A lightstring and suspended enamel stars sway independently.
 for x in [0,305,732]:
  w=424 if x==305 else 292
  wire=[]
  for j in range(61):
   a=j/60
   wire.append((x+a*w,-12+34*4*a*(1-a)))
  g.line(wire,'201932',3)
  for j in range(1,8 if w>300 else 6):
   u=j/(8 if w>300 else 6);px=x+u*w
   py=-12+34*4*u*(1-u)+7
   hit=(.5+.5*cos((f-15)*pi/40-j*.93))**2
   g.line([(px,py-8),(px,py)],INK,2)
   color=mix(Y,FX[(j+x)%5],.53)
   g.dot(px,py,5.7,color,2);g.dot(px-1,py-1,2.7,W)
   g.glow(px,py,24,color,.21+.38*hit+.12*beat)
 for j,x in enumerate([75,235,322,697,807,954]):
  a=.15*sin(f*.041+j*1.32)+.09*cos(f*.011+j)
  length=[65,44,26,44,69,97][j]
  if length<1:continue
  q=g.sub(x,43,1,a);q.line([(0,0),(0,length)],INK,2)
  q.dot(0,length*.61,3.5,W,1)
  q.star(0,length,(10+j%3*3),[P,Y,B][j%3],5,2,rot=a)
  q.star(-2,length-3,3,W)
 g.rect(0,329,WIDTH,102,'34304e')
 g.rect(0,327,WIDTH,14,INK)
 g.rect(0,331,WIDTH,5,'ad719e')
 # Low inlay and a travelling pair of reflections from the singing sides.
 for j in range(2):
  x0=7+506*j;c=[B,P][j]
  for n in range(16):
   r=15-n if not j else n
   h=1+.42*motions[f,7+r]
   x=x0+n*32
   g.rect(x,389-h,24,2*h,mix('413660',c,.19+.24*beat),2)
  g.line([(x0,424),(x0+493,424)],mix('29234a',c,.4+.36*beat),2)
 g.rect(0,430,WIDTH,58,'3d3360')
 for j in range(2):
  c=B if not j else P
  for n in range(13):
   x=512+(2*j-1)*(21+37*n)
   a=exp(-((x-512)/427)**2)
   g.oval(x,442,13,2,mix('3e3461',c,a*(.16+.25*beat)))
 for y in [431,455,484]:g.line([(0,y),(1024,y)],'151329',3)
 for k in range(-11,12):
  x=512+k*50
  g.line([(x,431),(x+k*21,489)],'16122c',2)
 for j in range(2):
  c=[B,P][j];x=512+(j*2-1)*201
  g.oval(x,480,60,7,'27203d',2)
  g.oval(x,480,41,3,mix('1c1537',c,.30+.31*beat))
  g.glow(x,478,87,c,.18+.18*beat)
  # Reflections on the glass follow the phrase, not the camera.
  top=x+(1-2*j)*(46+105*sin(f*.021+j*1.37))
  lit=g.img.copy()
  g.poly([(x-13,481),(x+13,481),(top+42,54),(top-50,54)],c)
  g.img[:]=overlay(g.img,lit,(.051+.041*beat+.021*loud))
 # The floor speaker stays at the same height while the mascot moves.
 q=g.sub(512,426)
 q.rect(-125,-21,250,62,NAV,12,4,'19152c')
 q.rect(-115,-14,230,44,'514164',8,2)
 q.rect(-108,-11,216,38,'1f1e3d',6,2)
 for n in [-1,1]:
  c=B if n<0 else P
  q.dot(n*86,8,14,'5a4976',2)
  q.dot(n*86,8,7+beat*2,c,2)
  q.glow(n*86,8,21,c,.45)
 for n,b in enumerate(motions[f,7:24]):
  h=1.8+min(13,float(b)*.43)
  q.rect(-66+n*8,8-h,5,h*2,B if n<8 else P,2)

# Fixed geography and sidereal motion. The two sets of orbiting lights
# always share the same centre as the planet the telescope is following.
rng=random.Random(302091)
points=[(rng.uniform(-90,1150),rng.uniform(-10,313),rng.uniform(0,tau),rng.uniform(.6,4.4),rng.choice([W,'c4eaff','ffdef5'])) for j in range(196)]
def target(f):
 u=max(0,min(1,(f-780)/7700))
 return 735.-140.*sin(u*1.86),294.-190.*(1-(1-u)**4.0)
def gas_giant(g,f):
 px,py=target(f)
 if py>315:return
 q=g.sub(px,py,.80,-.31)
 strength=max(band(f,2395,3095,4300,4460),band(f,6555,6820,7735,8165))
 if strength>.01:
  h=g.img.copy()
  for j,c in enumerate([B,P]):
   r=105+22*j
   q.arc(0,0,r,-pi,pi,mix(c,'9d9ad1',.3),1,r*.29)
  g.img[:]=overlay(g.img,h,strength*.54)
 q.glow(0,0,110,'ffab86',.19)
 def ring(bg):
  for r,shade,w in [(84,'f7cf9b',1),(78,'564876',5),(75,'efa584',3),(70,'ffdb99',3),(62,'d08bb3',1)]:
   q.arc(0,0,r,pi if bg else 0,tau if bg else pi,shade,w,r*.264)
 def moon(j,a):
  r=105+j*22;x=r*cos(a);y=.29*r*sin(a)
  c=[B,P][j]
  if strength>.01:
   for k in range(1,19):
    u=a-k*.037
    q.dot(r*cos(u),.29*r*sin(u),(2.7-.127*k)*strength,c)
   q.glow(x,y,23,c,.39*strength)
  q.dot(x,y,7-j*2,['484684','944679'][j],1,'302459')
  q.oval(x-1,y-2,5.3-j*1.7,4.4-j*1.1,['749dd6','ee8ba6'][j])
  q.dot(x-2,y-4+j,1.5,W)
 a0=f*.0064+2.44+1.3*S(3200,4500,f)
 angles=[a0,a0*.69+3.45]
 for j,a in enumerate(angles):
  if sin(a)<0:moon(j,a)
 ring(True)
 q.dot(0,0,39,'b6668c',1,'513167')
 q.oval(-3,-4,35,34,'ed9e77')
 for j in range(-4,5):
  yy=7.5*j-3.2;w=sqrt(max(1,34**2-(yy+4)**2))
  q.line([(-3-w+2*w*k/18,yy+1.8*sin(.6*k+f*.016+j)) for k in range(19)],['ed7c78','ffcd8f','f5ad82'][j%3],2 if j%2 else 3)
 q.arc(0,0,38,pi,1.81*pi,'ffdc9a',2)
 ring(False)
 for j,a in enumerate(angles):
  if sin(a)>=0:moon(j,a)
 q.star(-55,13,2.2+strength*4,W)
def atmosphere(g,f,night):
 last=S(6580,8410,f)
 c=[mix(mix(a,b,night),v,last) for a,b,v in zip(['73548d','ed91a0','ffd086'],['171743','464284','a871a8'],['222057','424882','8b74b2'])]
 g.img[:]=sky(*c)
 x=510-167*S(0,1635,f);y=141+234*S(-32,1675,f)
 if y<360:
  g.glow(x,y,234,'ff985c',.52*(1-S(800,1420,f)))
  g.dot(x,y,58,'ffdb9a')
  for yy in [7,17,29,40,49,54]:
   w=sqrt(58**2-yy*yy)
   g.rect(x-w,y+yy,w*2,1+yy/19,'ffba85')
 # Long-exposure ribbons behind the satellites, only when it is dark.
 aurora(g,f)
 for j,(xx,yy,ph,r,clr) in enumerate(points):
  x=(xx-f*.016+85)%1190-85
  y=yy-21*sin(x*.0019)
  if x<0 or x>1022 or not 0<y<285:continue
  strength=(.14+.86*night)*(.62+.38*sin(ph+f*.046)**4)
  shade=mix(tuple(int(k) for k in g.img[int(y),int(x)]),clr,strength)
  if j%6==0 and r>1:
   g.star(x,y,r*(.74+.44*sin(f*.024+ph)),shade)
   if r>3:g.glow(x,y,14,clr,.17*strength)
  else:g.dot(x,y,.21*r,shade)
 gas_giant(g,f)
 t=f/60
 # High wind. Keep this away from the judgement area.
 for i in range(17):
  x=((i*136.2+t*(6+i%3*3))%1264)-195;y=72+i*47%168
  g.line([(x,y),(x+37+(i*43)%125,y)],mix(c[1],W,.18+.035*(i%3)),1)
 for j in range(2):
  top=mix(c[2],M,.12) if not j else mix(c[2],c[1],.36)
  fill=mix(top,c[1],.35+.18*j)
  for i in range(9):
   x=(i*153+t*(6+j*5)+54*j)%1350-155
   y=256+23*j+18*sin(i*5.9+t*.24+j)
   k=.81+.38*cos(i*3.57)
   for a,b,r in [(-60,6,34),(-21,-11,45),(20,-5,45),(66,5,31)]:
    g.oval(x+a*k,y+b*k,r*k,r*k*.64,top)
    g.oval(x+a*k,y+b*k+4,r*k,r*k*.64,fill)
   g.rect(x-83*k,y,170*k,76,fill)
def aurora(g,f):
 p=max(band(f,2035,2875,4140,4485),band(f,6320,6820,7615,8230))
 if not p:return
 old=g.img.copy()
 for j,col in enumerate([B,V,P]):
  def edge(t):return 101+j*22+40*sin(t*.009+f*.009)+11*sin(t*.014-f*.015)
  pts=[(x,edge(x)) for x in range(-6,1045,6)]
  for i in range(0,5):
   h=11+14*i
   poly=[(x,y-h) for x,y in pts]+[(x,y-h+16) for x,y in reversed(pts)]
   g.poly(poly,mix(col,'3e357f',i*.19))
 g.img[:]=overlay(g.img,old,.22*p)
def buildings(layer):
 x=-48;out=[]
 while x<1100:
  w=rng.randint(32,72)
  y=round(186+80*exp(-((x-475)/182)**2))+rng.randint(-12,50)+layer*44
  win=[(u,v,rng.random(),rng.uniform(0,tau),rng.choice([W,B,'ffbacd',Y])) for u in range(6,w-5,11) for v in range(9,132,14) if rng.random()<.64]
  out.append((x,y,w,rng.random(),win))
  x+=w-1
 return out
town=[buildings(j) for j in range(2)]
def skyline(g,f,night):
 for j,items in enumerate(town):
  for n,(x,y,w,p,lights) in enumerate(items):
   c=mix(['975581','655080'][j],['433b7a','302b5e'][j],night)
   c=mix(c,'231d52',.32*p)
   if p>.68:
    g.line([(x+w*.3,y),(x+w*.3,y-22)],c,2)
    if night>.5:g.dot(x+w*.3,y-22,1.3,mix(c,M,S(.5,1,night)*(.6+.4*cos(f*.086))))
   if p<.42:g.rect(x+6,y-6,w*.57,7,c)
   g.rect(x,y,w,167,c);g.rect(x,y,4,132,mix(c,INK,.22))
   g.rect(x,y,w-4,1,mix(c,'ffb492',.38-.23*night))
   for u,v,r,ph,light in lights:
    if y+v>332:continue
    on=S(70+1515*r,230+1515*r,f)
    warmth=.72+.13*sin(ph+f*.035)+.08*sin(ph*2+f*.017)
    shade=mix(c,light,(.11+.88*on)*warmth)
    cv.rectangle(g.img,(x+u,y+v),(x+u+3,y+v+4),shade,-1)
 # The same footpath and ridgeline are visible before and after the flight.
 for j in range(3):
  pts=[(x,303+21*j-51*exp(-((x-492)/169)**2)+6*sin(.026*x+j*1.6)) for x in range(0,1033,8)]
  g.poly(pts+[(1032,357),(0,357)],mix(['675480','493667','40335e'][j],['3a4475','2d325f','222855'][j],night))
 for j in range(2):
  for i in range(15):
   x=492+(1-2*j)*(50+i*14)
   y=268+34*(i/14)**1.5+4*sin(i*.63)
   a=S(490+36*(14-i)+j*110,599+36*(14-i)+j*110,f)
   g.dot(x,y,1.3,mix('524677',Y,a))
   if a>.3:g.glow(x,y,9,Y,.32*a)

def observatory(g,f,night,beat):
 # Same teal dome, roof star and telescope as the 3D island.
 x,y=469,261
 for j in (-1,1):
  for n in range(3):
   q=g.sub(x+j*(48+19*n),y+n*4,.89-n*.09)
   q.line([(0,4),(0,-23)],NAV,3)
   q.oval(0,-17,24,13,mix('b65386','6a407e',night))
   q.oval(-7,-27,15,14,mix('dc7190','9d5488',night))
   q.oval(7,-23,20,12,mix('f69488','bc608e',night))
   q.line([(-10,-23),(0,-17),(7,-26)],'844575',1)
 q=g.sub(x,y)
 q.oval(0,0,76,9,'2b295a')
 q.oval(0,-3,72,7,'358399')
 q.rect(-46,-52,92,48,'574576',2,2)
 q.rect(-40,-46,66,41,'c58ea3')
 q.rect(-32,-46,40,41,'f0bc98')
 q.rect(-48,-9,96,8,'514276',3,2)
 q.rect(-47,-8,94,2,Y)
 for n in range(4):
  u=-31.5+21*n;v=-27
  val=S(695+n*160,740+n*160,f)
  q.oval(u,v,6.8,12.5,mix('453966','ffe898',val),2)
  q.line([(u-6,v),(u+6,v)],NAV);q.line([(u,v-12),(u,v+12)],NAV)
  if val:q.glow(u,v,24,'ffbc50',(.24+.083*beat)*val)
 for off,r,shade,edge in [(0,43,'274576',2),(-6,36,'097e9b',0),(-13,28,'2cb7c0',0)]:
  dome=[(off+r*cos(a*pi/48),-50-(42+off*.24)*sin(a*pi/48)) for a in range(49)]
  q.poly(dome,shade,edge)
 for r in (16,32,42):q.arc(0,-50,r,pi,tau,'ffcc88',1,42)
 q.arc(0,-61,40,pi,2*pi,Y,1,7)
 q.arc(0,-75,34,pi,2*pi,'ffe096',1,3)
 q.rect(-49,-54,98,8,'53376a',2,2)
 q.rect(-48,-51,96,2,'ebbc7a')
 for u in range(-44,46,8):q.line([(u,-55),(u,-61)],NAV)
 q.line([(-44,-61),(44,-61)],'f9ac82',1)
 # Track the planet rather than rotating independently of it.
 tx,ty=target(f)
 ang=math.atan2(max(0,y-72-ty),tx-x-18)
 point=S(1260,2370,f)*S(8330,7960,f)
 a=.105+(max(.105,ang)-.105)*point
 tube=q.sub(18,-72,.78,-a)
 tube.rect(-6,-8,86,16,'253060',3,2)
 tube.rect(-7,-7,83,6,'1495ac')
 tube.rect(6,-9,5,18,'ffbf75',2,1)
 tube.rect(50,-12,27,24,'863058',3,2)
 tube.rect(52,-11,24,11,'f16d73')
 for xx in (47,72):tube.rect(xx,-12,5,24,'ffc56e',2,1)
 tube.oval(78,0,4.4,11,'264577',2);tube.oval(78,-5,2.1,3.8,A)
 q.rect(-6,-96,12,5,'e8a95f',2,1)
 q.line([(0,-94),(0,-115)],'534065',2)
 strength=S(1260,1430,f)
 response=max(band(f,3090,3220,4445,4495),band(f,6254,6300,6550,6820),band(f,7640,7950,8240,8400))
 q.glow(0,-115,36,Y,(.38+.16*beat+response*.36)*strength)
 q.star(0,-115,11+response*2,Y,5,1)
 q.star(0,-115,6+response*3,mix('d78d65',W,strength),5)
 q.star(-3,-119,2+response*5,W)
 if response:
  tube.glow(79,-1,21,A,.45*response);tube.star(80,-3,6*response,W)
def transit(g,f,night):
 # One fixed viaduct and a train in each direction, an evening apart.
 g.rect(0,307,WIDTH,12,'25223f');g.rect(0,308,WIDTH,2,'80577a')
 for x in range(-45,1100,112):
  g.rect(x,314,10,25,NAV);g.poly([(x-11,316),(x+5,325),(x+23,316)],'25233e')
  g.dot(x+28,313,1.6,mix('bc727f',Y,night));g.dot(x+76,313,1.6,mix('bc727f',Y,night))
 for start,end,sign in [(415,1055,1),(6655,7295,-1)]:
  if not start<=f<end:continue
  head=512+sign*(-650+(f-start)/(end-start)*1860)
  for i in range(6):
   x=head-i*89*sign
   if x<-70 or x>1094:continue
   q=g.sub(x,293)
   c='64bdd9' if sign==1 else 'f08da3'
   q.rect(-47,5,93,6,'1d2144');q.rect(-44,-15,88,27,'49366b',6,2)
   q.rect(-42,-13,84,4,c,2);q.rect(-42,5,84,3,'e3998f')
   for k in range(6):
    q.rect(-38+13*k,-7,9,9,mix('997683',W,.78 if (i+k*3)%5 else .24),1.5)
    if (i+k)%3==0:q.oval(-34+13*k,.5,2.7,3.1,'875674')
   for dx in [-26,26]:q.dot(dx,13,3,NAV)
   if i==0:
    q.dot(41*sign,2,3,W);q.glow(sign*45,2,22,Y,.68)
   if i==5:q.dot(-41*sign,3,2.4,P)
def starpath(g,f):
 # At the duet the brass star splits into a twin arc, and on the
 # reprise the same lights complete the arc and reunite on the roof.
 for origin,length,reverse in [(2525,570,False),(7515,560,True)]:
  u=(f-origin)/length
  if not 0<u<1:continue
  h=S(.04,.89,u)
  for sign,c in [(-1,B),(1,P)]:
   def loc(v):
    p=v if reverse else 1-v
    return (469+sign*366*(1-p),146-73*sin(pi*p)+51*(1-p)+sign*19*sin(p*pi*2))
   alpha=S(0,.09,u)*S(1,.91,u)
   temp=g.img.copy()
   curve=[loc(h*k/42) for k in range(43)]
   g.line(curve,c,1)
   g.img[:]=overlay(g.img,temp,.44*alpha)
   for n in range(9):
    v=n/8
    if h+.01<v:continue
    x,y=loc(v)
    amp=S(v-.02,v+.04,h)*alpha
    g.glow(x,y,14,c,.56*amp)
    g.star(x,y,(3.6+2.1*sin((f-n*40)*pi/80)**4)*amp,c)
    if amp>.32:g.dot(x,y,1.25*amp,W)
   x,y=loc(h)
   g.glow(x,y,25,c,.46*alpha);g.star(x,y,9*alpha,W)
def meteors(g,f):
 for on,duration,x,y,dx,dy,c in [(1375,97,790,25,-401,128,Y),
   (2015,104,147,32,489,143,B),(2215,86,896,18,-466,156,P),
   (3295,109,841,57,-468,110,M),(3695,116,163,66,502,88,B),
   (3975,94,835,20,-403,112,Y),(6955,80,140,51,424,89,B),(7355,90,929,36,-460,143,P)]:
  u=(f-on)/duration
  if not 0<u<1:continue
  def path(r):return (x+dx*r,y+dy*r-28*sin(pi*r))
  for j in range(13):
   z=u-.021*j
   if z<0:break
   a,b=path(z)
   if not 2<b<326 or not 1<a<1023:continue
   color=tuple(int(v) for v in g.img[round(b),round(a)])
   g.line([path(z),path(z-.021)],mix(color,c,(1.-j/13)*S(1.,.72,u)),1.7)
  px,py=path(u);amp=sin(pi*u)**.68
  g.glow(px,py,19,c,amp*.5);g.star(px,py,6*amp,W)

def guest(g,f,beat):
 # Small, grounded reaction poses. No prop lift or entrance from the TV.
 voice=float(max(voices[f]))
 left,right=np.mean(voices[max(0,f-17):f+1],axis=0)
 look=float(right-left)
 awake=S(42,138,f)*S(8428,8240,f)
 phase=(f-15)*tau/40
 jump=max((sin(pi*(f-mark)/60)**2 if 0<=f-mark<=60 else 0) for mark in [695,1335,2015,2655,3295,4095,6735,7375,7975])
 x=512+awake*(sin(f*.016)*21+look*12)
 y=375-awake*(8+6*sin(phase*.5)+7*beat+22*jump)
 angle=.12*(1-awake)+awake*(.107*sin(phase*.5)+.16*look)
 face='sleep' if awake<.56 or f%224<8 else ('yay' if jump>.3 else 'normal')
 if awake>.78 and 10<f%640<46:face='wink'
 if 7965<f<8285:
  a=band(f,7965,8035,8175,8285)
  g.heart(x+3,y-44-19*a,15*a+.3,P,.07)
  face='yay'
 elif 160<f<7900 and f%320<144:
  for j in (0,1):
   u=((f-15+38*j)%94)/94
   if .09<u<.89:
    sign=j*2-1
    g.note(x+sign*(44+20*u),y+21-u*47,.35+.38*sin(pi*u),sign*.41,[B,P][j])
 g.oval(512+(x-512)*.4,403,34-6*jump,4,'211936')
 visitor(g.sub(x,y,.88+awake*.055,angle),f,voice*awake,look,beat,face,jump>.34)
def frame(f):
 im=np.empty((HEIGHT,WIDTH,3),np.uint8)
 g=G(im)
 level=float(motions[f,7:].mean())/21.
 beat=exp(-((f-15)%40)/8.)*S(8430,8390,f)
 night=S(168,2075,f)
 atmosphere(g,f,night)
 meteors(g,f)
 skyline(g,f,night)
 observatory(g,f,night,beat)
 starpath(g,f)
 transit(g,f,night)
 indoors(g,f,beat,level)
 guest(g,f,beat)
 gain=.94-.055*min(1.,max(0.,(level-.42)*2.))
 return cv.convertScaleAbs(im,alpha=gain,beta=1)


def encode(f):
 ok,data=cv.imencode('.jpg',frame(f)[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,94])
 if not ok:raise ValueError(f)
 return data.tobytes()
def bake():
 frames=[i for a,b in RANGES for i in range(a,b,2)]
 n=len(frames)
 tmp=GAME/'club.building'
 with ProcessPoolExecutor(max_workers=4) as pool,open(tmp,'wb') as fp:
  fp.write(struct.pack('<4sI',b'V8SC',n)+bytes((n+1)*4))
  offsets=[fp.tell()]
  for i,b in enumerate(pool.map(encode,frames,chunksize=10)):
   fp.write(b);offsets.append(fp.tell())
   if i%200==0:print('Window stage',i,n,flush=True)
  fp.seek(8);fp.write(struct.pack('<%dI'%(n+1),*offsets))
 os.replace(tmp,GAME/'club.dat')
 print('Ready',len(offsets)-1,offsets[-1],flush=True)
if __name__=='__main__':bake()
