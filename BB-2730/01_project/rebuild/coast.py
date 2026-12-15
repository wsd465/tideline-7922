"""Look development for the physically simulated sea-stack shot."""
import bpy,sys,math,random,os,time
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi

argv=sys.argv[sys.argv.index('--')+1:]
outdir=Path(argv[0])
s=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
water=bpy.data.objects['WATER | liquid domain']
stack=bpy.data.objects.get('STACK | move for comparison')
random.seed(489)
def node(tree,typ,x,y,label=''):
    n=tree.nodes.new(typ)
    n.location=x,y
    n.label=label
    return n
def link(tree,output,inp):
    if isinstance(output,(int,float,tuple,list)):
        inp.default_value=output
    else: tree.links.new(output,inp)
def material(name):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    t=mat.node_tree
    t.nodes.clear()
    end=node(t,'ShaderNodeOutputMaterial',1080,40)
    bs=node(t,'ShaderNodeBsdfPrincipled',750,140)
    t.links.new(bs.outputs[0],end.inputs[0])
    return mat,t,bs
def mathop(t,op,a,b,x,y,clamp=False):
    n=node(t,'ShaderNodeMath',x,y)
    n.operation=op
    n.use_clamp=clamp
    link(t,a,n.inputs[0])
    link(t,b,n.inputs[1])
    return n.outputs[0]
def mix(t,fac,a,b,x,y):
    n=node(t,'ShaderNodeMixRGB',x,y)
    for slot,val in enumerate([fac,a,b]):link(t,val,n.inputs[slot])
    return n.outputs[0]
def ramp(t,src,points,x,y):
    n=node(t,'ShaderNodeValToRGB',x,y)
    el=n.color_ramp.elements
    el[0].position=points[0][0]
    el[0].color=(*points[0][1],1)
    el[1].position=points[-1][0]
    el[1].color=(*points[-1][1],1)
    for pos,color in points[1:-1]:el.new(pos).color=(*color,1)
    link(t,src,n.inputs[0])
    return n.outputs[0]
def noise(t,coord,scale,detail,rough,x,y):
    n=node(t,'ShaderNodeTexNoise',x,y)
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=detail
    n.inputs['Roughness'].default_value=rough
    link(t,coord,n.inputs[0])
    return n.outputs['Fac']
def scale_xyz(t,coord,value,x,y):
    n=node(t,'ShaderNodeVectorMath',x,y)
    n.operation='MULTIPLY'
    link(t,coord,n.inputs[0])
    link(t,value,n.inputs[1])
    return n.outputs[0]
def bump(t,bs,src,dist,strength,x,y):
    n=node(t,'ShaderNodeBump',x,y)
    n.inputs['Distance'].default_value=dist
    n.inputs['Strength'].default_value=strength
    link(t,src,n.inputs['Height'])
    link(t,n.outputs[0],bs.inputs['Normal'])
def split(t,src,x,y):
    n=node(t,'ShaderNodeSeparateXYZ',x,y)
    link(t,src,n.inputs[0])
    return n.outputs
def place(obj,mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)

def basalt():
    mat,t,bs=material('01 • Salt-weathered basalt | wet foot')
    g=node(t,'ShaderNodeNewGeometry',-1560,130)
    p=g.outputs['Position']
    z=split(t,p,-1360,810)[2]
    plates=scale_xyz(t,p,(1.4,1.8,6.5),-1330,160)
    coarse=noise(t,plates,1.33,7,.65,-1120,120)
    fine=noise(t,p,27,5,.76,-1110,-230)
    stone=ramp(t,coarse,[(.22,(.014,.018,.019)),(.36,(.046,.047,.042)),(.492,(.092,.081,.066)),(.58,(.19,.156,.111)),(.74,(.34,.31,.245))],-820,190)
    wear=ramp(t,fine,[(.22,(.025,.028,.027)),(.55,(.094,.081,.063)),(.74,(.385,.32,.24))],-820,-155)
    dry=mix(t,.29,stone,wear,-490,230)
    var=mathop(t,'MULTIPLY',coarse,1.15,-830,650)
    edge=mathop(t,'ADD',z,var,-585,690)
    wet=mathop(t,'MULTIPLY',mathop(t,'SUBTRACT',edge,1.45,-350,650),2.6,-170,640,True)
    dark=scale_xyz(t,dry,(.32,.39,.41),-255,185)
    link(t,mix(t,wet,dark,dry,120,270),bs.inputs['Base Color'])
    link(t,mathop(t,'ADD',mathop(t,'MULTIPLY',wet,.47,90,570),.21,350,570),bs.inputs['Roughness'])
    bump(t,bs,mix(t,.57,coarse,fine,-230,-150),.074,.73,260,-120)
    return mat

