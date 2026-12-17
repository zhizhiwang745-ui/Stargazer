"""Reproduce the full V8 concert, including original lighting, chart, space and encore."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np, subprocess, imageio_ffmpeg,os,csv,sys,json
from pathlib import Path
from math import *
from functools import lru_cache
import cv2 as cv
basedir=Path(__file__).resolve().parent
root=basedir/'source'
game=basedir/'StarDuet'
names=['idle','left','down','up','right','beat','shift','dip','rise','turn','sway','low','lift','tilt','pulse']
K='#17142e';W='#fff9fa';B='#ff699e';P='#55deff';Y='#ffdf77'
roles=['Aqua','Rose']; colors=['#f787ce','#40d6ff','#83ffad','#ff605e']
def read(f):return json.loads((game/f).read_text(encoding='utf8'))
files=np.array(read('frames.json')).T
motion=np.array(read('motion.json'))
tx,ty,zoom=np.array(read('camera.json')).T
N=len(tx)
chart=[(round(i*60),j,k,round(h*60)) for i,j,k,h in read('notes.json')]
meter=np.array([(float(row['AquaShare'])-.5)*800 for row in csv.DictReader(open(root/'duel.csv'))])
stage=np.array(Image.open(game/'room.png').convert('RGB'))
crowd=Image.open(game/'audience.png').convert('RGBA')
crowd.thumbnail((1210,684),1)
fw,fh=crowd.size
front=[crowd.crop((0,0,fw//3,fh)),crowd.crop((fw-fw//3,0,fw,fh))]
alt=Image.open(game/'nod.png').convert('RGBA').resize((fw,fh),1)
nod=[alt.crop((0,0,fw//3,fh)),alt.crop((fw-fw//3,0,fw,fh))]
imgs={};heads=[]
for j,role in enumerate(roles):
 for k,name in enumerate(names):
  cel=Image.open(game/role/(name+'.png')).convert('RGBA')
  box=cel.getbbox()
  imgs[j,k]=(cel.crop(box),box[0]-278,box[1]-511)
 heads.append(Image.open(root/(role+'.png')).convert('RGBA').crop((295,0,850,409)).resize((100,73),1))
@lru_cache(maxsize=350)
def scaled(j,k,z):
 g,x,y=imgs[j,k];s=1+z/100
 return g.resize((round(g.width*s),round(g.height*s)),Image.Resampling.BICUBIC),x*s,y*s
queue=[[] for i in range(N)]
for i,j,k,h in chart:
 for u in range(max(0,i-32),min(i+max(h+3,7),N)):queue[u].append((i-u,j,k,h))
def arrow(x,y,k,c,size=1,hit=False):
 pts=[(-36,0),(-6,-32),(6,-20),(-4,-10),(29,-10),(29,10),(-4,10),(6,20),(-6,32)]
 a=[0,-pi/2,pi/2,pi][k]
 poly=[(round(x+size*(u*cos(a)-v*sin(a))),round(y+size*(u*sin(a)+v*cos(a)))) for u,v in pts]
 d.polygon(poly,c);d.line(poly+[poly[0]],W if hit else '#0d0c21',5,joint='curve')
 if hit:d.ellipse((x-44,y-44,x+44,y+44),outline=c,width=3)
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',19)

import struct,zlib,time
cv.setNumThreads(2)
START=4495
END=START+1760
BEGIN=START-160
STOP=END+160
TOP=56
HEIGHT=488
light=zlib.decompress((game/'lighting.dat').read_bytes())
p=0; offsets=[]
for _ in range(N):
 offsets.append(p)
 p+=2+21*int.from_bytes(light[p:p+2],'little')
assert p==len(light) and N==8528
def paint(im,items,dx,dy):
 d=ImageDraw.Draw(im,'RGBA')
 for op,r,g,b,a,*v in items:
  c=(r,g,b,a);s=1.53333333333/4
  x=640+dx+(v[0]-1920)*s;y=341+dy+(v[1]-1080)*s
  if op in [0,2,3]:
   p=[x,y]+[(640+dx+(v[j]-1920)*s if j%2==0 else 341+dy+(v[j]-1080)*s) for j in range(2,8 if op==3 else 4)]
   if op==0:d.rectangle(p,c)
   elif op==2:d.line(p,c,max(1,round(v[4]*s)))
   else:d.polygon(p,c)
  else:
   w=v[2]*s;h=v[3]*s if op==4 else w
   box=(x-w,y-h,x+w,y+h)
   if op==5:d.ellipse(box,outline=c,width=max(1,round(v[3]*s)))
   else:d.ellipse(box,c)
def room(i):
 global d

 t=i/60;pan=tx[i];v=ty[i];z=zoom[i]
 dx=pan*1.18;dy=v*.8
 sc=(1.15+z)*2/3
 mat=np.array([[sc,0,640-960*sc+dx],[0,sc,341-540*sc+dy]])
 im=Image.fromarray(cv.warpAffine(stage,mat,(1280,720),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT))
 d=ImageDraw.Draw(im)
 pos=offsets[i]
 count=int.from_bytes(light[pos:pos+2],'little')
 paint(im,struct.iter_unpack('<5B8h',memoryview(light)[pos+2:pos+2+21*count]),dx,dy)
 # Practical lights and skyline in stage coordinates
 glow=ImageDraw.Draw(im,'RGBA')
 for n,Y in enumerate([98,90,74,62,60,71,86,97,96,84,69,60,63,77,92,98,93]):
  x=round(640+dx+(160+40*n-480)*2*sc);y=round(341+dy+(Y-270)*2*sc)
  q=(.5+.5*cos(t*2.36-n*.79))**2
  for radius,alpha in [(22,13),(15,20),(10,38),(6,95)]:
   glow.ellipse((x-radius,y-radius,x+radius,y+radius),(255,201,121,round(q*alpha)))
 for n,(X,Y) in enumerate([(174,237),(206,284),(245,265),(287,236),(307,266),(377,219),(389,263),(577,226),(597,201),(657,279),(695,270),(748,231),(773,258),(792,252)]):
  x=round(640+dx+(X-480)*2*sc);y=round(341+dy+(Y-270)*2*sc)
  q=max(0,sin(t*.96+n*4.11))**2
  glow.rectangle((x-2,y-3,x+3,y+3),(255,224,162,round(174*q)))
 phase=(t+2.5)%6.66667
 if phase<1.35:
  u=phase/1.35
  x=640+dx+(-280 if int((t+2.5)/6.66667)%2 else 350)-210*u
  y=132+dy+64*u
  for m in range(12):
   glow.line((x+m*5,y-m*1.52,x+m*5+5,y-m*1.52-1.52),(255,235,209,round(188*sin(pi*u)*(1-m/12))),2)
  glow.ellipse((x-2,y-2,x+2,y+2),(255,255,242,round(235*sin(pi*u))))
 # Distant glints, behind performers and UI
 for n in range(18):
  pulse=max(0,sin(t*1.55+n*2.39))**4
  if pulse<.04:continue
  x=round(640+dx+((n*197)%1040-520)+6*sin(t*.45+n))
  y=round(110+dy+(n*71)%92+5*cos(t*.56+n))
  r=1+round(3*pulse)
  color=tuple(round(a*(1-.68*pulse)+b*.68*pulse) for a,b in zip(im.getpixel((x,y)),(255,238,188)))
  d.line((x-r,y,x+r,y),color,1);d.line((x,y-r-1,x,y+r+1),color,1)
 for a in range(17):
  h=4+int(motion[i,7+a])
  x=640+dx+(a*9.2-106)*sc;y=341+dy-59*sc;d.rectangle((x,y-h,x+4,y+h),P if a<8 else B)

 # The same window continues underneath the flight handles, including the
 # few frames at either boundary where the game blends the JPEG textures.
 club_id=starclub.index(i)
 if club_id>=0:
  im.paste(studio_frame(club_id),(round(128+dx),TOP))
 return im
def source(f):
 return basedir/'bridge'/('frames/p%04d.png'%f)
def wait_for_png(path):
 for test in range(1200):
  if path.exists() and path.stat().st_size>8192:
   with open(path,'rb') as fp:
    fp.seek(-12,2)
    if b'IEND' in fp.read():return
  time.sleep(.35)
 raise FileNotFoundError(path)
@lru_cache(maxsize=4)
def plate(f):
 path=source(f)
 wait_for_png(path)
 rgb=cv.cvtColor(cv.imread(str(path)),cv.COLOR_BGR2RGB)
 grad=Image.new('RGB',(1280,720),(32,23,74))
 return Image.blend(Image.fromarray(rgb),grad,.225+.048*exp(-((f-815)/38)**2)+.073*exp(-((f-1636)/31)**2)+.032*exp(-((f-1701)/104)**2))
def ease(a,b,t):
 x=max(0.,min(1.,(t-a)/(b-a)))
 return x*x*(3-2*x)
def cosmos(i,im,sky=None):
 dx=tx[i]*1.18
 im=im.copy()
 d=ImageDraw.Draw(im)
 f=min(1760,max(1,i-START+1))
 if sky is None:sky=plate(f)
 im.paste(sky.crop((0,0,1280,512)),(0,23))
 # V8 floor with a low inlaid monitor, keeping the middle of the sky open.
 d.rectangle((0,516,1280,539),K)
 d.rectangle((0,519,1280,525),'#453968')
 beat=exp(-((i-15)%40)/8)
 glow=ImageDraw.Draw(im,'RGBA')
 for s,c in enumerate([(93,222,255),(251,102,169)]):
  a=0 if s==0 else 640
  glow.rectangle((a,518,a+640,521),c+(round(138+94*beat),))
  for j in range(10):
   x=640+dx+(42+68*j)*(2*s-1)
   glow.line((x-15,531,x+15,531),c+(round(196+52*beat),),4)
 cx=640+dx
 d.rounded_rectangle((cx-120,477,cx+120,538),14,K)
 d.rounded_rectangle((cx-116,481,cx+116,539),11,'#443b65')
 d.rounded_rectangle((cx-107,486,cx+107,534),7,'#19223b')
 for a in range(17):
  h=3+motion[i,a+7]*.46
  x=cx+10.8*(a-8)-3
  d.rectangle((x,510-h,x+6,510+h),P if a<8 else B)

 return im

def star(d,x,y,r,c):
 pts=[]
 for k in range(8):
  a=k*pi/4;z=r*(.214 if k%2 else 1)
  pts.append((x+z*cos(a),y+z*1.26*sin(a)))
 d.polygon(pts,c)
import sky_change
def backdrop(i,im):
 if START<=i<END:return cosmos(i,im)
 enter=i<START
 k=i-BEGIN if enter else i-END
 sky=sky_change.handle(enter,k)
 beyond=cosmos(i,im,sky) if sky is not None else None
 return sky_change.transition(i,im,beyond,enter,k)
# Independent intra frames. Direct addressing keeps the clock sample-accurate
# after a seek or pause. Neither the notes nor either player are in the plate.
class Track:
 def __init__(self,path,n=None):
  self.path=path
  if n is None:
   self.file=open(path,'rb')
   tag,self.n=struct.unpack('<4sI',self.file.read(8))
   assert tag==b'V8SC'
   self.index=struct.unpack('<%dI'%(self.n+1),self.file.read((self.n+1)*4))
   assert self.index[-1]==path.stat().st_size
  else:
   self.file=open(path,'wb')
   self.n=n
   self.file.write(struct.pack('<4sI',b'V8SC',n)+bytes((n+1)*4))
   self.index=[self.file.tell()]
 def add(self,im,quality=93):
  ok,buf=cv.imencode('.jpg',cv.cvtColor(np.asarray(im),cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,quality])
  assert ok
  self.file.write(buf)
  self.index.append(self.file.tell())
 def finish(self):
  assert len(self.index)==self.n+1
  self.file.seek(8)
  self.file.write(struct.pack('<%dI'%(self.n+1),*self.index))
  self.file.close()
 def read(self,i):
  self.file.seek(self.index[i])
  arr=np.frombuffer(self.file.read(self.index[i+1]-self.index[i]),np.uint8)
  return Image.fromarray(cv.cvtColor(cv.imdecode(arr,cv.IMREAD_COLOR),cv.COLOR_BGR2RGB))
def bake():
 handles=basedir/'bridge'/'handles'
 for prefix,steps in [('rise',range(30,160)),('fall',range(126))]:
  for step in steps:
   handle=handles/(prefix+'%03d.png'%step)
   if not handle.exists() or handle.stat().st_size<8192:
    raise SystemExit('Render the camera handles with bridge/handles.py before baking. Missing '+str(handle))
 reel=Track(game/'flight.building',STOP-BEGIN)
 for i in range(BEGIN,STOP):
  im=backdrop(i,room(i))
  reel.add(im.crop((0,TOP,1280,TOP+HEIGHT)),94)
  if (i-BEGIN)%120==0:print('Flight',i,flush=True)
 reel.finish()
 # Play the high-five over the score panel. Omit the black leader and tail.
 final=Track(game/'encore.building',188)
 cap=cv.VideoCapture(str(root/'Encore.mp4'))
 for j in range(206):
  ok,x=cap.read();assert ok
  if j>=18:final.add(Image.fromarray(cv.cvtColor(x,cv.COLOR_BGR2RGB)),94)
 cap.release();final.finish()
 for dest in ['flight','encore']:
  os.replace(game/(dest+'.building'),game/(dest+'.dat'))
 print('Baked',STOP-BEGIN,'frames',flush=True)

import starclub
@lru_cache(maxsize=1)
def studio_track():
 return Track(game/'club.dat')
@lru_cache(maxsize=1)
def studio_frame(k):
 return studio_track().read(k)
def scene(i,curtain=None):
 global d
 t=i/60;pan=tx[i];v=ty[i];z=zoom[i]
 dx=pan*1.18;dy=v*.8
 im=room(i)
 if BEGIN<=i<STOP:
  if curtain is not None:
   im.paste(curtain.read(i-BEGIN),(0,TOP))
  else:im=backdrop(i,im)
 d=ImageDraw.Draw(im)
 for j in range(2):
  k=int(files[j][i])
  cx=640+(j*2-1)*267*(1+z)+pan*1.46
  cy=580+dy+z*245
  d.ellipse((cx-145,cy-39,cx+145,cy+11),K)
  g,x,y=scaled(j,k,round(100*z))
  im.paste(g,(round(cx+x),round(cy+y)),g)
 for j,g in enumerate(front):
  flag,sx,sy=motion[i,3*j:3*j+3]
  if flag:g=nod[j]
  x=round(sx+(142-fw*.206 if j==0 else 1280-146+fw*.234-g.width)+pan*1.82)
  y=round(629-fh+sy+dy*1.25)
  im.paste(g,(x,y),g)
 d=ImageDraw.Draw(im)
 d.rectangle((0,604,1280,720),K)
 for j in range(2):
  for k in range(4):arrow(142+640*j+k*119,658,k,'#8692b1')
 for delta,j,k,h in queue[i]:
  if h and delta+h>0:
   x=142+640*j+k*119;y=658-max(0,delta)*21.5;end=658-(delta+h)*21.5
   c=colors[k]
   d.rounded_rectangle((x-14,end,x+14,y+1),12,c,outline=K,width=3)
   d.line((x-6,end+12,x-6,y),W,3)
   d.line((x-7,end+9,x+7,end+9),W,3)
 for delta,j,k,h in queue[i]:
  x=142+640*j+k*119
  if delta>0:arrow(x,658-delta*21.5,k,colors[k])
  else:
   arrow(x,658,k,colors[k],1.1,True)
   for a in range(6):
    r=37+min(12,-2*delta);u=x+r*cos(a*1.047+i*.08);v=658+r*sin(a*1.047+i*.08)
    d.ellipse((u-4,v-4,u+4,v+4),W)
 d.rectangle((0,0,1280,55),K)
 mid=round(640+meter[i])
 d.rounded_rectangle((240,21,1040,38),8,B)
 d.rounded_rectangle((240,21,mid,38),8,P)
 for j in range(2):
  g=heads[j];im.paste(g,(mid-97+90*j,1),g)
 d.text((208,29),'AQUA   '+str(round(mid/8-30))+'%',P,font,anchor='rm');d.text((1072,29),str(100-round(mid/8-30))+'%   ROSE',B,font,anchor='lm')
 d.text((640,653),'STAR  /  DUET',W,font,anchor='mm')
 d.rectangle((0,714,1279*min(1,i/8408),719),B)
 if i<24:im=Image.blend(Image.new('RGB',im.size,K),im,i/24)

 return im


if __name__=='__main__':
 missing=[f for f in range(1,1761) if not source(f).is_file()]
 if missing:raise SystemExit('Render all 1760 frames first. Missing %d frames.' % len(missing))
 bake()
