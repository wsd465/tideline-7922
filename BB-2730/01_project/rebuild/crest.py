"""Apply the editable secondary breakup pass to a clean SH010 scene in Blender 4.5."""
from pathlib import Path
import bpy
import sys

args = sys.argv[sys.argv.index('--')+1:]
target = Path(args[0]).resolve()
scene = bpy.context.scene
bpy.context.preferences.filepaths.save_version = 0
water = bpy.data.objects['WATER | liquid domain']
domain = water.modifiers[0].domain_settings
assert domain.cache_directory.replace('\\','/').endswith('/main')
assert not bpy.data.objects.get('Drift | breakup')
spray = bpy.data.objects['Drift | mist'].copy()
spray.data = spray.data.copy()
spray.name = 'Drift | breakup'
scene.collection.objects.link(spray)
cache, scatter, transition = spray.modifiers
cache.filepath = '//../03_cache/spindrift_main/breakup.pc2'
spray.modifiers.remove(transition)
spray.data.clear_geometry()
spray.data.from_pydata([(0.,0.,-30.)]*58000,[],[])
scatter.node_group = scatter.node_group.copy()
scatter.node_group.name = 'Airborne fragments | droplets'
radii = next(n for n in scatter.node_group.nodes if n.type == 'RANDOM_VALUE')
radii.inputs[2].default_value = .0025
radii.inputs[3].default_value = .0125

# Split airborne edges before the regular near-shore blend can pull them down to sea level.
edge = next(m for m in water.modifiers if m.name.startswith('Offshore'))
original = edge.node_group
tree = original.copy()
tree.name = 'Crest | ballistic spray and breakup'
edge.node_group = tree
def node(kind, label, x, y):
    item = tree.nodes.new(kind)
    item.label = label
    item.location = x,y
    return item

def feed(value, socket):
    if isinstance(value,(float,int)):
        socket.default_value = value
    else:
        tree.links.new(value,socket)

def calc(kind, left, right, label, x, y):
    item = node('ShaderNodeMath',label,x,y)
    item.operation = kind
    feed(left,item.inputs[0])
    feed(right,item.inputs[1])
    return item.outputs[0]

def fade(value, start, finish, label, x, y):
    item = node('ShaderNodeMapRange',label,x,y)
    item.interpolation_type = 'SMOOTHERSTEP'
    for i,v in enumerate([value,start,finish,0,1]):
        feed(v,item.inputs[i])
    return item.outputs[0]

src = next(n for n in tree.nodes if n.type=='GROUP_INPUT')
surface = next(n for n in tree.nodes if n.type=='SET_POSITION')
position = next(n for n in tree.nodes if n.type=='POSITION')
coords = next(n for n in tree.nodes if n.type=='SEPXYZ')
x,y,z = coords.outputs
absolute_x = calc('ABSOLUTE',x,0,'Cross-shore',-1570,-680)
absolute_y = calc('ABSOLUTE',y,0,'Along-shore',-1570,-870)
z_world = calc('ADD',z,water.location.z,'Elevation in metres',-1570,-1060)
flanks = fade(absolute_y,1.06,2.64,'Outer jet',-1290,-810)
ends = fade(absolute_x,1.08,3.09,'Detached tongue',-1290,-530)
outer = calc('MAXIMUM',flanks,ends,'Dispersing sheet',-1020,-600)
height = fade(z_world,.72,2.25,'Above wash',-1020,-930)
tip = fade(z_world,2.0,5.25,'Crest rim',-1020,-1290)
pressure = calc('MULTIPLY',outer,1.22,'Edge exposure',-780,-600)
rim = calc('MULTIPLY',tip,1.08,'Upper breakup',-780,-1070)
stress = calc('ADD',pressure,rim,'Exposure',-580,-720)
spritz = calc('MULTIPLY',stress,height,'Exclude submerged cells',-375,-670)
noise = node('ShaderNodeTexNoise','Capillary scale',-700,-1460)
feed(position.outputs[0],noise.inputs[0])
noise.inputs['Scale'].default_value=6.8
noise.inputs['Detail'].default_value=4
noise.inputs['Roughness'].default_value=.68
rough = calc('MULTIPLY',noise.outputs['Fac'],1.82,'Fine breakup',-420,-1250)
cutoff = calc('ADD',rough,.03,'Local strength',-230,-1190)
separate = calc('GREATER_THAN',spritz,cutoff,'Release spray',15,-870)
cut = node('GeometryNodeDeleteGeometry','Liquid to dispersed spray',-100,575)
cut.domain = 'POINT'
feed(src.outputs[0],cut.inputs['Geometry'])
feed(separate,cut.inputs['Selection'])
feed(cut.outputs[0],surface.inputs['Geometry'])
# Preserve the physical height of airborne remnants instead of projecting them onto the sea.
dz = surface.inputs['Offset'].links[0].from_node.inputs[2]
old = dz.links[0].from_socket
airborne = fade(z_world,1.05,2.12,'Sea seam only',-240,-1620)

