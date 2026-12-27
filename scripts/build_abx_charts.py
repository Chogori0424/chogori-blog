"""Regenerate article illustrations from a local ABX-5 directory (numpy, soundfile, Pillow)."""
import base64, csv, hashlib, io, math, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf
from PIL import Image

src = Path(sys.argv[1])
root = Path(__file__).resolve().parents[1]
out = root / 'public/uploads/abx-128'
out.mkdir(parents=True, exist_ok=True)
def rows(file):
    with (src / file).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

hashes = {r['文件']:r['SHA256'] for r in rows('核验/盲听校验.csv')}
def load(group, code):
    row, = [r for r in rows('核验/配对密钥.csv') if r['组号']==group]
    assert row['歌曲']=='在水一方 MQS'
    side, = [k for k in 'AB' if row[k]==code]
    key = f'盲听/{group}/{group}_{side}.wav'
    f = src / key
    assert hashlib.sha256(f.read_bytes()).hexdigest()==hashes[key]
    s = int(row['输出Hz'])
    x, rate = sf.read(f, start=171*s, frames=s*6)
    assert s==rate and x.shape==(s*6,2)
    return x

cd = load('G09','C')
mp = [load(g,b) for g,b in zip(['G09','G15','G03'],['128','256','320'])]
def pair(folder, ref):
    ab = [sf.read(p)[0] for p in sorted((src/'练习-在水一方 MQS'/folder).glob('*.wav'))]
    i, = [i for i,x in enumerate(ab) if np.array_equal(x[1000:-1000],ref[1000:-1000])]
    return ab[i],ab[1-i]

