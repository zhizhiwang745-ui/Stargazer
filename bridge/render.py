import bpy, sys, time
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
root=Path(__file__).resolve().parent
s=bpy.context.scene
s.render.use_persistent_data=True
if args[0]=='cuda':
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='CUDA'
 pref.get_devices()
 for dev in pref.devices:dev.use=dev.type=='CUDA'
 s.cycles.device='GPU'
else:s.cycles.device='CPU'
s.cycles.samples=int(args[1])
s.render.resolution_percentage=int(args[2])
if args[3]=='run':
 (root/'frames').mkdir(exist_ok=True)
 s.render.filepath=str(root/'frames'/'p')
 s.frame_start=int(args[4]); s.frame_end=int(args[5])
 bpy.ops.render.render(animation=True)
else:
 for frame in map(int,args[3:]):
  s.frame_set(frame)
  s.render.filepath=str(root/('test%03d.png'%frame))
  t=time.time()
  bpy.ops.render.render(write_still=True)
  print('Test rendered',frame,round(time.time()-t,2),flush=True)

