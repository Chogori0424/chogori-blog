from pathlib import Path
import json,numpy as np,soundfile as sf,hashlib
f=json.load(open(Path(__file__).with_name('index.json')))[0];i=f['L2-QQ-06'];x,r=sf.read(Path.home()/i['path'],dtype='int32')
assert hashlib.md5(x.view('u1').reshape(-1,4)[:,1:].tobytes()).hexdigest()==i['md5']
print(len(x),np.count_nonzero((x>>8)&255),x.size)
for ch in range(2):
 y=x[:len(x)//8192*8192,ch].reshape(-1,8192)/2**31
 p=(abs(np.fft.rfft(y*np.hanning(8192)))**2).sum(axis=0)
 h=np.fft.rfftfreq(8192,1/r)
 for l,u in [(16000,18000),(18000,20000),(20000,22050),(22050,24000)]:
  print(ch,l,u,10*np.log10(p[(h>=l)&(h<u)].sum()/p.sum()))