def sea(main):
    mat,t,bs=material('02 • Greenwater | lifted crests' if main else '03 • Continental shelf')
    g=node(t,'ShaderNodeNewGeometry',-1800,120)
    p=g.outputs['Position']
    z=split(t,p,-1580,740)[2]
    stretch=scale_xyz(t,p,(1.0,.64,1),-1560,0)
    coarse=noise(t,stretch,2.3 if main else 1.45,5,.64,-1340,90)
    fine=noise(t,stretch,11 if main else 6.1,4,.64,-1340,-310)
    base=ramp(t,coarse,[(.18,(.004,.028,.044)),(.45,(.006,.052,.067)),(.64,(.015,.15,.153)),(.87,(.054,.26,.24))],-1000,50)
    col=base
    if main:
        fade=mathop(t,'MULTIPLY',z,.37,-1250,780,True)
        water_tint=mix(t,fade,base,(.026,.19,.19,1),-690,170)
        upward=split(t,g.outputs['Normal'],-1510,430)[2]
        steep=mathop(t,'SUBTRACT',1.0,upward,-1230,460,True)
        aeration=mathop(t,'MULTIPLY',steep,.27,-1020,480)
        foam_height=mathop(t,'ADD',mathop(t,'MULTIPLY',fade,.41,-1010,750),aeration,-820,680)
        foam_noise=mathop(t,'ADD',mathop(t,'MULTIPLY',fine,.63,-980,-330),mathop(t,'MULTIPLY',coarse,.44,-970,-515),-705,-265)
        mixed=mathop(t,'ADD',foam_height,foam_noise,-475,620)
        whitening=mathop(t,'MULTIPLY',mathop(t,'SUBTRACT',mixed,.94,-265,625),2.12,-60,640,True)
        attr=node(t,'ShaderNodeAttribute',-1150,-820)
        attr.attribute_name='aeration'
        micro=noise(t,p,32,4,.68,-1145,-1005)
        breakup=mathop(t,'ADD',mathop(t,'MULTIPLY',micro,1.77,-807,-860),mathop(t,'MULTIPLY',coarse,.55,-810,-1111),-590,-825)
        lace=mathop(t,'MULTIPLY',attr.outputs['Fac'],breakup,-395,-821)
        lacy=mathop(t,'MULTIPLY',mathop(t,'SUBTRACT',lace,.435,-193,-805),1.08,15,-720,True)
        whitening=mathop(t,'MAXIMUM',whitening,lacy,218,-551,True)
        col=mix(t,whitening,water_tint,(.67,.789,.80,1),367,304)
        link(t,mathop(t,'MULTIPLY',mathop(t,'SUBTRACT',1,whitening,164,775),.28,415,760),bs.inputs['Transmission Weight'])
        link(t,mathop(t,'ADD',mathop(t,'MULTIPLY',whitening,.33,175,535),.118,395,525),bs.inputs['Roughness'])
    else:
        bs.inputs['Roughness'].default_value=.255
    link(t,col,bs.inputs['Base Color'])
    bs.inputs['IOR'].default_value=1.333 if main else 1.22
    bs.inputs['Coat Weight'].default_value=.09 if main else .022
    bs.inputs['Coat Roughness'].default_value=.12
    bump(t,bs,mix(t,.49,coarse,fine,-445,-158),.082 if main else .22,.48,358,-140)
    return mat

