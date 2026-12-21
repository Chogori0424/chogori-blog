"""用已发布的原始导出及复核包，生成文章全部编号图表。"""
import csv
import io
import json
import zipfile
import subprocess
import sys
from html import escape
from pathlib import Path
import numpy as np
from PIL import Image
import build_comparison as c

BASE = c.ROOT / 'public/uploads/cd-qq-apple-lossless'
OUT = BASE / 'charts'
OUT.mkdir(exist_ok=True)
V4, V5, FIRST = (zipfile.ZipFile(BASE / f) for f in ('data-v4.zip', 'data-v5.zip', 'measurements.zip'))


def rows(archive, name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode('utf-8-sig'))))


def records(archive, name):
    return list(map(json.loads, archive.read(name).splitlines()))


FILES = {r['id']: r for r in rows(V4, 'files.csv')}
EARLY = {r['ID']: r for r in rows(FIRST, 'files.csv')}
LATE = {r['id']: r for r in rows(V5, 'batch3/files.csv')}
PAIRS = records(V4, 'pairs.jsonl')
U1 = [r for r in records(V5, 'batch3/details.jsonl') if r['k'] == 'U1' and r['n']]
SILENCE = rows(FIRST, 'silence.csv')
HQ = {'first-love', 'automatic'}
LEGACY = {'H1', 'T1', 'B1', 'K1-compare', 'Faye'}
# 半开区间，剔除原导出中的轴、边框和抗锯齿边缘。保留原图内已有的参考线。
TRIPLE = [(143, 631), (682, 1170), (1221, 1709)]
DUAL = [(143, 896), (956, 1709)]
FULL = [(143, 1709)]
CROPS = {
    'H1': [(TRIPLE, 330, 648)],
    'K1-compare': [([(142,606), (697,1161), (1252,1716)], 264, 612)],
    'T1': [(TRIPLE, 330, 648), (DUAL, 879, 1179)],
    'B1': [(DUAL, 336, 679), (FULL, 875, 1110)],
    'Faye': [(DUAL, 324, 516), (FULL, 682, 851), (DUAL, 1011, 1203), (FULL, 1369, 1538)],
}
# 文件名、标题、专辑、封面、实测来源 ID
CHARTS = [
    ('H1','山丘','李宗盛  /  山丘','hill.jpg','H1-CD H1-QQ H1-AM'),
    ('Offsets','同一首歌，差在哪里？','陈奕迅  /  The Key','the-key.jpg',''),
    ('O-compare','橄榄树','齐豫  /  橄榄树','O-cover.webp','O-CD-01 O-AM-01 O-QQ-01'),
    ('T1','My Heart Will Go On','Titanic  /  原声版与周年版','titanic-1997.jpg','T1-QQ T1-AM97 T1-AM12'),
    ('U-compare','With or Without You','U2  /  The Joshua Tree','U-cover.webp','U-CD-03 U-AM-03 U-QQ-03'),
    ('first-love','First Love','宇多田光  /  First Love','first-love-cover.jpg','U1-04-AM U1-04-QQ'),
    ('automatic','Automatic','宇多田光  /  First Love','first-love-cover.jpg','U1-01-AM U1-01-QQ'),
    ('B-compare','释迦的预感','林生祥  /  大佛普拉斯','B-cover.webp','B-CD-09 B-AM-09'),
    ('T-compare','Stupid Pop Song','陶喆  /  STUPID POP SONGS','T-cover.webp','T-CD-01 T-AM-01 T-QQ-01'),
    ('Faye','亲爱  /  雾','王菲  /  是名王菲','faye.jpg','F7-QQ F7-AM'),
    ('B1','Come Together','The Beatles  /  Abbey Road','abbey-road.jpg','B1-QQ B1-AM'),
    ('F-compare','爱在西元前','周杰伦  /  范特西','F-cover.webp','F-CD-01 F-AM-01 F-QQ-01'),
    ('L2-compare','等 · Live','张学友  /  活出生命 Live 演唱会','L2-cover.webp','L2-CD-06 L2-AM-06 L2-QQ-06'),
    ('J-compare','冀西南林路行 · 全专辑','万能青年旅店  /  冀西南林路行','J-cover.webp','J-CD-01 J-N24F-01 J-AM-01'),
    ('W-compare','哪儿','王菲  /  浮躁','W-cover.webp','W-CD-03 W-AM-06 W-QQ-06'),
    ('K1-compare','主旋律','陈奕迅  /  The Key','the-key.jpg','K1-CD K1-AM K1-QQ'),
]
PLATFORM = {'AM':'Apple Music', 'QQ':'QQ 音乐', 'CD':'CD', 'N24F':'网易云 · 全长',
            'AM97':'Apple Music 1997', 'AM12':'Apple Music 2012'}
