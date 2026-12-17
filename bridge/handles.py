"""Render 3D lead-in and tail using the camera velocity at frames 1 and 1760.
blender -b bridge/Stargazer.blend -P bridge/handles.py -- cuda
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector,Quaternion
D=Path(__file__).resolve().parent/'handles'
D.mkdir(exist_ok=True)
s=bpy.context.scene
cam=s.camera
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'cuda' in args:
 pref=bpy.context.preferences.addons['cycles'].preferences
 pref.compute_device_type='CUDA'
 pref.get_devices()
 for dev in pref.devices:dev.use=dev.type=='CUDA'
 s.cycles.device='GPU'
else:s.cycles.device='CPU'
s.cycles.samples=12
s.render.resolution_percentage=100
s.render.use_persistent_data=True
def sample(f):
 s.frame_set(f)
 return cam.location.copy(),cam.rotation_quaternion.copy()
pre,next1,prev,post=map(sample,[1,2,1759,1760])
# Pose the original camera along two tangent-matched paths. Only the
# projection moves. Both worlds retain their native 3D depth and occlusion.
cam.animation_data_clear()
def take(start,k):
 if start:
  p,q=pre;dp=next1[0]-p;dq=q.rotation_difference(next1[1])
  t=k-160;u=-t/132
  shift=(.68*u*u,0,2.4*u*u)
  pitch=-.126*u*u;roll=.036*u*u
  dt=t
 else:
  p,q=post;dp=p-prev[0];dq=prev[1].rotation_difference(q)
  t=k+1;u=t/128
  dt=84*(1-math.exp(-t/84))
  shift=(1.2*u*u,-.55*u*u,-.38*u*u)
  pitch=-.078*u*u;roll=-.019*u*u
 cam.location=p+dp*dt+q@Vector(shift)
 cam.rotation_quaternion=q@Quaternion(dq.axis,dq.angle*dt)@Quaternion((1,0,0),pitch)@Quaternion((0,0,1),roll)
 # Very small inter-frame angles round to zero in mathutils. Recover
 # the signed angle from the quaternion vector for continuous drift.
 v=Vector((dq.x,dq.y,dq.z))
 if v.length>1.e-8:
  cam.rotation_quaternion=q@Quaternion(v.normalized(),2*math.atan2(v.length,dq.w)*dt)@Quaternion((1,0,0),pitch)@Quaternion((0,0,1),roll)
 bpy.context.view_layer.update()
 out=D/(('rise' if start else 'fall')+'%03d.png'%k)
 if out.exists() and out.stat().st_size>8192:return
 s.render.filepath=str(out)
 bpy.ops.render.render(write_still=True)
for opening in [True,False]:
 s.frame_set(1 if opening else 1760)
 ids=[32,66,101,134,159] if opening else [0,34,68,98,125]
 if 'test' not in args:ids+=list(range(30,160) if opening else range(126))
 for k in ids:take(opening,k)
print('Camera extensions rendered',flush=True)
