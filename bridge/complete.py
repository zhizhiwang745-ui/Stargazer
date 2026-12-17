import bpy
from pathlib import Path
D=Path(__file__).resolve().parent
s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='CUDA'
p.get_devices()
for dev in p.devices:dev.use=dev.type=='CUDA'
s.cycles.device='GPU';s.cycles.samples=12
s.render.use_persistent_data=True
s.render.filepath=str(D/'frames/p')
s.render.use_overwrite=False
s.frame_start=1;s.frame_end=1120
bpy.ops.render.render(animation=True)
print("All preflight frames ready.",flush=True)
