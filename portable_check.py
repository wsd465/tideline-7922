"""Inspect the four distributed Blender projects without saving over them."""
from pathlib import Path
import bpy,sys,json
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
report=[]
for fn in ['01_project/main.blend','01_project/open_water.blend','05_edit/Assembly.blend','01_project/TIDELINE.blend']:
 bpy.ops.wm.open_mainfile(filepath=str(root/fn))
 s=bpy.context.scene
 assert s.frame_start==1 and s.frame_end==480 and s.render.fps==24 and not bpy.data.libraries
 assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
 paths=list(bpy.utils.blend_paths(absolute=False))
 for ref in paths:
  assert ref.startswith('//') and Path(bpy.path.abspath(ref)).resolve().is_relative_to(root) and Path(bpy.path.abspath(ref)).exists(),ref
 check=dict(file=fn,version=bpy.app.version_string,range=[1,480],fps=24,missing=[],libraries=0)
 if 'Assembly' in fn:
  for strip in s.sequence_editor.strips:
   assert strip.frame_final_duration==480
   if strip.type=='IMAGE':
    assert len(strip.elements)==480
    for i,el in enumerate(strip.elements,1):
     assert el.filename==f'SH010_{i:04d}.png' and (Path(bpy.path.abspath(strip.directory))/el.filename).is_file()
    check['image_count']=480
   elif strip.type=='SOUND':
    assert Path(bpy.path.abspath(strip.sound.filepath)).is_file()
    check['sound']=True
  assert check.get('sound') and check.get('image_count')==480
 else:
  water=next(x for x in s.objects if x.name.startswith('WATER |'))
  domain=water.modifiers[0].domain_settings
  assert domain.has_cache_baked_data and domain.has_cache_baked_mesh
  check['collider']=any(x.name.startswith('STACK |') and any(m.type=='FLUID' and m.fluid_type=='EFFECTOR' for m in x.modifiers) for x in s.objects)
  assert check['collider']==('open_water' not in fn)
  check['mesh_vertices']={}
  for i in (1,100,214,240,334,480):
   s.frame_set(i)
   x=water.evaluated_get(bpy.context.evaluated_depsgraph_get())
   check['mesh_vertices'][i]=len(x.data.vertices)
   assert len(x.data.vertices)>5000
  if 'TIDELINE' in fn:
   assert s.camera and s.camera.animation_data and s.camera.animation_data.action
   assert s.render.image_settings.color_depth=='16' and s.cycles.samples==16
   assert any(i.packed_file for i in bpy.data.images)
   check.update(samples=s.cycles.samples,view=s.view_settings.view_transform,output=s.render.filepath,camera_animation=True)
   assert len([m for ob in s.objects for m in ob.modifiers if m.type=='MESH_CACHE' and m.cache_format=='PC2'])==3
 print('CHECK',json.dumps(check),flush=True);report.append(check)
print('PASS 4 projects / 480 frames / 0 missing',flush=True)
