"""Two full-width stage transitions. All effects are below actors and lanes.
The 3D handles are real camera moves before and after the long take.
Coordinates in this file refer to the visible 1280x488 area of the backdrop.
"""
import cv2 as cv, numpy as np
from math import pi,sin,cos,exp,sqrt
from pathlib import Path
from functools import lru_cache
from PIL import Image
W,H=1280,488
X=np.arange(W,dtype=np.float32)[None,:]
Y=np.arange(H,dtype=np.float32)[:,None]
rng=np.random.default_rng(73201)
def s(a,b,x):
 t=np.clip((x-a)/(b-a),0,1) if isinstance(x,np.ndarray) else min(1,max(0,(x-a)/(b-a)))
 return t*t*(3-2*t)
def rgb(c):
 return np.array(c,np.float32)
def blend(a,b,w):
 if isinstance(w,np.ndarray):w=w[...,None]
 return a+(b-a)*w
def handle(inbound,k):
 # Never hold the sky on a still while it is on screen.
 if (inbound and k<30) or (not inbound and k>=126):return None
 p=Path(__file__).resolve().parent/'bridge'/'handles'/(('rise' if inbound else 'fall')+'%03d.png'%k)
 im=cv.imread(str(p),cv.IMREAD_COLOR)
 if im is None:raise FileNotFoundError(p)
 im=Image.fromarray(cv.cvtColor(im,cv.COLOR_BGR2RGB))
 amount=.225 if inbound else .225+.032*exp(-((59+k+1)/104)**2)
 return Image.blend(im,Image.new('RGB',im.size,(32,23,74)),amount)
def light(im,x,y,rad,color,power):
 if power<.002:return
 r=int(rad*2.4+2)
 u=max(0,int(x)-r);v=max(0,int(y)-r);w=min(W,int(x)+r);h=min(H,int(y)+r)
 if u>=w or v>=h:return
 d=((X[:,u:w]-x)**2+(Y[v:h]-y)**2)/rad**2
 im[v:h,u:w]+=np.exp(-d)[...,None]*(power*rgb(color))
def sparkle(im,x,y,r,energy,color=(255,225,162)):
 if r<.65 or energy<=.005:return
 x=float(x);y=float(y)
 light(im,x,y,r*1.55,color,.22*energy)
 pts=[]
 for j in range(8):
  z=r*(1 if not j%2 else .208)
  pts.append(((x+z*cos(j*pi/4))*16,(y+1.28*z*sin(j*pi/4))*16))
 cv.fillPoly(im,[np.rint(pts).astype(np.int32)],tuple(float(a*energy) for a in color),cv.LINE_AA,shift=4)
 light(im,x,y,r*.28,(213,244,255),.51*energy)
def trail(fx,path,t,tail,color,amp,scale=1):
 # Quadratic arcs with tapered cores and rapidly fading echoes.
 if amp<.002:return
 def sample(p):
  a,b,c=path
  return tuple((1-p)**2*i+2*(1-p)*p*j+p*p*k for i,j,k in zip(a,b,c))
 n=44
 for j in range(n):
  m=j/n;p=t-tail*(1-m)
  if p<0:continue
  pt=sample(p);end=sample(p+tail/n)
  aa=lambda v:(round(v[0]*16),round(v[1]*16))
  cv.line(fx,aa(pt),aa(end),tuple(v*amp*m*m*.82 for v in color),1+int(1.65*m*scale),cv.LINE_AA,shift=4)
  if j%4==0:light(fx,*pt,6*scale,color,.085*amp*m)
  if j in [6,14,22,30,38]:
   sparkle(fx,pt[0],pt[1]+sin(132*p+j)*10*scale,scale*(1+2*m),amp*m*.8,color)
 x,y=sample(t)
 sparkle(fx,x,y,scale*7,amp,color)
 light(fx,x,y,23*scale,color,.176*amp)
def bloom(scene,fx):
 # Preserve the contrast of the notes even on the brightest accents.
 return scene+(245-scene)*(1-np.exp(-fx*.0058))
dust=[(rng.uniform(5,W-5),rng.uniform(0,H),rng.uniform(.45,1.22),rng.uniform(.55,1.77),rng.uniform(0,6.28),rng.choice([0,1,2])) for _ in range(116)]
palette=[(255,220,143),(177,222,255),(255,180,214)]
def drifting(fx,t,amount,dy):
 for x0,y0,speed,size,phase,c in dust:
  a=(.5+.5*cos(phase+t*.093*speed))**4
  z=(y0+dy*speed)%H
  energy=amount*a*s(0,18,z)*s(H,H-29,z)
  if energy<.065:continue
  x=x0+17*sin(t*.021+phase)
  sparkle(fx,x,z,size*2.5,energy,palette[c])
def cloud_row(scale):
 p=-380;bank=[]
 while p<1700:
  radius=rng.uniform(36,86)*scale
  bank.append((p,radius,rng.uniform(.65,1),rng.uniform(-11,11)))
  p+=radius*rng.uniform(.72,1.14)
 return bank
banks=[cloud_row(sc) for sc in (.88,1.12,1.38)]
def contour(row,u):
 # Slightly overlapping circular lobes, each lit on its upper edge.
 xx=X[0]+u
 rim=np.full(W,90,dtype=np.float32)
 for p,r,a,b in banks[row]:
  l=max(0,int(p-u-r));h=min(W,int(p-u+r)+2)
  if h<=l:continue
  z=(xx[l:h]-p)/r
  arc=r*(.69-a*np.sqrt(np.maximum(0,1-z*z)))+b
  np.minimum(rim[l:h],arc,out=rim[l:h])
 return rim[None,:]
