"""Encode one continuous stage master. Run bake() first for shared background frames."""
from concert import *
def encore(last):
 cap=cv.VideoCapture(str(root/'Encore.mp4'))
 for j in range(240):
  ok,x=cap.read();assert ok
  card=Image.fromarray(cv.cvtColor(x,cv.COLOR_BGR2RGB))
  if j<38:
   # Expand a luminous aperture out of the studio monitor. No cut to black.
   u=ease(1,38,j)
   cx=round((622+tx[-1]*1.18)*(1-u)+640*u);cy=round(296+64*u)
   radius=round(760*u)
   mask=Image.new('L',last.size)
   oval=(cx-radius,cy-radius,cx+radius,cy+radius)
   ImageDraw.Draw(mask).ellipse(oval,round(255*ease(1,16,j)))
   card=Image.composite(card,last,mask)
   g=ImageDraw.Draw(card,'RGBA')
   amp=ease(1,9,j)*(1-ease(28,38,j))
   for z,color in [(9,(255,139,198)),(4,(255,238,192)),(0,(127,221,255))]:
    g.ellipse((cx-radius-z,cy-radius-z,cx+radius+z,cy+radius+z),outline=(*color,round(amp*234)),width=3)
   for k in range(24):
    a=k*2.4+.25*u
    r=radius+(8+(k*37)%107)*amp
    if amp>.1:star(g,cx+r*cos(a),cy+r*sin(a),(5+(k*23)%10)*amp,[P,Y,W,B][k%4])
  yield card
 cap.release()
def master():
 ff=imageio_ffmpeg.get_ffmpeg_exe()
 filt=f'[1:a]aresample=48000,apad,atrim=end_sample={N*800},asetpts=PTS-STARTPTS[main];[2:a]aresample=48000,apad,atrim=end_sample=192000,asetpts=PTS-STARTPTS[bell];[main][bell]concat=n=2:v=0:a=1[a]'
 dst=basedir/'Stargazer.mp4'
 cmd=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','60','-i','-','-i',str(game/'song.ogg'),'-i',str(root/'Encore.mp4'),'-filter_complex',filt,'-map','0:v','-map','[a]','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-metadata','title=Stargazer | Twinkle Duet V8','-movflags','+faststart',str(dst)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 start=time.time()
 curtain=Track(game/'flight.dat')
 assert curtain.n==STOP-BEGIN
 try:
  for i in range(N):
   im=scene(i,curtain)
   proc.stdin.write(im.tobytes())
   if i%300==0:print('Frame',i,'elapsed',round(time.time()-start,2),flush=True)
  for endcard in encore(im):
   proc.stdin.write(endcard.tobytes())
 finally:
  proc.stdin.close()
  code=proc.wait()
 assert code==0
 print('Master done',dst.stat().st_size,'bytes',flush=True)
 subprocess.run([ff,'-v','error','-y','-ss','70','-i',str(dst),'-t','39','-c:v','libx264','-preset','veryfast','-crf','16','-c:a','aac','-b:a','224k','-movflags','+faststart',str(basedir/'Flight-Preview.mp4')],check=True)
 print('Preview done',flush=True)
if __name__=='__main__':master()