a,b = pair('S01',cd)
assert np.array_equal(b[1000:-1000],mp[0][1000:-1000])
hi,up = pair('S01-CD-HiRes',load('G31','H'))
log = (src/'日志/G01.txt').read_text(encoding='utf-8-sig')
scores=[int(x) for x in re.findall(r' : (\d+)/\d+\s*$',log,re.M)]
assert len(scores)==16 and scores[-1]==10
correct=np.diff([0]+scores)
def begin(height, title):
    global parts
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1600" height="{height*2}" viewBox="0 0 800 {height}"><title>{title}</title>',"""<style>
svg{font-family:"PingFang SC","Microsoft YaHei",sans-serif;--bg:#f3f6f5;--fg:#122f39;--sub:#465f67;--line:#ccdadb;--a:#08766c;--b:#af4422}
@media (prefers-color-scheme: dark) {svg{--bg:#101f29;--fg:#f1f5f7;--sub:#b0c8d3;--line:#344a54;--a:#53d5b6;--b:#ffa471}}
</style>""",'<rect width="100%" height="100%" rx="16" fill="var(--bg)"/>']
def txt(x,y,t,size=20,c='fg',bold=500,anchor='start'):
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{bold}" fill="var(--{c})">{t}</text>')
def line(x,y,u,v,c='line',w=1):
    parts.append(f'<path d="M{x} {y}L{u} {v}" fill="none" stroke="var(--{c})" stroke-width="{w}"/>')
def save(name):
    (out/name).write_text('\n'.join(parts+['</svg>']),encoding='utf8')
def tag(s,title):
    txt(36,42,s,18,'a',650)
    txt(36,87,title,32,'fg',700)
def wave(x,base,h,color,left=42,width=716):
    z=x[:len(x)//width*width].reshape(width,-1)
    d=''.join(f'M{left+j} {base-h*hi:.2f}V{base-h*lo:.2f}' for j,(lo,hi) in enumerate(zip(z.min(1),z.max(1))))
    parts.append(f'<path stroke="var(--{color})" d="{d}" stroke-width="1.15"/>')
begin(450,'ABX 盲听 · 128 kbps 与 CD')
txt(44,60,'听音随笔     /     ABX  01',20,'a',650)
txt(44,143,'128 kbps',68,'fg',750)
txt(384,141,'我听得出来吗？',44,'fg',700)
txt(46,191,'MP3    ×    CD 无损',24,'sub')
wave(a,297,161,'a')
wave(a-b,392,161,'b')
save(root / 'src/assets/abx-128.svg')
begin(320,'月亮代表我的心 · 16 次正式判断')
tag('01    /    《月亮代表我的心》     ·     128 kbps 与 CD','16 次判断，我答对了 10 次')
for j,c in enumerate(correct):
    x=55+j*46
    parts.append(f'<circle cx="{x}" cy="152" r="18" fill="var(--{"a" if c else "b"})"/>')
    path='M-9 0l6 6 12 -13' if c else 'M-6 -6l12 12M-6 6l12 -12'
    parts.append(f'<path transform="translate({x} 152)" d="{path}" stroke="var(--bg)" stroke-width="3.5" fill="none"/>')
    txt(x,201,j+1,17,'sub',500,'middle')
line(36,224,764,224)
txt(38,278,'正确率  62.5%',25,'a',650)
txt(763,277,'随机猜测也有 22.72% 的机会答对至少 10 次',20,'sub',500,'end')
save('result.svg')
begin(575,'在水一方 · 同一段声音相减')
tag('02    /    《在水一方》     ·     02:51 – 02:57','把两个版本对齐，再相减')
diff=a-b
rms=10*np.log10((diff**2).sum()/(a**2).sum())
peak=np.argmax(np.convolve((diff**2).mean(axis=1).reshape(-1,441).mean(1),np.ones(25),'same'))/100
print('difference',rms,peak)
for y,t,z,c in [(200,'CD 规格无损',a,'a'),(332,'MP3  128 kbps',b,'a'),(463,'两者的差值  /  未放大',diff,'b')]:
    txt(42,y-65,t,20,c,650)
    line(42,y,758,y)
    wave(z,y,92,c)
x=42+716*peak/6
line(x,144,x,495,'b',1.4)
txt(x+9,128,f'{peak:.2f} 秒',19,'b',650)
for j in range(7):txt(42+716*j/6,540,str(j)+' s',18,'sub',500,'middle')
save('null.svg')
def stft(x,s):
    # One-sided power per 25 Hz bin, normalized by window energy, stereo mean
    n=s//25
    w=np.hanning(n)
    f=np.lib.stride_tricks.sliding_window_view(x,n,axis=0)[::s//200]
    spec=np.abs(np.fft.rfft(f*w,axis=2))**2
    return spec[:,:,:-1].sum(axis=1)/(n*(w*w).sum())
def db(x):return 10*np.log10(np.maximum(x,1e-20))
def heatmap(data,y):
    colors=np.array([[9,17,37],[31,43,90],[27,101,141],[22,168,166],[176,223,162],[255,204,91],[255,250,217]])
    val=np.clip((data+115)/90,0,1)
    rgb=np.stack([np.interp(val,np.linspace(0,1,len(c)),c) for c in colors.T],-1)
    img=Image.fromarray(rgb.astype('uint8')).quantize(128,dither=Image.Dither.NONE)
    buf=io.BytesIO()
    img.save(buf,format='PNG',optimize=True)
    enc=base64.b64encode(buf.getvalue()).decode()
    parts.append(f'<image x="93" y="{y}" width="664" height="{201 if len(val)>1 else 13}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{enc}"/>')
begin(1230,'在水一方 · 三档 MP3 和 CD 规格的时频图')
tag('03    /    《在水一方》     ·     02:51 – 02:57','同一段六秒，四种音质')
txt(37,127,'频率（kHz）',18,'sub')
heatmap(np.linspace(-115,-25,512)[None,:],151)
for j in range(7):txt(93+664*j/6,141,str(-115+15*j),16,'sub',500,'middle')
txt(757,110,'每 25 Hz 平均功率（dBFS）',17,'sub',500,'end')
for i,(name,z) in enumerate(zip(['MP3   128 kbps','MP3   256 kbps','MP3   320 kbps','CD   16 bit / 44.1 kHz'],mp+[cd])):
    y=209+246*i
    txt(93,y-11,name,21,'fg',650)
    p=stft(z,44100)
    # Pool adjacent frequency bins using mean power, then apply one fixed scale.
    heatmap(db(p[:,:880].reshape(len(p),220,4).mean(axis=-1).T[::-1]),y)
    print(name,db(p[:,640:800].sum(1).mean()))
    for f in [0,8,16,22]:
        h=y+201*(1-f/22)
        txt(76,h+5,f,17,'sub',550,'end')
        if f==16:parts.append(f'<path d="M93 {h}h664" stroke="white" opacity=".65" stroke-dasharray="5 6"/>')
for j in range(7):txt(93+664*j/6,1182,str(j)+' s',18,'sub',500,'middle')
txt(93,1213,'白色虚线标出 16 kHz，四幅图共用同一色标。',17,'sub')
save('spectrum.svg')
begin(530,'在水一方 · CD 与 Hi-Res 的频谱')
tag('04    /    《在水一方》     ·     02:51 – 02:57','CD 与 Hi-Res 的高频差在哪？')
txt(81,133,'100 Hz 频带功率（dBFS）',17,'sub')
for x1,t,c in [(390,'24 bit / 96 kHz','a'),(582,'16 bit / 44.1 kHz','b')]:
    line(x1,127,x1+24,127,c,4)
    txt(x1+30,133,t,18,c,600)
for j in range(6):
    y=165+j*54
    line(80,y,755,y)
    txt(68,y+6,-20-30*j,16,'sub',500,'end')
for j in range(7):
    x1=80+675*j/6
    line(x1,165,x1,435)
    txt(x1,463,j*8,17,'sub',500,'middle')
for z,c in [(hi,'a'),(up,'b')]:
    spec=db(stft(z,96000).mean(0).reshape(-1,4).sum(1))
    coords=' '.join(f'{80+675*(i+.5)/480:.2f},{165+(-20-np.clip(s,-170,-20))*1.8:.2f}' for i,s in enumerate(spec))
    parts.append(f'<polyline fill="none" points="{coords}" stroke="var(--{c})" stroke-width="2.6"/>')
    print(c, spec.min(),spec.max(), spec[260])
x1=80+675*22.05/48
line(x1,165,x1,435,'sub')
txt(x1+9,199,'22.05 kHz',18,'sub')
txt(81,504,'两版均以 96 kHz 播放，曲线按六秒平均功率绘制。',17,'sub')
txt(755,504,'频率（kHz）',17,'sub',500,'end')
save('hires.svg')
