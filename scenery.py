"""Continuous scenery proof from the game's actual clock and plates.
Render the entire stage area without audience, actors, arrows or result card.
"""
import concert as c
import subprocess, imageio_ffmpeg
from PIL import Image
def clean_scene(i,flight):
 im=c.room(i)
 if c.BEGIN<=i<c.STOP:
  im.paste(flight.read(i-c.BEGIN),(0,c.TOP))
 return im.crop((0,c.TOP,1280,604))
def render():
 ff=imageio_ffmpeg.get_ffmpeg_exe()
 out=c.basedir/'Observatory-Stage.mp4'
 flight=c.Track(c.game/'flight.dat')
 audio=f'aresample=48000,apad,atrim=end_sample={800*c.N},asetpts=PTS-STARTPTS'
 proc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x548','-r','60','-i','-','-i',str(c.game/'song.ogg'),'-map','0:v:0','-map','1:a:0','-af',audio,'-vf','fade=t=in:s=0:n=24,fade=t=out:s=8492:n=36','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
 try:
  for i in range(c.N):
   proc.stdin.write(clean_scene(i,flight).tobytes())
   if i%600==0:print('Scenery',i,flush=True)
 finally:
  proc.stdin.close()
  code=proc.wait()
 assert code==0
 print('Full stage ready',c.N,out.stat().st_size)
if __name__=='__main__':render()
