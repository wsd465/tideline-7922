import bpy,sys,time
from pathlib import Path
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
out.mkdir(parents=True,exist_ok=True)
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    devices=prefs.get_devices_for_type('OPTIX')
except (TypeError,RuntimeError):
    devices=[]
for dev in devices:
    dev.use=dev.type=='OPTIX'
print('DEVICES',[(dev.name,dev.use) for dev in devices],flush=True)
s.cycles.device='GPU' if any(dev.use for dev in devices) else 'CPU'
if s.cycles.device=='CPU':s.cycles.denoiser='OPENIMAGEDENOISE'
s.render.resolution_percentage=int(args[1])
s.cycles.samples=int(args[2])
s.render.use_persistent_data=True
for frame in (range(s.frame_start,s.frame_end+1) if args[3]=='all' else map(int,args[3:])):
    name=out/f'SH010_{frame:04d}.png'
    if name.exists() and name.stat().st_size>8192:continue
    start=time.monotonic()
    s.frame_set(frame)
    o=bpy.data.objects['WATER | liquid domain'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    print('MESH',frame,len(o.data.vertices),'particles',[(p.name,len(p.particles)) for p in o.particle_systems],flush=True)
    assert len(o.data.vertices)>150
    s.render.filepath=str(name)
    bpy.ops.render.render(write_still=True)
    print('FRAME',frame,round(time.monotonic()-start,2),flush=True)
