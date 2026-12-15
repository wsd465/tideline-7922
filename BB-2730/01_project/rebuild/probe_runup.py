"""Read the untouched Mantaflow binary mesh streams; no render materials or particles."""
import sys,gzip,struct,json,csv,time
import numpy as np
from pathlib import Path
root=Path(sys.argv[1])
name=sys.argv[2]
folder=root/'03_cache'/name
out=root/'08_preview'/'tests'
out.mkdir(exist_ok=True,parents=True)
def mesh(i):
    f=folder/'mesh'/f'fluid_mesh_{i:04d}.bobj.gz'
    for k in range(360):
        if f.is_file():
            try:
                with gzip.open(f,'rb') as m:
                    n=struct.unpack('<i',m.read(4))[0]
                    pts=np.frombuffer(m.read(12*n),dtype='<f4').reshape(n,3)
                    return pts*12.0+np.array([0.,0.,2.2],dtype='f4')
            except (OSError,EOFError,struct.error,ValueError):
                pass
        time.sleep(4)
    raise RuntimeError(str(f))
rows=[]
cross=[]
with (out/(name+'_runup.csv')).open('w',newline='',encoding='utf-8') as handle:
    writer=csv.writer(handle)
    writer.writerow(['frame','seconds','face_z_p99_m','max_z_m','sample_vertices','above_1m','lee_z_p95_m'])
    for i in range(1,481):
        x,y,z=mesh(i).T
        # Include all exposed sheet and droplet vertices in the declared box.
        near=z[(x> -1.45)&(x<.45)&(np.abs(y)<1.18)&(z>-.65)]
        lee=z[(x>1.9)&(x<2.65)&(np.abs(y)<1.)&(z>-.75)]
        top=float(np.quantile(near,.99)) if len(near) else None
        data=(i,round((i-1)/24,5),round(top,4) if top is not None else '',round(float(z.max()),4),len(near),int((near>1.).sum()),round(float(np.quantile(lee,.95)),4) if len(lee) else '')
        writer.writerow(data)
        rows.append(top)
        mask=(np.abs(y)<.115)&(x>=-4.5)&(x<4.5)
        cross.append(np.column_stack([x[mask],z[mask]]))
        if i%80==0: print(name,i,flush=True)
a=np.array(rows,dtype=float)
peaks=[]
for start,end in [(62,143),(177,259),(292,383)]:
    idx=int(np.nanargmax(a[start-1:end]))+start
    peaks.append(dict(frame=idx,seconds=round((idx-1)/24,3),z_p99=round(float(a[idx-1]),4)))
print('Peaks',peaks,'empty frames',np.isnan(a).sum())
(out/(name+'_peaks.json')).write_text(json.dumps(peaks,indent=2),'utf8')
np.savez_compressed(out/(name+'_section.npz'),**{str(i+1):pts for i,pts in enumerate(cross)})