def build_rock(ob):
    # The render detail follows the collision object and is evaluated after its fluid modifier.
    place(ob,rock)
    tri=ob.modifiers.new('Fracture planes','TRIANGULATE')
    for i,(size,strength,depth) in enumerate([(.56,.37,2),(.155,.14,1),(.052,.047,1)]):
        sub=ob.modifiers.new('Basalt tessellation '+str(i),'SUBSURF')
        sub.subdivision_type='SIMPLE'
        sub.levels=sub.render_levels=depth
        texture=bpy.data.textures.new('Fault / '+str(i),'VORONOI' if not i else 'CLOUDS')
        texture.noise_scale=size
        if i==0:texture.distance_metric='CHEBYCHEV'
        elif i==1:texture.noise_type='HARD_NOISE'
        d=ob.modifiers.new('Erosion '+str(i),'DISPLACE')
        d.texture=texture
        d.texture_coords='LOCAL'
        d.strength=strength
        d.mid_level=.50
    for p in ob.data.polygons:p.use_smooth=True
    stiff=ob.modifiers.new('Soften broken edges','SMOOTH')
    stiff.factor=.46
    stiff.iterations=3
    # Coherent seams taper into the surrounding collision shell.
    for i in range(30):
        a=2*pi*i/30+random.uniform(-.1,.1)
        z0=random.uniform(-.5,.85)
        z1=random.uniform(1.5,3.67)
        r0=random.uniform(.075,.19)
        verts=[];faces=[]
        for j in range(8):
            z=z0+(z1-z0)*j/7
            taper=1.10-.07*z-.18*max(0,z-2.1)
            rad=taper*(1+.075*sin(5*a+(z+1)*.42)+.052*cos(9*a-(z+1)*.34)+.12*sin(3*a-.6))
            for k in range(7):
                u=2*pi*k/7
                width=.83*r0*random.uniform(.78,1.15)*(.7 if j==7 else 1)
                verts.append((.90*rad*cos(a)+.052*z+.15*max(z-2,0)+width*cos(u),rad*1.07*sin(a)+.15*sin(z)+width*sin(u),z+random.uniform(-.047,.047)))
                if j:
                    b=(j-1)*7+k
                    e=(j-1)*7+(k+1)%7
                    faces.append((b,e,e+7,b+7))
        faces.extend([tuple(reversed(range(7))),tuple(range(49,56))])
        mesh=bpy.data.meshes.new('Jointed basalt')
        mesh.from_pydata(verts,[],faces)
        col=bpy.data.objects.new('Column | %02d'%i,mesh)
        s.collection.objects.link(col)
        col.parent=ob
        place(col,rock)
        bevel=col.modifiers.new('Worn ridge','BEVEL')
        bevel.width=.018
        bevel.segments=2