COL = {k: c.paint(getattr(c,k)) for k in ('TEXT','MUTED','CARD','BORDER','REF_LINE','QQ','AM','MASK_BG')}
TEXT, SUB, CARD, BORDER, LINE, GOLD, MINT, MASK = COL.values()
LEFT, RIGHT, W = c.MARGIN, c.RIGHT, c.SIZE[0]
PANEL = 905
HEIGHT = {'Faye': 2300, 'B1': 1420, 'T1': 1420, 'K1-compare': 1450}
PANES = {1: [(128, 2144)], 2: [(128,1024),(1248,1024)], 3: [(128,656),(872,656),(1616,656)]}
FONT = 32
TICK = 23
DOT = c.marker


def source(key):
    if key in EARLY:
        r = EARLY[key]
        bits, rate, seconds, loud = r['位深'], int(r['采样率Hz']), float(r['时长秒']), float(r['LUFS'])
        code = key.split('-')[1]
    else:
        r = LATE[key] if key in LATE else FILES[key]
        bits, rate = r['bits'], int(r['rate'])
        seconds = int(r['frames'])/rate
        loud = {'01': -8.5, '04': -11.0}[key.split('-')[1]] if key in LATE else float(r['LUFS'])
        code = key.split('-')[-1 if key in LATE else 1]
    if key == 'J-AM-01':
        seconds = sum(int(v['frames'])/int(v['rate']) for k,v in FILES.items() if k.startswith('J-AM-'))
    label = PLATFORM[code] + (' · 分轨' if key=='J-AM-01' else '')
    return (label, f'{bits} bit / {rate/1000:g} kHz', seconds, rate/2000, loud)


def clock(seconds):
    m,s = divmod(round(seconds),60)
    return f'{m}:{s:02d}'


def text(x,y,value,size=TICK,color=SUB,anchor='start',bold=False):
    output.append(f'<text x="{x}" y="{y+round(size*.36)}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(str(value))}</text>')


def rect(x,y,w,h,color=CARD,r=0,border='none'):
    output.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}" stroke="{border}"/>')


def line(x,y,x2,y2,color=LINE,weight=1):
    output.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{color}" stroke-width="{weight}" fill="none"/>')


def card(x,y,w,h):
    rect(x,y,w,h,CARD,c.RADIUS,BORDER)


def brand(x,y,name,h=32):
    if name.startswith('Apple'):
        output.append(f'<use href="#fd-am" x="{x}" y="{y-h/2}" width="{h*.75}" height="{h}" color="{TEXT}"/>')
        return x+round(h*.75)+13
    if name.startswith(('QQ','网易')):
        code = 'qq' if name.startswith('QQ') else 'netease'
        output.append(f'<use href="#fd-{code}" x="{x}" y="{y-h/2}" width="{h}" height="{h}"/>')
        return x+h+13
    return x


