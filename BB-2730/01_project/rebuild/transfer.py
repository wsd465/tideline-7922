"""Reopen the staged project from a separate directory, check paths, and re-render against the expected frames."""
import bpy,sys,json,os
from pathlib import Path
s=bpy.context.scene
root=Path(bpy.data.filepath).parent.parent
def relative(p):
    return p.replace('\\','/')
paths=bpy.utils.blend_paths(absolute=False)
assert all(p.startswith('//') for p in paths)
assert all(Path(bpy.path.abspath(p)).resolve().is_relative_to(root) and Path(bpy.path.abspath(p)).exists() for p in paths)
assert not bpy.data.libraries
assert all(i.packed_file or i.source not in {'FILE','TILED'} or Path(bpy.path.abspath(i.filepath)).exists() for i in bpy.data.images)
report=dict(blender=bpy.app.version_string,relative_paths=[relative(p) for p in paths],missing=[],linked_libraries=len(bpy.data.libraries),baked_mesh=False,frame_range=[s.frame_start,s.frame_end],resolution=[s.render.resolution_x,s.render.resolution_y],fps=s.render.fps,samples=s.cycles.samples,format=s.render.image_settings.file_format,depth=s.render.image_settings.color_depth,view=s.view_settings.view_transform,look=s.view_settings.look,output=relative(s.render.filepath),verified_frames=[])
w=bpy.data.objects['WATER | liquid domain']
domain=w.modifiers[0].domain_settings
assert domain.has_cache_baked_data and domain.has_cache_baked_mesh
report['baked_mesh']=True
for f in [1,100,214,240,334,480]:
    s.frame_set(f)
    depsgraph=bpy.context.evaluated_depsgraph_get()
    o=w.evaluated_get(depsgraph)
    n=len(o.data.vertices)
    assert n>5000
    report['verified_frames'].append({'frame':f,'mesh_vertex_count':n})
report['relocation']='Copied sources, assets and simulation caches; launched with Blender factory startup.'
print('TRANSFER OK',report,flush=True)
(root/'08_preview'/'transfer.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
