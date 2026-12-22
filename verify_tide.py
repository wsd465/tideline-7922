"""BB-2730 independent offline audit. Python 3.11+ standard library. Pass the unpacked BB-2730 directory."""
from pathlib import Path
import hashlib,sys,gzip,struct,json,csv,math,time
root=Path(sys.argv[1]).resolve()
def verify():
 checks=(root/'SHA256SUMS.txt').read_text('utf8').splitlines()
 for line in checks:
  h,k=line.split('  ',1)
  with (root/k).open('rb') as f:
   if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise ValueError(k)
 print('SHA256 OK',len(checks),flush=True,file=sys.stderr)
 return len(checks)
def z99(case,frame):
 path=root/f'03_cache/{case}/mesh/fluid_mesh_{frame:04d}.bobj.gz'
 with gzip.open(path) as stream:
  n=struct.unpack('<i',stream.read(4))[0]
  z=sorted(12*z+2.2 for x,y,z in struct.iter_unpack('<fff',stream.read(12*n)) if -1.45<12*x<.45 and abs(12*y)<1.18 and 12*z+2.2>-.65)
 r=(len(z)-1)*.99;i=int(r)
 return round(z[i]+(r-i)*(z[i+1]-z[i]),4)
def trace(kind,start,end):
 base=root/'03_cache/spindrift_main'
 with (base/(kind+'.pc2')).open('rb') as file:
  tag,version,n,offset,step,count=struct.unpack('<12siiffi',file.read(32))
  assert tag.startswith(b'POINTCACHE2') and version==1 and count==480 and offset==1 and step==1
  assert n=={'mist':42000,'foam':46000,'breakup':58000}[kind]
  assert (base/(kind+'.pc2')).stat().st_size==32+12*n*count
  file.seek(32+12*n*(start-1))
  samples=[]
  for frame in range(start,end+1):
   points=list(struct.iter_unpack('<fff',file.read(12*n)))
   if frame==start:
    tracks={i:[p] for i,p in enumerate(points) if p[2]>-.5 and abs(p[1])<2.05 and -1.4<p[0]<1.6}
   else:
    for i in list(tracks):
     q=points[i];p=tracks[i][-1]
     if q[2]<-.6 or math.dist(p,q)>.26:del tracks[i];continue
     tracks[i].append(q)
  if kind=='foam':
   good={i:a for i,a in tracks.items() if all(.79<abs(p[1])<2.5 for p in a) and a[-1][0]>a[0][0]+.32 and max(abs(p[2]) for p in a)<1.0}
   key=lambda i:good[i][-1][0]-good[i][0][0]
  else:
   good={i:a for i,a in tracks.items() if all(a[j][2]<a[j-1][2] for j in range(1,len(a))) and a[0][2]>1.2 and max(abs(a[j][2]-2*a[j-1][2]+a[j-2][2]) for j in range(2,len(a)))<.006}
   key=lambda i:good[i][0][2]-good[i][-1][2]
  if not good:return None
  i=max(good,key=key)
  return dict(kind=kind,point_index_zero_based=i,first_frame=start,last_frame=end,qualified_paths=len(good),coordinates_m=[[round(v,4) for v in p] for p in good[i]])
report={'checksums':verify() if '--quick' not in sys.argv else 'not requested','runup':[]}
for f in (100,214,334):
 a,b=z99('main',f),z99('open_water',f)
 report['runup'].append([f,a,b,round(a-b,4)])
assert all(abs(row[3]-ref)<.002 for row,ref in zip(report['runup'],[1.35,2.0999,4.35]))
report['traces']=[trace('foam',183,195),trace('foam',335,347),trace('mist',345,357),trace('breakup',345,357)]
assert all(report['traces'])
with (root/'03_cache/spindrift_main/transport.csv').open() as f:
 rows=list(csv.DictReader(f));assert len(rows)==480
 report['reentry_events']=sum(int(row['reentered']) for row in rows)
 assert [int(row['frame']) for row in rows]==list(range(1,481))
 report['mist_returns_325_372']=sum(int(row['reentered']) for row in rows[324:372])
with (root/'03_cache/spindrift_main/breakup.csv').open() as f:
 rows=list(csv.DictReader(f))
 assert [int(row['frame']) for row in rows]==list(range(1,481))
 report['breakup_returns_325_372']=sum(int(row['returned']) for row in rows[324:372])
 assert report['mist_returns_325_372']>0 and report['breakup_returns_325_372']>0
print(json.dumps(report,ensure_ascii=False,indent=2))
