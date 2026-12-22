"""Build a gravity-driven secondary spray cache from high, dispersing FLIP particles."""
import csv
import gzip
from pathlib import Path
import struct
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

root = Path(sys.argv[1]).resolve()
source = root / '03_cache' / 'main' / 'data'
out = root / '03_cache' / 'spindrift_main'
rng = np.random.default_rng(79222)
slots = 58000
step = .43 / 24
positions = np.zeros((slots,3), dtype='<f4')
velocities = np.zeros_like(positions)
age = np.zeros(slots, dtype='<f4')
positions[:,2] = -30

def particles(name, frame, columns):
    with gzip.open(source / f'{name}_{frame:04d}.uni') as handle:
        buf = handle.read()
    count, nx = struct.unpack_from('<ii', buf, 4)
    return np.frombuffer(buf, '<f4', offset=292).reshape(count,columns)[:,:3] * (12 / nx)

def cell(pos):
    x = np.clip(((pos[:,0]+6)*10).astype(int),0,119)
    y = np.clip(((pos[:,1]+4)*10).astype(int),0,79)
    return x + 120*y

with (out/'breakup.pc2').open('wb') as stream, (out/'breakup.csv').open('w',newline='') as stats:
    stream.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,slots,1.,1.,480))
    table = csv.writer(stats)
    table.writerow(['frame','born','airborne','falling','returned','escaped'])
    for frame in range(1,481):
        pos = particles('pp',frame,4) - np.array([6,4,1.6],dtype='f4')
        high = np.flatnonzero((pos[:,2]>1.12) & (abs(pos[:,0])<4.45) & (abs(pos[:,1])<3.72))
        live = np.flatnonzero(age>0)
        age[live] -= step
        velocities[live] *= 1-.39*step
        velocities[live,2] -= 9.81*step
        positions[live] += velocities[live]*step
        escaped = (abs(positions[live,0])>5.65) | (abs(positions[live,1])>4.65)
        # Only near-sea particles define re-entry. Overhead sheets do not swallow drops.
        lower = pos[(pos[:,2]<.64) & (pos[:,2]>-.9)]
        height = np.full(9600,-.65,dtype='f4')
        np.maximum.at(height,cell(lower),lower[:,2])
        height = gaussian_filter(maximum_filter(height.reshape(80,120),size=3),1).ravel()
        hit = (velocities[live,2]<0) & (positions[live,2]<=height[cell(positions[live])])
        age[live[hit|escaped]] = 0
        idx = []
        if len(high) and np.max(pos[high,2]) > 3.35:
            xyz = pos[high]
            flow = particles('pVel',frame,3)[high]
            speed = np.linalg.norm(flow,axis=1)
            # Exposed flanks and upward ejection feed the droplet pool.
            flank = np.clip((np.abs(xyz[:,1])-1.15)*.95,0,1)
            lift = np.clip((xyz[:,2]-1.45)/2.6,0,1)
            strength = lift*(.36+.64*flank)*np.clip((speed-.23)/1.5,0,1)
            n = min(2350,round(strength.sum()*.58))
            if n:
                free = np.flatnonzero(age<=0)
                idx = rng.choice(free,min(n,len(free)),replace=False)
                src = rng.choice(len(high),len(idx),p=strength/strength.sum())
                positions[idx] = xyz[src] + rng.normal(0,.052,(len(idx),3))
                scatter = np.minimum(speed[src,None]*.52+.34,2.15)
                velocities[idx] = flow[src]*.85 + rng.normal(size=(len(idx),3))*scatter
                velocities[idx,2] += .30
                age[idx] = rng.uniform(.87,1.43,len(idx))
        positions[age<=0,2] = -30
        stream.write(positions.tobytes())
        table.writerow([frame,len(idx),np.count_nonzero(age>0),
                        np.count_nonzero((age>0)&(velocities[:,2]<0)),hit.sum(),escaped.sum()])
        if frame%48 == 0: print(frame, np.count_nonzero(age>0), flush=True)