def header(title,album,cover,sources):
    im = Image.open(BASE / cover).convert('RGB')
    im.thumbnail((320,320), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    output.append(f'<image href="{c.data_url(buf.getvalue())}" x="{LEFT}" y="40" width="144" height="144" preserveAspectRatio="xMidYMid slice" clip-path="url(#fd-cover)"/>')
    text(LEFT+176,80,title,48 if len(title)>12 else 56,TEXT,bold=True)
    text(LEFT+176,149,album,29)
    if not sources or key=='Faye':
        text(RIGHT,85,'CD 起点为零帧' if not sources else '24 bit / 96 kHz',32,TEXT,'end',True)
        text(RIGHT,143,'正值表示延后，负值表示提前' if not sources else '双声道平均功率  /  4096 Hann',26,SUB,'end')
        return
    width = 424 if len(sources)==3 else 450
    end = RIGHT if len(sources)==3 else RIGHT-390
    for i,(name,_,sec,_,lufs) in enumerate(sources):
        x = end - (len(sources)-i)*(width+20)+20
        rect(x,76,width,72,CARD,36,BORDER)
        text(brand(x+21,112,name,18),112,name,22,TEXT)
        value = f'{sec:.3f} s' if key=='J-compare' else f'{lufs:.1f} LUFS'
        text(x+width-21,112,value,22,SUB,'end')
    if len(sources)==2:
        text(RIGHT,84,'4096 Hann  /  L/R Avg',27,TEXT,'end')
        text(RIGHT,137,'双声道平均功率',24,SUB,'end')


def cropboxes(sources,row):
    if key in CROPS:
        spans,y,end = CROPS[key][row]
        return [(a,y,b,end) for a,b in spans]
    if key in HQ:
        return [(105,252,749,506),(854,379 if key=='automatic' else 252,1498,506)]
    spans = [(89,742),(854,1507)] if len(sources)==2 else [(89,524),(581,1016),(1072,1507)]
    top = max(s[3] for s in sources)
    return [(a,255 if s[3]==top else 276,b,510) for (a,b),s in zip(spans,sources)]


def plot(box,x,y,w,h):
    # Only repeat source pixel rows/columns. Reject shrinking, padding or recolouring.
    a,b,d,e = box
    c.check(0<=a<d<=raw.width and 0<=b<e<=raw.height, 'Crop beyond export')
    pixels = np.asarray(raw.crop(box))
    ih,iw = pixels.shape[:2]
    c.check(iw<=w and ih<=h, 'Lossy scale')
    c.check_edges(pixels,key)
    rows,cols = np.arange(h)*ih//h, np.arange(w)*iw//w
    block = pixels[rows[:,None],cols]
    restored = block[np.unique(rows,return_index=True)[1][:,None],np.unique(cols,return_index=True)[1]]
    c.check(np.array_equal(restored,pixels), 'Pixel loss')
    c.raster(Image.fromarray(block),x,y)
    crops.append((box,(x,y,w,h)))


def grid(sources,top=214,height=404,row=0,peak=None):
    y = top+114
    bottom = y+height
    panes = PANES[len(sources)]
    limit = max(s[3] for s in sources)
    ticks = np.linspace(0,limit,5)
    for v in ticks:
        t = bottom-round(v/limit*height)
        label = f'{v:.2f}'.rstrip('0').rstrip('.') + (' kHz' if v==limit else '')
        text(107,t,label,20 if v==limit else TICK,SUB,'end')
        if v: output.append(DOT(128,t,'left'))
    for (x,w),box,(name,rate,sec,khz,_) in zip(panes,cropboxes(sources,row),sources,strict=True):
        card(x-16,top,w+32,height+176)
        line(x-15,top+86,x+w+15,top+86,BORDER)
        text(brand(x,top+43,name),top+43,name,FONT,TEXT,bold=True)
        text(x+w,top+43,rate,24,SUB,'end')
        ph = round(height*khz/limit)
        if ph<height:
            rect(x,y,w,height-ph,MASK)
            rect(x,y,w,height-ph,'url(#fd-stripe)')
            if height-ph>100:
                text(x+w//2,y+(height-ph)//2-20,'超出可表示频带',28,TEXT,'middle')
                text(x+w//2,y+(height-ph)//2+20,f'奈奎斯特上限  {khz:g} kHz',24,SUB,'middle')
            rect(x,bottom-ph-2,w,2,GOLD)
        plot(box,x,bottom-ph,w,ph)
        rect(x-1,y,1,height,SUB)
        rect(x,bottom,w,1,SUB)
        for i in range(5):
            px=x+round((w-1)*i/4)
            output.append(DOT(px,bottom,'origin' if not i else 'bottom'))
            text(px,bottom+32,clock(sec*i/4),TICK,SUB,'start' if not i else 'end' if i==4 else 'middle')
        if peak is not None:
            px = x+round(w*(peak+.5)/sec)
            output.append(f'<path fill="{GOLD}" d="M{px} {y-1}l-12 -18h24Z"/>')
    return bottom+62


def legend(y):
    if key in LEGACY:
        ticks = list(range(-150,0,20))
        stops = np.array([[6,9,19],[15,25,53],[37,47,111],[91,52,150],[179,60,139],[244,105,85],[255,183,82],[255,247,193]])
        colors = np.stack([np.interp(np.linspace(-150,-10,c.SCALE_W),ticks,t) for t in stops.T],axis=1).astype('uint8')
    else:
        ticks = [-145,-105,-65,-15]
        colors = c.colormaps['magma'](np.linspace(0,1,c.SCALE_W),bytes=True)[:,:3]
    x = (W-c.SCALE_W)//2
    c.raster(Image.fromarray(np.tile(colors[None],(c.SCALE_H,1,1))),x,y)
    text(x-26,y+8,'dBFS',TICK,SUB,'end')
    for v in ticks:
        px=x+round((v-ticks[0])/(ticks[-1]-ticks[0])*(c.SCALE_W-1))
        output.append(DOT(px,y+c.SCALE_H,'bottom'))
        text(px,y+39,v,22,SUB,'middle')


def table(title,head,body,note=''):
    card(LEFT,PANEL,RIGHT-LEFT,HEIGHT.get(key,1350)-PANEL-48)
    text(LEFT+40,957,title,FONT,TEXT,bold=True)
    cols = [164,760,1240,1700,2220]
    for i,row in enumerate([head]+body):
        y = 1032+i*70
        for j,v in enumerate(row):
            text(cols[j],y,v,25 if not i else 28,SUB if not i else TEXT,'end' if j else 'start')
        if i<len(body): line(LEFT+40,y+35,RIGHT-40,y+35,BORDER)
    if note: text(164,1333,note,26,MINT)


def summary():
    items = {
        'O-compare':[('QQ 音乐与 Apple Music','12 / 12 轨一致'),('对齐 CD 所需平移','546 帧'),('整碟重叠区','0 个差异值')],
        'W-compare':[('CD 曲序 · 仅供诊断','第 3 轨'),('两平台曲序','第 6 轨'),('双平台整轨一致','10 / 10 轨')],
        'L2-compare':[('两平台整轨一致','24 / 25 轨'),('《等》时长差','1.12 秒'),('《等》响度差','3.1 LU')],
    }[key]
    for i,(label,value) in enumerate(items):
        x=LEFT+i*744
        card(x,PANEL,688,397)
        text(x+44,1018,label,30,TEXT,bold=True)
        line(x+44,1090,x+644,1090,BORDER)
        text(x+44,1193,value,50,MINT,bold=True)


def silence():
    tracks = {r['ID']:r for r in SILENCE}
    if key=='K1-compare':
        body=[]
        for code in ['CD','AM','QQ']:
            r=tracks['K1-'+code]
            nums=[int(r[k]) for k in ('总帧数','开头全零帧','末尾全零帧')]
            lag=nums[1]-int(tracks['K1-CD']['开头全零帧'])
            body.append([PLATFORM[code],*[f'{v:,}' for v in nums],f'{lag:+d} 帧' if lag else '0 帧'])
        table('主旋律  ·  对齐前的首尾静音',['来源','原始总帧数','开头零帧','末尾零帧','相对 CD 起点偏移'],body,
              '对齐后，三版各有 12,898,896 帧有效音频，逐样本一致。')
        return
    card(LEFT,PANEL,RIGHT-LEFT,397)
    text(154,960,'首尾全零帧的分配',FONT,TEXT,bold=True)
    text(2240,960,'每份共 6,915 帧',26,SUB,'end')
    for x,label in [(682,'开头（帧）'),(2240,'结尾（帧）')]:
        text(x,1025,label,24,SUB,'end')
    for i,code in enumerate(['CD','QQ','AM']):
        r=tracks['H1-'+code]
        start,end=int(r['开头全零帧']),int(r['末尾全零帧'])
        c.check(start+end==6915,'Silence total mismatch')
        y=1084+i*76
        text(brand(158,y,PLATFORM[code]),y,PLATFORM[code],28,TEXT,bold=True)
        text(682,y,f'{start:,}',26,TEXT,'end')
        text(2240,y,f'{end:,}',26,TEXT,'end')
        cut=round(start*1310/6915)
        rect(735,y-15,cut,30,GOLD)
        rect(735+cut,y-15,1310-cut,30,MINT)


def offsets():
    data = rows(FIRST,'pairs.csv')
    tracks = [r for r in data if r['ID'].startswith('K') and r['ID'].endswith('CD-AM')]
    card(LEFT,214,RIGHT-LEFT,1088)
    text(160,272,'相同音乐起点相对 CD 的位置  /  帧',FONT,TEXT,bold=True)
    for x,s,col in [(1580,'Apple Music',MINT),(1970,'QQ 音乐',GOLD)]:
        rect(x,262,20,20,col,10)
        text(brand(x+36,272,s),272,s,26,TEXT)
    X=lambda lag: 600+(lag+16)*42
    for lag in range(-16,17,4):
        x=X(lag)
        text(x,359,lag,24,SUB,'middle')
        line(x,392,x,1082,SUB if lag==0 else LINE,2 if lag==0 else 1)
        output.append(DOT(x,1082,'origin' if lag==-16 else 'bottom'))
    line(X(-16),1082,X(16),1082,SUB)
    for i,r in enumerate(tracks):
        y=433+i*86
        text(165,y,r['曲名'],29,TEXT)
        for j,(src,color) in enumerate([('AM',MINT),('QQ',GOLD)]):
            row=next(t for t in data if t['ID']==f'K{i+1}-CD-{src}')
            lag=int(row['B相对A延后帧'])
            yy=y+22*j-11
            line(X(0),yy,X(lag),yy,color,4)
            rect(X(lag)-8,yy-8,16,16,color,8)
            text(2070+136*j,y,f'{lag:+d}' if lag else '0',26,TEXT,'middle')
    text(160,1160,'山丘',32,TEXT,bold=True)
    text(600,1160,'Apple Music 提前 658 帧（14.92 ms）',28,TEXT)
    text(1520,1160,'QQ 音乐提前 580 帧（13.15 ms）',28,TEXT)
    text(160,1240,'9 首曲目  ·  27 组两两比较  ·  去除首尾全零帧后，音乐区逐样本一致。',26)


def quantitative():
    # Keep each diagnostic in its measured units.
    if key in ('first-love','automatic'):
        same=key=='first-love'
        values=[(r['n'],r['length']*2/1e6 if same else r['res']) for r in U1 if (r['typ']=='A')==same]
        title='整轨相同的声道采样值数  /  百万' if same else '统一至 48 kHz 后的相对残差  /  dB'
        lo,hi,ticks = (0,90,[0,30,60,90]) if same else (-90,-50,[-90,-70,-50])
        unit='专辑曲序'
    elif key in ('B-compare','T-compare'):
        k=key[0]
        values=[(r['n'],r['gain']) for r in PAIRS if r['k']==k and r['n'] and r['a']==('CD' if k=='B' else 'AM')]
        title=('Apple Music 匹配 CD' if k=='B' else 'QQ 音乐匹配 Apple Music')+' 所需增益  /  dB'
        lo,hi,ticks=(-16,2,[-15,-10,-5,0]) if k=='B' else (-.7,0,[-.6,-.4,-.2,0])
        unit='专辑曲序'
    elif key=='J-compare':
        values=[json.loads(r[r.index('['):])[1][1]/48000 for r in V4.read('detail.txt').decode().splitlines() if r.startswith('J ') and '[' in r]
        title,unit='网易云 24 bit 全长版相对分轨拼接的偏移  /  秒','分轨中点 · 按曲序'
        lo,hi,ticks=-24,3,[-20,-10,0]
    elif key=='U-compare':
        values=next(r[4] for r in records(V4,'local.jsonl') if r[:4]==['U','AM','QQ',3])
        title,unit='QQ 音乐相对 Apple Music 的局部偏移  /  毫秒','Apple Music 时间（秒）'
        lo,hi,ticks=0,800,[0,250,500,750]
    else:
        values=[(int(r['CD_frame'])/44100,(int(r['target'])-int(r['CD']))/32768) for r in rows(V4,'F-events.csv')]
        title,unit='QQ 音乐与 CD 的单点差值  /  满幅','CD 时间（秒）'
        lo,hi,ticks=-.65,.5,[-.5,0,.5]
    card(LEFT,PANEL,RIGHT-LEFT,397)
    text(154,960,title,FONT,TEXT,bold=True)
    text(2244,960,unit,25,SUB,'end')
    left,right,top,bottom=238,2234,1029,1230
    Y=lambda v: bottom-round((v-lo)/(hi-lo)*(bottom-top))
    for tick in ticks:
        y=Y(tick)
        line(left,y,right,y,SUB if tick==0 else LINE)
        if y!=bottom: output.append(DOT(left,y,'left'))
        text(left-18,y,tick,TICK,SUB,'end')
    line(left,top,left,bottom,SUB)
    line(left,bottom,right,bottom,SUB)
    output.append(DOT(left,bottom,'origin'))
    def tick_at(x,v):
        if x!=left: output.append(DOT(x,bottom,'bottom'))
        text(x,1264,v,TICK,SUB,'middle')
    def point(x,y,color):
        c.check(top<=y<=bottom,'Point outside range')
        rect(x-6,y-6,12,12,color,6)
    step=(right-left)/len(values)
    if key in ('F-compare','U-compare'):
        span=source('F-CD-01' if key=='F-compare' else 'U-AM-03')[2]
        X=lambda t:left+round((right-left)*t/span)
        for t in range(0,int(span),50): tick_at(X(t),t)
        prev=None
        for t,v,*_ in values:
            x,y=X(t),Y(v if key=='F-compare' else v/44.1)
            if key=='F-compare': line(x,Y(0),x,y,GOLD,2)
            elif prev: line(*prev,x,y,MINT,3)
            point(x,y,GOLD if key=='F-compare' else MINT)
            prev=x,y
    elif key=='J-compare':
        for i,v in enumerate(values):
            x,y=left+step*(i+.5),Y(v)
            tick_at(x,i+1)
            line(x-step/2,y,x+step/2,y,MINT,3)
            if i: line(x-step/2,Y(values[i-1]),x-step/2,y,MINT,3)
            point(x,y,GOLD)
    else:
        base=Y(min(hi,0) if hi==0 or lo<=0<=hi else lo)
        for i,(n,v) in enumerate(values):
            x,y=left+step*(i+.5),Y(v)
            c.check(top<=y<=bottom,'Bar outside range')
            tick_at(x,f'{n:02}')
            rect(x-step*.31,min(base,y),step*.62,abs(y-base),MINT)
            if key in HQ: text(x,y-18,f'{v:.2f}',21,TEXT,'middle')


def compose():
    sources=[source(i) for i in ids.split()]
    header(title,album,cover,sources)
    if key=='Offsets':
        offsets()
        return
    if key=='Faye':
        for j,entry in enumerate(json.loads(FIRST.read('energy.json'))[:2]):
            track=entry['track']
            name=EARLY[track+'-AM']['曲名']
            peak=max(entry['seconds'],key=lambda s:s['fraction'])
            label=next(r['匹配后残差相对A_dB'] for r in rows(FIRST,'pairs.csv') if r['ID']==track+'-AM-QQ')
            row=[]
            for code in ('QQ','AM'):
                platform,fmt,sec,khz,lufs=source(track+'-'+code)
                row.append((platform,f'{name}  /  {lufs:.1f} LUFS',sec,khz,lufs))
            y=grid(row,214+970*j,300,j*2)
            detail=f"{clock(peak['second'])} 起一秒  /  占残差能量 {100*peak['fraction']:.1f}%"
            grid([(f'{name} · 匹配后残差  {float(label):.1f} dB',detail,sec,khz,0)],y+30,250,j*2+1,peak['second'])
        legend(2210)
        return
    grid(sources)
    legend(830)
    if key in ('T1','B1'):
        residuals=[]
        for ident,name in ([('T1-AM97-QQ','1997 原声版与 QQ 音乐'),('T1-AM12-QQ','2012 周年版与 QQ 音乐')] if key=='T1' else [('B1-AM-QQ','对齐时间和电平后的残差')]):
            r=next(r for r in rows(FIRST,'pairs.csv') if r['ID']==ident)
            val=r['匹配后残差相对A_dB']
            residuals.append((name,val if val=='完全抵消' else f'{float(val):.1f} dB',int(r['重合帧数'])/44100,22.05,0))
        grid(residuals,PANEL,315,1)
    elif key in ('K1-compare','H1'): silence()
    elif key in ('L2-compare','O-compare','W-compare'): summary()
    else: quantitative()


# 原文汇总表按专辑列出整轨相同、仅偏移或补零、仍有差异的曲目数。
ALBUMS = [
    ('活出生命 Live', 24, 0, 1),
    ('STUPID POP SONGS', 0, 0, 15),
    ('橄榄树', 12, 0, 0),
    ('The Joshua Tree', 0, 0, 11),
    ('浮躁', 10, 0, 0),
    ('范特西', 0, 0, 10),
    ('The Key', 1, 7, 0),
    ('是名王菲', 0, 0, 8),
    ('First Love', 7, 0, 0),
    ('山丘', 0, 1, 0),
    ('Titanic', 1, 0, 0),
    ('Abbey Road', 0, 0, 1),
]


def album_summary():
    totals = [sum(row[i] for row in ALBUMS) for i in range(1, 4)]
    c.check(totals == [55, 8, 46], 'Album counts differ from the published sample')
    labels = ['整轨相同', '仅偏移或补零', '仍有差异']
    colors = [MINT, 'var(--offset)', 'var(--difference)']
    details = '、'.join(labels) + '。' + '。'.join(
        f'{name}：{same}、{offset}、{other}' for name, same, offset, other in ALBUMS)
    output.append(f'<desc>{escape(details)}</desc>')
    output.append("""<style>
.fd-chart { --offset:#4868CC; --difference:#C26812 }
@media (prefers-color-scheme: dark) { .fd-chart { --offset:#9DB5FF; --difference:#FFC173 } }
</style>""")
    card(8, 8, 2384, 2284)
    text(brand(88, 145, 'QQ', 78), 145, 'QQ 音乐', 76, TEXT, bold=True)
    text(540, 145, '×', 64, SUB, 'middle')
    text(brand(630, 145, 'Apple', 78), 145, 'Apple Music', 76, TEXT, bold=True)
    text(2312, 145, '109 首', 76, TEXT, 'end', True)
    line(88, 266, 2312, 266, BORDER, 4)
    for x, label, color, count in zip([88, 820, 1690], labels, colors, totals):
        rect(x, 356, 48, 48, color, 24)
        text(x+76, 380, f'{label}  {count}', 60, TEXT)
    step = 42
    for i, (name, *counts) in enumerate(ALBUMS):
        y = 564 + 144*i
        text(88, y, name, 68, TEXT)
        x = 1080
        rect(x, y-26, 25*step, 52, BORDER, 10)
        for count, color in zip(counts, colors):
            if count:
                rect(x, y-26, count*step, 52, color)
                x += count*step
        text(2312, y, sum(counts), 68, TEXT, 'end', True)


if __name__=='__main__':
    subprocess.run([sys.executable, str(Path(c.__file__))],check=True)
    (OUT/'fear-dreams.svg').write_bytes((c.OUTPUT.parent/'comparison.svg').read_bytes())
    summary_title = 'QQ 音乐 × Apple Music · 109 首按专辑对照'
    output = c.start_svg(2300, summary_title, summary_title)
    album_summary()
    (OUT/'albums-109.svg').write_text('\n'.join(output+['</svg>']), encoding='utf-8')
    manifest={}
    for key,title,album,cover,ids in CHARTS:
        raw=Image.open(BASE/(key+'.png')).convert('RGB')
        crops=[]
        description = f"{title} ｜ {album} · 音源实测对比"
        output = c.start_svg(HEIGHT.get(key, 1350), description, description)
        c.svg = output
        if key=='J-compare':
            icon=c.data_url((c.ASSETS/'netease.png').read_bytes())
            output.append(f'<defs><symbol id="fd-netease" viewBox="0 0 32 32"><image href="{icon}" width="32" height="32"/></symbol></defs>')
        compose()
        xml='\n'.join(output+['</svg>'])
        c.ET.fromstring(xml)
        (OUT/(key+'.svg')).write_text(xml,encoding='utf-8')
        manifest[key]=crops
    (c.OUTPUT.parent/'chart-crops.json').write_text(json.dumps(manifest))
    print('Verified',sum(map(len,manifest.values()))+2,'spectrum crops across 17 figures')
