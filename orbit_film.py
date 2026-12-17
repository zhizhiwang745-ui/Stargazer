"""Full uncropped 3D projection with the matching excerpt of the V8 score."""
from pathlib import Path
import subprocess,imageio_ffmpeg
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-framerate','60','-start_number','1','-i','bridge/frames/p%04d.png','-ss','74.916666667','-i','StarDuet/song.ogg','-map','0:v','-map','1:a','-t','29.333333333','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-af','aresample=48000,afade=t=in:d=0.24,afade=t=out:st=28.8:d=0.53','-c:a','aac','-b:a','224k','-movflags','+faststart','Cosmos.mp4'],check=True,cwd=root)
 print("Cosmos finished")
