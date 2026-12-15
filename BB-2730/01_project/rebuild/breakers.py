"""Reproducible wave tank. Blender 4.5 LTS, SI units. No add-ons."""
import bpy
import math
import sys
import time
import os
from pathlib import Path
from math import sin, cos, pi
from mathutils import Vector

argv = sys.argv[sys.argv.index('--')+1:]
root = Path(argv[0]).resolve()
res, case = int(argv[1]), argv[2]
production = res >= 100
end = 480
scene = bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = end
scene.render.fps = 24
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'CYCLES'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '16'
scene.render.filepath = '//../04_render/SH010/SH010_'
scene.gravity.z = -9.81
project = root/'01_project'
project.mkdir(exist_ok=True,parents=True)
cache = root/'03_cache'/case
cache.mkdir(exist_ok=True,parents=True)
filename = str(project / (case + '.blend'))
bpy.context.preferences.filepaths.save_version = 0

def select(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def box(name,low,high):
    a,b = Vector(low),Vector(high)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = b-a
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return ob

def fluid(obj,kind):
    mod = obj.modifiers.new('Hydrodynamics','FLUID')
    mod.fluid_type = kind
    bpy.context.view_layer.update()
    return getattr(mod,kind.lower()+'_settings')

def obstacle(obj):
    o = fluid(obj,'EFFECTOR')
    o.effector_type='COLLISION'
    o.surface_distance = 0.001
    o.subframes=3
    return o

def pillar():
    verts, faces = [], []
    n=48
    layers=[(-2.0,1.45),(-.35,1.32),(.5,1.1),(1.25,1.03),(1.75,1.1),(2.17,1.02),(2.65,.85),(3.33,.73),(3.65,.54),(4.0,.45),(4.35,.21)]
    for j,(z,r) in enumerate(layers):
        for i in range(n):
            t=i*2*pi/n
            rad=r*(1+.075*sin(5*t+.25*j)+.052*cos(9*t-j*.2)+.12*sin(3*t-.6)+.022*sin(15*t))
            x=rad*cos(t)*.9+.052*z+.15*max(z-2,0)
            y=rad*sin(t)*1.07+.15*sin(z)
            verts.append((x,y,z+.065*sin(3*t+j*.5)+.04*sin(7*t)))
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(len(verts)-n,len(verts))))
    mesh=bpy.data.meshes.new('Basalt • closed collision hull')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    ob=bpy.data.objects.new('STACK | move for comparison',mesh)
    scene.collection.objects.link(ob)
    ob.location=(.58,.0,0)
    obstacle(ob)
    return ob

# Prescribe waves only at the upstream boundary. All impact and run-up are solved.
tank=box('Initial water volume',(-6.1,-4.15,-1.65),(6.1,4.15,-.07))
flow=fluid(tank,'FLOW')
flow.flow_type='LIQUID'
flow.flow_behavior='GEOMETRY'
tank.hide_render=True
tank.display_type='WIRE'
for index,(start,stop,speed,height) in enumerate([(31,57,6.25,.46),(148,176,7.3,.60),(260,291,8.45,.74)],1):
    source=box(f'Swell {index} | upstream inlet',(-4.9,-3.88,-.55),(-4.04,3.88,height))
    source.hide_render=True
    source.display_type='WIRE'
    source.rotation_euler.z = math.radians([3,-3.8,2.3][index-1])
    f=fluid(source,'FLOW')
    f.flow_type='LIQUID'
    f.flow_behavior='INFLOW'
    f.use_initial_velocity=True
    f.velocity_coord=(speed,[.18,-.39,.22][index-1],.26)
    for frame,enabled in [(1,False),(start,True),(stop,False)]:
        f.use_inflow=enabled
        f.keyframe_insert('use_inflow',frame=frame)
for index,limits in enumerate([((4.65,-4.1,-.16),(6.15,4.1,4.2)),((-6.1,-4.1,-.11),(-5.18,4.1,4.2))]):
    drain=box(f'Breaker return {index}',*limits)
    drain.hide_render=True
    drain.display_type='WIRE'
    outflow=fluid(drain,'FLOW')
    outflow.flow_type='LIQUID'
    outflow.flow_behavior='OUTFLOW'
if case not in ('clear', 'open_water'):
    pillar()
scene.frame_set(1)
domain=box('WATER | liquid domain',(-6,-4,-1.6),(6,4,6.0))
d=fluid(domain,'DOMAIN')
d.domain_type='LIQUID'
bpy.context.view_layer.update()
d.resolution_max=res
d.cache_type='MODULAR'
d.cache_directory='//../03_cache/'+case
d.cache_frame_start=1
d.cache_frame_end=end
d.cache_data_format='UNI'
d.cache_mesh_format='BOBJECT'
d.time_scale=.43
d.timesteps_max=7
d.timesteps_min=1
d.cfl_condition=3.0
d.flip_ratio=.974
d.particle_randomness=.18
d.use_collision_border_top=False
d.use_mesh=True
d.mesh_scale=2 if production else 1
d.mesh_particle_radius=1.64
d.mesh_smoothen_pos=2
d.mesh_smoothen_neg=1
select(domain)
bpy.ops.wm.save_as_mainfile(filepath=filename,relative_remap=False)
start_time=time.monotonic()
for stage in ['data','mesh']:
    print('START',case,stage,flush=True)
    result=getattr(bpy.ops.fluid,'bake_'+stage)()
    print('BAKED',case,stage,result,round(time.monotonic()-start_time,2),flush=True)
    if 'FINISHED' not in result:
        raise RuntimeError(stage)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=filename)
print('DONE',case,flush=True)