# Hide distant thin boundary sheets, retaining the original continuous seam below the splash.
limit = calc('GREATER_THAN',outer,.87,'Beyond tank blend',310,-800)
raised = calc('GREATER_THAN',z_world,1.32,'Detached above sea',310,-1010)
extra = calc('MULTIPLY',limit,raised,'Edge spray only',520,-850)
mask = calc('MAXIMUM',extra,separate,'Fragment selection',745,-740)
feed(mask,cut.inputs['Selection'])
# Route a small sample of detached vertices into aerated, light-catching droplets.
flecks = node('GeometryNodeMeshToPoints','Detached spindrift',1100,-290)
feed(src.outputs[0],flecks.inputs['Mesh'])
interior = calc('LESS_THAN',outer,.78,'Dissipate beyond the crest',640,-1700)
fragment = calc('MULTIPLY',mask,interior,'Keep only inner rim',940,-950)
feed(fragment,flecks.inputs['Selection'])
size = node('FunctionNodeRandomValue','Fragment radii',840,-480)
size.data_type = 'FLOAT'
size.inputs[2].default_value = .0018
size.inputs[3].default_value = .0082
feed(size.outputs[1],flecks.inputs['Radius'])
assign = node('GeometryNodeSetMaterial','Aerated seawater',1320,-180)
assign.inputs['Material'].default_value = next(m for m in bpy.data.materials if m.name.endswith('| mist'))
feed(flecks.outputs[0],assign.inputs['Geometry'])
join = node('GeometryNodeJoinGeometry','Surface and splashes',1600,340)
feed(surface.outputs[0],join.inputs[0])
feed(assign.outputs[0],join.inputs[0])
dst = next(n for n in tree.nodes if n.type=='GROUP_OUTPUT')
dst.location = 1880,340
feed(join.outputs[0],dst.inputs[0])
# The source liquid remains in the editable solver. The pass operates on simulated geometry.
water['secondary_spray'] = 'FLIP particle velocity, ballistic integration and height-field re-entry'
# Limit the revised finishing pass to the third surge. Physics always comes from FLIP.
# Blend the two edge transitions spatially at the start and end of the repair.
ocean = node('GeometryNodeGroup','Base ocean seam',1040,710)
ocean.node_tree = original
feed(src.outputs[0],ocean.inputs[0])
clock = node('GeometryNodeInputSceneTime','Shot time',-1670,1150)
start = fade(clock.outputs['Frame'],286.,307.,'Third surge starts',-1420,1210)
end = fade(clock.outputs['Frame'],441.,415.,'Backwash',-1420,860)
weight = calc('MULTIPLY',start,end,'Finishing envelope',-1190,990)
feed(calc('MULTIPLY',height,weight,'Affected surface',-590,-435),spritz.node.inputs[1])
gate = calc('GREATER_THAN',weight,noise.outputs['Fac'],'Progressive separation',-910,930)
feed(calc('MULTIPLY',extra,gate,'Outer seam',590,-1180),mask.node.inputs[0])
submerged = calc('SUBTRACT',1.,calc('MULTIPLY',airborne,weight,'Blend edges',310,-1650),'Base shore',525,-1530)
feed(calc('MULTIPLY',old,submerged,'Waterline transition',770,-1490),dz)
switch = node('GeometryNodeSwitch','Original outside third impact',1840,630)
switch.input_type='GEOMETRY'
feed(calc('GREATER_THAN',weight,0.,'Active shot range',1400,900),switch.inputs[0])
feed(ocean.outputs[0],switch.inputs[1])
feed(join.outputs[0],switch.inputs[2])
dst.location = 2080,600
feed(switch.outputs[0],dst.inputs[0])
# Do not pull airborne PC2 particles down into the offshore blending strip.
mist = bpy.data.objects['Drift | mist']
seam = mist.modifiers[-1].node_group
offset = next(n for n in seam.nodes if n.type=='SET_POSITION').inputs['Offset']
dz_socket = offset.links[0].from_node.inputs[2]
original_drop = dz_socket.links[0].from_socket
tree = seam
t = node('GeometryNodeInputSceneTime','Shot time',-1300,-800)
spray_gate = fade(t.outputs['Frame'],286.,307.,'Apply to the third impact',-1030,-820)
height_z = next(n for n in seam.nodes if n.type=='SEPXYZ').outputs[2]
elevation = fade(height_z,.15,1.18,'Free flight',-815,-900)
release = calc('MULTIPLY',spray_gate,elevation,'Ballistic arc',-570,-840)
keep = calc('SUBTRACT',1.,release,'Seam weight',-310,-790)
feed(calc('MULTIPLY',original_drop,keep,'Perimeter adjustment',-120,-530),dz_socket)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False)

