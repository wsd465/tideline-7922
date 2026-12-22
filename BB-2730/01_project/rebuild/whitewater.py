"""Advect foam and integrate airborne spray from Mantaflow FLIP caches.
Run in a separate Python 3.12 environment with NumPy and SciPy.
No timing cues or collision positions are supplied to this secondary solver.
"""
import os,sys
from pathlib import Path
import csv,gzip,struct,time
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
root=Path(sys.argv[1]).resolve()
case=sys.argv[2] if len(sys.argv)>2 else 'main'
base=root/'03_cache'/case/'data'
target=root/'03_cache'/('spindrift_'+case)
target.mkdir(parents=True,exist_ok=True)
step=.43/24
rng=np.random.default_rng(72922)
frames=480
spacing=.05
nx,ny=240,160
sizes={'mist':42000,'foam':46000}
def read(name,frame,cols):
    path=base/f'{name}_{frame:04d}.uni'
    for attempt in range(240):
        if path.exists():
            try:
                with gzip.open(path) as f:
                    raw=f.read()
                count,res=struct.unpack_from('<ii',raw,4)
                return np.frombuffer(raw,dtype='<f4',offset=292).reshape(count,cols)[:,:3]*(12/res)
            except (OSError,EOFError,ValueError,struct.error):
                pass
        time.sleep(3)
    raise RuntimeError('Incomplete liquid cache: '+str(path))
def grid(x):
    return np.clip(((x[:,1]+4)/spacing).astype(int),0,ny-1)*nx+np.clip(((x[:,0]+6)/spacing).astype(int),0,nx-1)
def random_disk(n,sigma):
    return rng.normal(0,sigma,size=(n,3)).astype('f4')
def bed(points,velocity):
    # Rasterize the upper FLIP layer, retaining the surface velocity.
    pos=points-[6.,4.,1.6]
    mask=pos[:,2]>-.93
    pos=pos[mask]; vel=velocity[mask]
    cells=grid(pos)
    surf=np.full(nx*ny,-1.5,dtype='f4')
    np.maximum.at(surf,cells,pos[:,2])
    top=pos[:,2]>=surf[cells]-.095
    pos,vel,cells=pos[top],vel[top],cells[top]
    valid=surf> -1.48
    height=maximum_filter(surf.reshape(ny,nx),size=3).ravel()
    height[valid]=surf[valid]
    density=np.bincount(cells,minlength=nx*ny).reshape(ny,nx).astype('f4')
    counts=np.maximum(.001,gaussian_filter(density,1.2))
    uv=np.column_stack([ (gaussian_filter(np.bincount(cells,weights=vel[:,k],minlength=nx*ny).reshape(ny,nx),1.2)/counts).ravel() for k in range(3)])
    height=gaussian_filter(height.reshape(ny,nx),.55).ravel()
    change=np.linalg.norm(vel-uv[cells],axis=1)
    return pos,vel,cells,height,uv,change
def allocate(n):
    p=np.zeros((n,3),dtype='f4');p[:,2]=-30
    return p,np.zeros_like(p),np.zeros(n,dtype='f4')
def use_slots(age,n):
    slots=np.flatnonzero(age<=0)
    if len(slots)>n:slots=rng.choice(slots,n,replace=False)
    return slots
def inside(p):
    return (abs(p[:,0])<4.6)&(abs(p[:,1])<3.88)
def write_pc2(stream,n):
    stream.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,n,1.,1.,frames))
def emit(file,p,life):
    p[life<=0,2]=-30.
    file.write(p.tobytes())
