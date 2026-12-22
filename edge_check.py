"""Measure vertical spans of individual water mesh edges, in metres. Blender 4.5."""
import bpy,sys,json
from pathlib import Path
import numpy as np
root,output=sys.argv[sys.argv.index('--')+1:]
root=Path(root).resolve()
bpy.ops.wm.open_mainfile(filepath=str(root/'01_project/TIDELINE.blend'))
s=bpy.context.scene
obj=bpy.data.objects['WATER | liquid domain']
rows=[]
for f in range(325,373):
    s.frame_set(f)
    ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data=ob.data
    pos=np.empty(len(data.vertices)*3,'f')
    ind=np.empty(len(data.edges)*2,'i')
    data.vertices.foreach_get("co",pos)
    data.edges.foreach_get("vertices",ind)
    pos=pos.reshape(-1,3)
    matrix=np.asarray(ob.matrix_world)
    z=pos @ matrix[2,:3]+matrix[2,3]
    edges=ind.reshape(-1,2)
    dz=np.abs(z[edges[:,0]]-z[edges[:,1]])
    rows.append(dict(frame=f,vertices=len(pos),edges=len(dz),max_dz_m=round(float(dz.max()),5),over_035m=int((dz>.35).sum()),over_1m=int((dz>1).sum())))
    print('EDGE',rows[-1],flush=True)
Path(output).resolve().write_text(json.dumps(rows,indent=2),'utf8')