def open_sea_edges(ob,point_cloud=False):
    # Only the transition outside the impact region joins the open-ocean plate.
    ng=bpy.data.node_groups.new('Coastline | blend simulation perimeter','GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    src=node(ng,'NodeGroupInput',-910,420)
    dst=node(ng,'NodeGroupOutput',930,340)
    p=node(ng,'GeometryNodeInputPosition',-1580,80)
    x,y,z=split(ng,p.outputs[0],-1350,70)
    def fade(u,extent,inner,level):
        a=mathop(ng,'ABSOLUTE',u,0,-1150,level)
        m=node(ng,'ShaderNodeMapRange',-880,level)
        m.interpolation_type='SMOOTHERSTEP'
        for i,v in enumerate([a,inner,extent,0,1]):
            link(ng,v,m.inputs[i])
        return m.outputs[0]
    edge=mathop(ng,'MAXIMUM',fade(x,4.46,2.85,215),fade(y,3.82,2.44,-120),-560,120,True)
    z_to_sea=mathop(ng,'SUBTRACT',-.34 if point_cloud else -2.54,z,-480,-110)
    dz=mathop(ng,'MULTIPLY',edge,z_to_sea,-240,90)
    off=node(ng,'ShaderNodeCombineXYZ',-26,70)
    link(ng,dz,off.inputs[2])
    adjust=node(ng,'GeometryNodeSetPosition',230,370)
    link(ng,src.outputs[0],adjust.inputs[0])
    link(ng,off.outputs[0],adjust.inputs['Offset'])
    link(ng,adjust.outputs[0],dst.inputs[0])
    modifier=ob.modifiers.new('Offshore | surface transition','NODES')
    modifier.node_group=ng


def surf_lace():
    ng=bpy.data.node_groups.new('Sea foam | velocity-driven wetting','GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    src=node(ng,'NodeGroupInput',-700,460)
    dst=node(ng,'NodeGroupOutput',900,380)
    oi=node(ng,'GeometryNodeObjectInfo',-1050,180)
    oi.transform_space='RELATIVE'
    oi.inputs[0].default_value=bpy.data.objects['Drift | foam']
    meshpoints=node(ng,'GeometryNodePointsToVertices',-780,190)
    link(ng,oi.outputs['Geometry'],meshpoints.inputs[0])
    proximity=node(ng,'GeometryNodeProximity',-552,180)
    proximity.target_element='POINTS'
    link(ng,meshpoints.outputs[0],proximity.inputs[0])
    remap=node(ng,'ShaderNodeMapRange',-302,160)
    remap.clamp=True
    for i,v in enumerate([proximity.outputs['Distance'],.017,.173,1.,0.]):link(ng,v,remap.inputs[i])
    store=node(ng,'GeometryNodeStoreNamedAttribute',290,420)
    store.domain='POINT'
    store.data_type='FLOAT'
    store.inputs['Name'].default_value='aeration'
    link(ng,src.outputs[0],store.inputs[0])
    link(ng,proximity.outputs['Is Valid'],store.inputs['Selection'])
    link(ng,remap.outputs[0],store.inputs['Value'])
    link(ng,store.outputs[0],dst.inputs[0])
    geo=water.modifiers.new('Whitecap lace | Foam distance','NODES')
    geo.node_group=ng


def coastal_light():
    s.world=bpy.data.worlds.new('Kloppenheim | coastal light')
    s.world.use_nodes=True
    tree=s.world.node_tree
    bg=tree.nodes.get('Background')
    tex=node(tree,'ShaderNodeTexCoord',-1050,0)
    mapping=node(tree,'ShaderNodeMapping',-815,0)
    mapping.inputs['Rotation'].default_value[2]=math.radians(-114)
    link(tree,tex.outputs['Generated'],mapping.inputs[0])
    env=node(tree,'ShaderNodeTexEnvironment',-550,0)
    sky=bpy.data.images.load(str(root/'02_assets/kloppenheim_01_puresky_4k.hdr'))
    sky.pack()
    sky.filepath='//../02_assets/kloppenheim_01_puresky_4k.hdr'
    env.image=sky
    link(tree,mapping.outputs[0],env.inputs[0])
    link(tree,env.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.78
    bpy.ops.object.light_add(type='SUN',location=(-7,3,8))
    sun=bpy.context.object
    sun.name='Salt light | west'
    sun.data.energy=3.65
    sun.data.color=(1,.80,.55)
    sun.data.angle=math.radians(4.2)
    sun.rotation_euler=Vector((.77,-.41,-.59)).to_track_quat('-Z','Y').to_euler()

def horizon():
    bpy.ops.mesh.primitive_plane_add(size=2400,location=(0,0,-.62))
    sea_plane=bpy.context.object
    sea_plane.name='Open water | swell to horizon'
    sea_material=sea(False)
    place(sea_plane,sea_material)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300,y_subdivisions=280,size=84,location=(0,3,-.078))
    swells=bpy.context.object
    swells.name='Offshore winds | natural swell'
    place(swells,sea_material)
    for face in swells.data.polygons:face.use_smooth=True
    mod=swells.modifiers.new('Wind swell','DISPLACE')
    mod.texture=bpy.data.textures.new('Receding waves','CLOUDS')
    mod.texture.noise_scale=1.35
    mod.texture.noise_depth=2
    bpy.ops.object.empty_add(type='PLAIN_AXES',location=(0,0,0))
    wind=bpy.context.object
    wind.name='Wind | offshore wave coordinates'
    for frame,loc in [(1,(0.,0.,0.)),(480,(9.8,1.7,.56))]:
        wind.location=loc
        wind.keyframe_insert('location',frame=frame)
    mod.texture_coords='OBJECT'
    mod.texture_coords_object=wind
    mod.strength=.415
    mod.mid_level=.53
    rng=random.Random(1978)
    for layer in range(3):
        mat,t,bs=material('Mist | peninsula '+str(layer+1))
        bs.inputs['Base Color'].default_value=(.015,.029,.035,1)
        bs.inputs['Roughness'].default_value=.89
        bs.inputs['Emission Color'].default_value=(.28,.335,.41,1)
        bs.inputs['Emission Strength'].default_value=[.91,.63,.36][layer]
        width=490
        verts=[];faces=[]
        origin=[-69,-60,16][layer]
        distance=[95,72,52][layer]
        length=[78,56,45][layer]
        for j in range(width):
            f=j/(width-1)
            x=origin+length*f
            profile=(1-f) if layer<2 else f
            z0=(5.8 if not layer else 4.6)*profile*(1+.32*sin(f*11)+.24*cos(f*23)+.065*sin(f*86)+rng.uniform(-.055,.055))-.1
            for k in range(18):
                v=k/17.
                y=distance-(1-v)*(3+1.4*sin(15*f)+.65*sin(38*f)+.47*sin(162*f)+3.4*sin(4*f))+rng.uniform(-.14,.14)
                verts.append((.911*x+.41*y,-.41*x+.911*y,-.57+(z0+.57)*v+.12*sin(j*.22+k*.54)+rng.uniform(-.1,.1)))
                if j*k:
                    q=j*18+k
                    faces.append((q-19,q-1,q,q-18))
        mesh=bpy.data.meshes.new('Landfall')
        mesh.from_pydata(verts,[],faces)
        crag=bpy.data.objects.new('Peninsula | atmospheric perspective',mesh)
        s.collection.objects.link(crag)
        place(crag,mat)

def flecks(kind,n,minimum,maximum):
    mat,t,bs=material('Aerated seawater | '+kind)
    bs.inputs['Base Color'].default_value=(.79,.879,.89,1)
    bs.inputs['Roughness'].default_value=.33
    bs.inputs['IOR'].default_value=1.333
    bs.inputs['Emission Color'].default_value=(.39,.46,.49,1)
    bs.inputs['Emission Strength'].default_value=.46
    mesh=bpy.data.meshes.new(kind+' / moving vertices')
    mesh.from_pydata([(0.,0.,-30.)]*n,[],[])
    ob=bpy.data.objects.new('Drift | '+kind,mesh)
    s.collection.objects.link(ob)
    mod=ob.modifiers.new('Whitewater | baked FLIP transport','MESH_CACHE')
    mod.cache_format='PC2'
    mod.filepath='//../03_cache/spindrift_main/'+kind+'.pc2'
    mod.forward_axis='POS_Y'
    mod.up_axis='POS_Z'
    mod.frame_start=1
    mod.interpolation='NONE'
    ng=bpy.data.node_groups.new(kind+' | point radii','GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    src=node(ng,'NodeGroupInput',-800,200)
    dst=node(ng,'NodeGroupOutput',580,200)
    radii=node(ng,'FunctionNodeRandomValue',-490,-115)
    radii.data_type='FLOAT'
    radii.inputs[2].default_value=minimum
    radii.inputs[3].default_value=maximum
    position=node(ng,'GeometryNodeInputPosition',-970,-190)
    height=split(ng,position.outputs[0],-780,-190)[2]
    visible=mathop(ng,'GREATER_THAN',height,-1.35,-530,70)
    pts=node(ng,'GeometryNodeMeshToPoints',-110,245)
    link(ng,src.outputs[0],pts.inputs['Mesh'])
    link(ng,visible,pts.inputs['Selection'])
    link(ng,radii.outputs[1],pts.inputs['Radius'])
    assign=node(ng,'GeometryNodeSetMaterial',170,245)
    assign.inputs['Material'].default_value=mat
    link(ng,pts.outputs[0],assign.inputs[0])
    link(ng,assign.outputs[0],dst.inputs[0])
    gn=ob.modifiers.new('Particles | scale and material','NODES')
    gn.node_group=ng
    open_sea_edges(ob,True)
    ob.visible_shadow=False
    ob.visible_glossy=False
    ob.visible_diffuse=False
    ob.visible_transmission=False

def shot():
    bpy.ops.object.camera_add(location=(-5.1,-11.9,3.1))
    cam=bpy.context.object
    cam.name='SH010 | Three tides'
    cam.data.clip_end=2000
    s.camera=cam
    for frame,loc,focus,lens in [
        (1,(-4.35,-12.75,3.54),(-.34,.02,1.85),43),
        (137,(-4.80,-12.20,3.52),(-.23,0,1.82),44),
        (245,(-5.28,-11.85,3.10),(-.11,0,1.95),42),
        (346,(-5.93,-11.56,2.96),(-.01,0,2.81),35.6),
        (480,(-6.48,-11.33,3.47),(.12,0,1.87),44)]:
        cam.location=loc
        cam.rotation_euler=(Vector(focus)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        cam.keyframe_insert('location',frame=frame)
        cam.keyframe_insert('rotation_euler',frame=frame)
        cam.data.lens=lens
        cam.data.keyframe_insert('lens',frame=frame)
    for f,label in [(31,'I / Approach'),(148,'II / Return current'),(260,'III / Crest'),(382,'Backwash')]:
        s.timeline_markers.new(label,frame=f)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
                area.spaces.active.shading.color_type='MATERIAL'

def configure_render():
    s.render.engine='CYCLES'
    s.cycles.samples=16
    s.cycles.use_denoising=True
    s.cycles.use_animated_seed=False
    s.cycles.denoiser='OPTIX'
    s.cycles.max_bounces=4
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=2
    s.cycles.transmission_bounces=3
    s.cycles.sample_clamp_indirect=3
    s.cycles.device='GPU'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.035
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=16
    s.render.use_persistent_data=True
    s.render.filepath='//../04_render/SH010/SH010_'
    s.render.film_transparent=False
    s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.cycles.max_bounces=5
    s.render.image_settings.color_depth='16'

root=outdir.parent.parent
rock=basalt()
if stack is not None:build_rock(stack)
place(water,sea(True))
for p in water.data.polygons:p.use_smooth=True
for ps in water.particle_systems:
    ps.settings.render_type='NONE'
    ps.settings.display_method='NONE'
for mod in water.modifiers:
    if mod.type=='PARTICLE_SYSTEM':
        mod.show_render=mod.show_viewport=False
smooth=water.modifiers.new('Surface cohesion','SMOOTH')
smooth.factor=.49
smooth.iterations=2
disp=water.modifiers.new('Capillary ripples','DISPLACE')
disp.texture=bpy.data.textures.new('Capillary detail','CLOUDS')
disp.texture.noise_scale=.115
disp.texture.noise_depth=2
disp.texture_coords='GLOBAL'
disp.strength=.081
open_sea_edges(water)
coastal_light()
horizon()
if 'clean' not in argv:
    flecks('mist',42000,.0016,.0101)
    flecks('foam',46000,.0016,.0066)
    surf_lace()
shot()
configure_render()
s.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
ob=stack or water
ob.select_set(True)
bpy.context.view_layer.objects.active=ob
bpy.ops.wm.save_as_mainfile(filepath=str(outdir),relative_remap=False)