def simulate():
    air,u,life=allocate(sizes['mist'])
    foam,v,ttl=allocate(sizes['foam'])
    with (target/'mist.pc2').open('wb') as a,(target/'foam.pc2').open('wb') as b,(target/'transport.csv').open('w',newline='') as report:
        write_pc2(a,len(air));write_pc2(b,len(foam))
        w=csv.writer(report)
        w.writerow(['frame','airborne','falling','reentered','foam','mean_horizontal_foam_speed_m_s','traced_foam_path_m'])
        total_path=0
        for frame in range(1,frames+1):
            points=read('pp',frame,4)
            velocities=read('pVel',frame,3)
            pos,vel,cells,h,flow,shear=bed(points,velocities)
            speed=np.linalg.norm(vel,axis=1)
            # At large run-up, keep the foam current on the lower continuous layer.
            # The highest particle may belong to a breaking sheet far above it.
            slip = np.clip((frame-286)/21,0.,1.)
            current = flow
            waterline = h
            if slip > 0:
                under = points[:,2] < 2.38
                _,_,_,lower,drift_field,_ = bed(points[under],velocities[under])
                weight = slip*np.clip((h-lower-.18)/.54,0.,1.)
                waterline = h + weight*(lower-h)
                current = flow + weight[:,None]*(drift_field-flow)

            life-=step
            ttl-=step
            ids=np.flatnonzero(life>0)
            u[ids]*=1-.22*step
            u[ids,2]-=9.81*step
            air[ids]+=u[ids]*step
            ids_hit=ids[(air[ids,2]<=waterline[grid(air[ids])]+.018)&(u[ids,2]<0)]
            life[ids_hit]=0
            life[~inside(air)]=0
            floating=np.flatnonzero(ttl>0)
            local=grid(foam[floating])
            v[floating]=v[floating]*.35+current[local]*.65
            movement=v[floating,:2]*step
            foam[floating,:2]+=movement
            anchor=waterline[grid(foam[floating])]
            foam[floating,2]=.34*foam[floating,2]+.66*(anchor+.065)
            ttl[floating[(anchor<-.72)|(abs(anchor-foam[floating,2])>.25)]]=0
            ttl[~inside(foam)]=0
            drift=float(np.linalg.norm(movement,axis=1).mean()) if len(floating) else 0
            total_path+=drift
            # Capillary breakup and aeration respond only to measured local motion.
            active=(pos[:,2]>.05)&(abs(pos[:,0])<3.6)&(abs(pos[:,1])<3.68)
            exposed=pos[:,2]>=h[cells]-.035
            energy=np.maximum(0,vel[:,2]-.33)*.65+np.maximum(0,shear-.49)*.7
            weights=np.clip(energy,0,3)*np.minimum(1.0,speed/2.3)*active*exposed
            src=np.flatnonzero(weights>0)
            if len(src):
                n=min(2250,int(np.sum(weights)*.58))
                idx=use_slots(life,n)
                source=rng.choice(src,len(idx),p=weights[src]/weights[src].sum())
                air[idx]=pos[source]+random_disk(len(idx),.033)
                air[idx,2]+=.055
                spread=np.clip(speed[source,None]*.37,.22,2.1)
                u[idx]=vel[source]*.9+random_disk(len(idx),1)*spread
                u[idx,2]+=.65+np.minimum(1.5,energy[source])*.60
                life[idx]=rng.uniform(.42,1.22,len(idx))
            src=np.flatnonzero(exposed & (abs(pos[:,0])<4.) & (abs(pos[:,1])<3.75) &
                               (pos[:,2]>-.35) & ((shear>.44)|(np.abs(vel[:,2])>1.3)))
            if slip > 0:
                src = src[pos[src,2] <= waterline[cells[src]] + .35 + 6.*(1.-slip)]
            hit=ids_hit[inside(air[ids_hit])]
            splashes=np.concatenate((pos[rng.choice(src,min(1350,len(src)//4),replace=False)],air[hit[::2]]))
            ix=use_slots(ttl,len(splashes))
            foam[ix]=splashes[:len(ix)]+random_disk(len(ix),.037)
            address=grid(foam[ix])
            foam[ix,2]=waterline[address]+rng.uniform(.047,.092,len(ix))
            v[ix]=current[address]
            ttl[ix]=rng.uniform(.32,1.46,len(ix))
            emit(a,air,life);emit(b,foam,ttl)
            w.writerow([frame,int((life>0).sum()),int(((life>0)&(u[:,2]<0)).sum()),len(hit),int((ttl>0).sum()),round(drift/step,5),round(total_path,5)])
            if frame%16==0:
                a.flush();b.flush();report.flush()
                print(frame,'spray',int((life>0).sum()),'foam',int((ttl>0).sum()),'reentered',len(hit),flush=True)
simulate()