def sunrise(room,space,t):
 # A small meteor lifts the gaze before the camera passes the cloud tops.
 fx=np.zeros((H,W,3),np.float32)
 strength=s(0,30,t)*s(146,103,t)
 base=room*(1.-strength*rgb([.23,.19,.065]))
 for j,(delay,length,path,col,scale) in enumerate([
  (4,57,((-80,282),(555,17),(1390,17)),(255,223,147),1.25),
  (14,57,((-150,292),(620,51),(1370,28)),(112,207,255),.66),
  (24,57,((-26,406),(632,126),(1330,78)),(248,150,202),.79),
  (57,65,((-120,316),(513,68),(1370,-77)),(171,215,255),.62)]):
  u=(t-delay)/length
  if 0<u<1:trail(fx,path,u,.29,col,.81*s(0,.12,u)*s(1,.86,u),scale)
 drifting(fx,t,strength*.9,-t*1.26)
 if space is not None:
  x=X+(t-68)*1.22
  h=-164+764*s(29,129,t)
  center=h+54*np.sin(.0042*x+.35)+23*np.sin(.009*x-1.5)+.086*(x-640)
  # The room falls away under the horizon. No scaling, window or iris.
  a=s(30,52,t);b=s(142,101,t)
  y=Y-center
  m=s(48,-64,y)*a
  base=blend(base,space,m)
  # Backlit edge, two rows of clouds drifting in parallax, then violet shade.
  haze=s(198,-36,y)*s(-127,-32,y)*a*b
  base=blend(base,rgb([241,159,178]),haze*.43)
  for j,(offset,vel,top,mid,bot) in enumerate([
   (-39,-1.28,[255,215,153],[224,141,163],[132,83,147]),
   (5,1.51,[255,173,157],[166,100,155],[93,68,134]),
   (55,2.3,[193,133,185],[104,80,151],[60,55,109])]):
   line=center+offset+contour(j,(t-85)*vel)
   d=Y-line
   w=s(-.8,.9,d)*s(148,39,d)*a*b
   c=blend(rgb(top),rgb(mid),s(1,5+j*2,d))
   c=blend(c,rgb(bot),s(9,60,d))
   base=blend(base,c,w*(.92-j*.025))
  # Return the shadow beneath the band to the room without a visible seam.
  fx+=np.exp(-((y+48)/43)**2)[...,None]*rgb([33,14,7])*a*b
  base=blend(base,space,s(116,141,t))
 return bloom(base,fx)
def city(room,space,t):
 # Return by following the gold beacon. The clouds clear onto the same
 # observatory as the opening. There is only one skyline.
 fx=np.zeros((H,W,3),np.float32)
 if t<126:
  # Cross the horizon from bottom to top in the direction of the flight.
  # The space in the middle of the moving bank hides the scale change.
  u=s(13,132,t)
  x=X+t*1.5
  ridge=652-830*u+38*np.sin(x*.006+.7)+.092*(x-640)
  d=Y-ridge
  fade=s(-62,63,d)*s(13,40,t)
  base=blend(space,room,fade)
  veil=s(14,39,t)*s(125,104,t)
  haze=s(-164,5,d)*s(186,31,d)*veil
  tint=blend(rgb([228,134,172]),rgb([67,63,130]),s(-99,98,d))
  base=blend(base,tint,.62*haze)
  for j,(offset,vel,highlight,top,shade) in enumerate([
    (-69,1.1,[255,213,166],[225,143,172],[145,87,154]),
    (-26,-1.56,[255,174,169],[170,102,165],[97,74,143]),
    (26,-2.5,[190,146,201],[101,83,154],[50,53,114])]):
   k=d-offset-contour(j,(t-65)*vel)
   w=s(-.95,.95,k)*s(158,36,k)*veil
   col=blend(rgb(highlight),rgb(top),s(.2,6,k))
   col=blend(col,rgb(shade),s(12,70,k))
   base=blend(base,col,w*.93)
  base=blend(base,room,s(104,125,t))
 else:base=room
 # A moving point is always visible, even while the cloud hides both domes.
 if t<110:
  h=s(15,93,t);alpha=s(0,17,t)*s(110,89,t)
  px=608-54*h
  py=113+33*h-41*sin(h*pi)
  light(fx,px,py,47,(255,191,112),.44*alpha)
  sparkle(fx,px,py,17*alpha,.86*alpha,(255,238,162))
 for j,(start,tint,xx) in enumerate([(19,(255,172,205),1020),(25,(139,212,255),128)]):
  p=(t-start)/74
  if 0<p<1:
   trail(fx,((606,105),(330+515*(1-j),-10),(xx,247)),p,.36,tint,.72*s(0,.09,p)*s(1,.74,p),.93)
 drifting(fx,t,.59*s(2,38,t)*s(149,88,t),.63*t)
 return bloom(base,fx)
def transition(i,im,beyond,enter,k):
 if (enter and k==0) or (not enter and k>=158):return im
 if enter and k>=146:return beyond
 roi=(0,56,W,56+H)
 room=np.asarray(im.crop(roi),dtype=np.float32)
 sky=np.asarray(beyond.crop(roi),dtype=np.float32) if beyond is not None else None
 result=(sunrise if enter else city)(room,sky,k)
 im.paste(Image.fromarray(np.clip(result+.5,0,255).astype(np.uint8)),(0,56))
 return im
