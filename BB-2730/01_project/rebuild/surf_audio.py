"""Synthesize a stereo surf bed using the measured run-up and droplet flux."""
import wave, sys, csv
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.ndimage import gaussian_filter1d
from pathlib import Path
root=Path(sys.argv[1])
hz=48000
samples=20*hz
rng=np.random.default_rng(1717922)
def values(path,column):
    with path.open(encoding='utf8') as f:
        return np.array([float(row[column]) for row in csv.DictReader(f)])
def trace(a,attack,decay):
    out=np.empty(len(a))
    y=0
    for i,v in enumerate(a):
        y += (v-y)*(attack if v>y else decay)
        out[i]=y
    return np.interp(np.arange(samples)/hz,np.arange(480)/24,gaussian_filter1d(out,1.8))
table=root/'03_cache/spindrift_main/transport.csv'
runup=values(root/'08_preview/tests/main_runup.csv','face_z_p99_m')
up=gaussian_filter1d(np.maximum(0,np.gradient(gaussian_filter1d(runup,3))),2)
surge=trace(up/(np.max(up)+1e-5),.45,.065)
fall=trace(np.sqrt(values(table,'reentered')/1500),.31,.055)
foam=trace(values(table,'foam')/46000,.13,.04)
def band(lo,hi):
    x=sosfilt(butter(3,[lo,hi],btype='bandpass',fs=hz,output='sos'),rng.normal(size=samples))
    return x/x.std()
base=band(37,115)*(.095+.34*surge+.115*fall)+band(110,515)*(.047+.13*surge+.14*fall)
stereo=[]
for ch in range(2):
    slow=gaussian_filter1d(rng.uniform(.72,1.25,240),2)
    breeze=np.interp(np.arange(samples),np.linspace(0,samples,len(slow)),slow)
    channel=base*.82+band(64,380)*(.045+.125*surge+.104*fall)
    channel+=breeze*(band(360,1850)*(.025+.106*fall+.042*foam)+band(1700,7300)*(.008+.055*fall+.026*foam))
    stereo.append(channel)
audio=np.array(stereo).T
audio[:hz//2]*=np.linspace(0,1,hz//2)[:,None]
audio[-hz:]*=np.linspace(1,0,hz)[:,None]
pcm=np.rint(audio/np.max(np.abs(audio))*24100).astype('<i2')
with wave.open(str(root/'06_audio'/'Breaker_flux.wav'),'wb') as wav:
    wav.setnchannels(2)
    wav.setsampwidth(2)
    wav.setframerate(hz)
    wav.writeframes(pcm.tobytes())
print('Two channels, 48 kHz, samples per channel',len(pcm),'peak',int(np.abs(pcm).max()))
