"""Read sampled geometry and draw time-synchronized cross sections with a shared scale."""
from pathlib import Path
import sys,os,csv,json,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1])
ff=sys.argv[2]
out=root/'08_preview'
d=out/'tests'
F=Path('C:/Windows/Fonts')
def font(file,size):return ImageFont.truetype(str(F/file),size)
head=font('msyhbd.ttc',34); body=font('msyh.ttc',19); bold=font('msyhbd.ttc',22)
num=font('consolab.ttf',23);small=font('consola.ttf',18)
ink='#e5f1ef';dim='#94acb3';mint='#68e0c6';orange='#ffc08c';line='#274452'
main,openwater=[np.load(d/(n+'_section.npz')) for n in ('main','open_water')]
def read(name):
    with open(d/(name+'_runup.csv')) as f:
        return [float(x['face_z_p99_m'] or 'nan') for x in csv.DictReader(f)]
a,b=read('main'),read('open_water')
peaks=json.loads((d/'main_peaks.json').read_text())
assert len(a)==len(b)==480
dif=[]
for p in peaks:
    k=p['frame']-1
    dif.append([k+1,round(k/24,3),a[k],b[k],round(a[k]-b[k],4)])
print('A/B',dif)
with (d/'comparison.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['frame','seconds','rock_z99_m','open_z99_m','delta_m'])
    w.writerows(dif)
canvas=Image.new('RGB',(1440,810),'#0b1c26')
draw=ImageDraw.Draw(canvas)
draw.text((44,25),'三道浪的撞击与回落',font=head,fill=ink)
draw.text((44,83),'同一水槽、入口和时间步。右侧撤去海蚀柱后独立重算。',font=body,fill=dim)
for j,(heading,col) in enumerate([('有柱  /  A',mint),('撤柱  /  B',orange)]):
    left=44+j*696
    draw.text((left,139),heading,font=bold,fill=col)
    draw.rectangle((left,185,left+652,495),fill='#102935')
    for z in [0,2,4,6]:
        top=round(438-z*39)
        draw.line((left+27,top,left+641,top),fill=line)
        draw.text((left+9,top-10),str(z),font=small,fill=dim)
    draw.rectangle((left+27+round((4.5-1.45)*67),187,left+27+round((4.5+.45)*67),492),outline='#3a6673',width=1)
draw.text((44,511),'中轴剖面  |Y| < 0.115 m     ·     方框标出迎浪区的 X 范围     ·     散点来自烘焙水面网格',font=body,fill=dim)
draw.text((44,555),'迎浪区高度  P99  /  m',font=bold,fill=ink)
draw.text((1055,558),'有柱',font=body,fill=mint)
draw.text((1185,558),'撤柱',font=body,fill=orange)
for y in [0,2,4,6]:
    line_y=round(733-y*22)
    draw.line((72,line_y,1388,line_y),fill=line)
    draw.text((48,line_y-10),str(y),font=small,fill=dim)
for sec in [0,4,8,12,16,20]:
    x=round(72+sec*65.8)
    draw.text((x,773),str(sec)+'s',font=small,fill=dim,anchor='mm')
for data,color in [(a,mint),(b,orange)]:
    line_pts=[(round(72+i*1316/479),round(733-v*22)) for i,v in enumerate(data) if np.isfinite(v)]
    draw.line(line_pts,fill=color,width=3)
for k,_,_,_,_ in dif:
    x=round(72+(k-1)*1316/479)
    draw.line((x,596,x,753),fill='#557380')
    draw.text((x+7,594),str(k),font=small,fill=ink)
proc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-s','1440x810','-framerate','24','-i','pipe:0','-c:v','libx264','-crf','17','-preset','fast','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'AB_runup.mp4')],stdin=subprocess.PIPE)
for i in range(1,481):
    frame=canvas.copy()
    paint=ImageDraw.Draw(frame)
    paint.text((1390,38),f'FRAME  {i:03d} / 480      {(i-1)/24:05.2f} s',font=num,anchor='ra',fill=ink)
    for j,(data,series,color) in enumerate([(main,a,mint),(openwater,b,orange)]):
        left=44+j*696
        paint.text((left+641,141),f'P99  {series[i-1]:5.3f} m',font=num,fill=color,anchor='ra')
        section=data[str(i)]
        x=np.round(left+27+(section[:,0]+4.5)*67).astype(int)
        y=np.round(438-section[:,1]*39).astype(int)
        paint.point(list(zip(x.tolist(),y.tolist())),fill=color)
        paint.point(list(zip(x.tolist(),(y+1).tolist())),fill=color)
        paint.point(list(zip((x+1).tolist(),y.tolist())),fill=color)
    x=round(72+(i-1)*1316/479)
    paint.line((x,592,x,753),fill='#e2ece9',width=2)
    if i in [row[0] for row in dif]:frame.save(d/f'AB_{i:04d}.png')
    proc.stdin.write(frame.tobytes())
proc.stdin.close()
if proc.wait()!=0: raise RuntimeError('Video encode failed')
