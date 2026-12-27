"""从本地 ABX-5 目录重建文章插图。依赖 numpy、soundfile 和 Pillow。"""
import base64
import csv
import hashlib
import io
import math
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public/uploads/abx-128'
START, DURATION = 171, 6
FS = 44100
MARK = 2.28
SERIF = "Georgia,Times New Roman,Times,Songti SC,STSong,SimSun,serif"


def rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def recordings(src):
    """校验整曲散列和片段身份。练习片段含 10 ms 首尾淡变，匹配时略过。"""
    checks = src / '核验'
    hashes = {r['文件']: r['SHA256'] for r in rows(checks / '盲听校验.csv')}
    pairs = {r['组号']: r for r in rows(checks / '配对密钥.csv')}

    def read(group, code):
        row = pairs[group]
        assert row['歌曲'] == '在水一方 MQS'
        side, = [k for k in 'AB' if row[k] == code]
        key = f'盲听/{group}/{group}_{side}.wav'
        path = src / key
        assert hashlib.sha256(path.read_bytes()).hexdigest() == hashes[key]
        rate = int(row['输出Hz'])
        x, s = sf.read(path, start=START*rate, frames=rate*DURATION)
        assert s == rate and x.shape == (rate*DURATION, 2)
        return x

    def practice(folder, ref, other=None):
        files = sorted((src / '练习-在水一方 MQS' / folder).glob('*.wav'))
        a, b = [sf.read(p)[0] for p in files]
        assert a.shape == b.shape == ref.shape
        if not np.array_equal(a[1000:-1000], ref[1000:-1000]):
            a, b = b, a
        assert np.array_equal(a[1000:-1000], ref[1000:-1000])
        if other is not None:
            assert np.array_equal(b[1000:-1000], other[1000:-1000])
        return a, b

    cd = read('G09', 'C')
    mp = [read('G09', '128'), read('G15', '256'), read('G03', '320')]
    practice('S01-256', cd, mp[1])
    return mp + [cd], practice('S01', cd, mp[0]), practice('S01-CD-HiRes', read('G31', 'H'))


def db(power):
    return 10*np.log10(np.maximum(power, 1e-25))


def stft(x, rate):
    """双声道平均、单边功率，每个频点 25 Hz。帧中心从 20 ms 到 5.98 s。"""
    n = rate // 25
    window = np.hanning(n)
    # 44.1 kHz 时 5 ms 为 220.5 个样本，逐个起点取整以免偏移累积。
    count = round((len(x)-n)*200/rate) + 1
    starts = np.rint(np.arange(count)*rate/200).astype(int)
    frames = np.lib.stride_tricks.sliding_window_view(x, n, axis=0)[starts]
    power = (np.abs(np.fft.rfft(frames*window, axis=2))**2).sum(1)
    power /= n * np.sum(window**2)
    power[:, [0, -1]] *= .5
    return power[:, :-1]


def residual_stats(diff, reference):
    # 整段双声道差值的能量占比。DC 和奈奎斯特点只计一次。
    power = (np.abs(np.fft.rfft(diff, axis=0))**2).sum(1)
    power[1:-1] *= 2
    assert np.isclose(power.sum()/len(diff), (diff**2).sum())
    freq = np.fft.rfftfreq(len(diff), 1/FS)
    ratio = power[freq >= 16000].sum() / power.sum()
    level = db((diff**2).sum() / (reference**2).sum())
    energy = (diff**2).reshape(-1, 441, 2).mean((1, 2))
    start = np.convolve(energy, np.ones(25), 'valid').argmax() / 100
    print(f'差值电平 {level:.2f} dB，16 kHz 及以上占 {ratio:.4%}，能量最高的 250 ms 从 {start:.2f} s 开始')
    assert start <= MARK <= start + .25


STYLE = """<style>
svg{font-family:"Helvetica Neue",Arial,"PingFang SC","Microsoft YaHei",sans-serif;
--paper:#f8f8f4;--ink:#192932;--sub:#455861;--rule:#cdd4d2;--ref:#126373;--alt:#b14324}
@media (prefers-color-scheme: dark) {svg{
--paper:#111c23;--ink:#ecf2ef;--sub:#b3c3c8;--rule:#3c4b52;--ref:#76ced4;--alt:#ffa47c}}
text{font-variant-numeric:tabular-nums}
</style>"""


class Figure:
    def __init__(self, height, title, description, width=720):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{width*2}" height="{height*2}" viewBox="0 0 {width} {height}">',
            f'<title>{escape(title)}</title><desc>{escape(description)}</desc>', STYLE,
            '<rect width="100%" height="100%" fill="var(--paper)"/>'
        ]

    def text(self, x, y, value, size=21, color='ink', anchor='start', weight=400, extra=''):
        self.parts.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
                          f'font-weight="{weight}" fill="var(--{color})" {extra}>{escape(str(value))}</text>')

    def path(self, d, color='rule', stroke=1, extra=''):
        self.parts.append(f'<path d="{d}" fill="none" stroke="var(--{color})" stroke-width="{stroke}" {extra}/>')

    def rect(self, x, y, w, h, color):
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="var(--{color})"/>')

    def save(self, name):
        (OUT/name).write_text('\n'.join(self.parts + ['</svg>']) + '\n', encoding='utf8')


def polyline(x, y):
    return 'M' + ' '.join(f'{a:.2f},{b:.2f}' for a, b in zip(x, y))


def cover(x):
    """将六秒实测波形的短时包络沿圆周展开，从内到外由左声道逐渐过渡至右声道。"""
    fig = Figure(450, 'ABX 盲听', '《在水一方》六秒录音的左右声道包络绘成环形纹样。', 800)
    serif = f'font-family="{SERIF}"'
    fig.text(41, 70, '盲听实验', 26, 'ink', weight=550, extra=serif+' letter-spacing="5"')
    fig.path('M43 95H298', 'ink', 1.2)
    fig.parts.append(f'<text x="43" y="248" font-size="126" letter-spacing="1" {serif} fill="var(--ink)">AB'
                     '<tspan dx="5" font-style="italic" fill="var(--alt)">X</tspan></text>')
    fig.text(43, 347, '128 kbps MP3', 32, 'ink', weight=550)
    fig.text(44, 386, 'CD  16 bit / 44.1 kHz', 23, 'sub')
    fig.parts.append('<g transform="translate(619 224)">')
    # 圆周上的每个方向对应一个时间位置。保留原始起伏，作非线性径向缩放。
    n = 420
    amp = np.sqrt((x.reshape(n, -1, 2)**2).mean(1))
    amp = (.25*np.roll(amp,1,axis=0) + .5*amp + .25*np.roll(amp,-1,axis=0))
    amp /= amp.max()
    angle = np.linspace(-math.pi/2, 1.5*math.pi, n, endpoint=False)
    for i in range(48):
        k = i / 47
        env = (1-k)*amp[:, 0] + k*amp[:, 1]
        r = 59 + k*203 + np.sin(k*math.pi)*73*(env-.41)
        xx = np.rint(r*np.cos(angle)*4).astype(int)
        yy = np.rint(r*np.sin(angle)*4).astype(int)
        coords = ' '.join(f'{a},{b}' for a,b in zip(xx,yy))
        fig.path('M'+coords+'Z', 'ref' if i < 22 else 'ink', 4.4, 'transform="scale(.25)"')
    fig.parts.append('<circle r="47" fill="var(--alt)"/><circle r="12" fill="var(--paper)"/></g>')
    fig.save(ROOT / 'src/assets/abx-128.svg')


def results(src):
    log = (src / '日志/G01.txt').read_text(encoding='utf-8-sig')
    scores = [int(v) for v in re.findall(r' : (\d+)/\d+\s*$', log, re.M)]
    correct = np.diff([0] + scores)
    n, total = len(scores), scores[-1]
    assert (n, total) == (16, 10) and set(correct) == {0, 1}
    prob = [math.comb(n, k) / 2**n for k in range(n+1)]
    tail = sum(prob[total:])
    fig = Figure(508, '随机猜测时答对题数的分布',
                 '每题独立猜测，16 题中至少答对 10 题的概率为 22.72%。下方按时间列出实际作答。')
    fig.text(31, 48, '随机猜测下的答对题数', 25, weight=600)
    fig.text(688, 47, '每题猜对的概率为 ½', 20, 'sub', 'end')
    for pct in range(0, 21, 5):
        y = 285-10*pct
        fig.path(f'M81 {y}H689')
        fig.text(69, y+7, f'{pct}%', 19, 'sub', 'end')
    for k, p in enumerate(prob):
        x = 97 + k*36
        h = p*1000
        fig.rect(x-13, 285-h, 26, h, 'alt' if k >= total else 'ref')
        if k % 2 == 0:
            fig.text(x, 314, k, 20, 'alt' if k == total else 'ink', 'middle', 650 if k == total else 400)
    fig.path('M444 156V149H686V156', 'alt', 1.6)
    fig.rect(451, 80, 239, 66, 'paper')
    fig.text(565, 102, '至少答对 10 题', 21, 'alt', 'middle', 550)
    fig.text(565, 139, f'{tail:.2%}', 34, 'alt', 'middle', 600)
    fig.path('M31 345H689')
    fig.text(31, 388, '实际作答　10 / 16', 23, weight=600)
    for x, label, yes in [(511, '答对', 1), (627, '答错', 0)]:
        fig.text(x+19, 388, label, 20, 'sub')
        fig.parts.append(f'<circle cx="{x}" cy="381" r="8" stroke="var(--ink)" stroke-width="2" '
                         f'fill="var(--{"ink" if yes else "paper"})"/>')
    for j, yes in enumerate(correct):
        x = 45+j*42
        fig.parts.append(f'<circle cx="{x}" cy="429" r="10" stroke="var(--ink)" stroke-width="2" '
                         f'fill="var(--{"ink" if yes else "paper"})"/>')
        fig.text(x, 474, j+1, 19, 'sub', 'middle')
    fig.save('result.svg')


def waveform(ref, coded):
    fig = Figure(748, '《在水一方》两版波形及差值',
                 '上方三条波形以相同的线性比例绘制。下方为 2.280 秒起左声道 2 毫秒局部波形。')
    diff = ref - coded
    residual_stats(diff, ref)
    x0, width = 45, 630
    mark = x0 + width*MARK/DURATION
    for i, (label, z, color) in enumerate([('CD 规格', ref, 'ref'), ('MP3  128 kbps', coded, 'alt'),
                                             ('两版相减', diff, 'ink')]):
        base = 105 + i*143
        fig.text(x0, base-58, label, 23, color, weight=600)
        fig.path(f'M{x0} {base}h{width}', 'rule')
        # 每个时间格同时保留左右声道的最大、最小值，完整覆盖整段。
        blocks = z.reshape(width*2, -1)
        upper = base-108*blocks.max(1)
        lower = base-108*blocks.min(1)
        t = x0 + (np.arange(len(blocks))+.5)/2
        d = polyline(np.r_[t,t[::-1]], np.r_[upper,lower[::-1]])+'Z'
        fig.parts.append(f'<path d="{d}" fill="var(--{color})" stroke="var(--{color})" stroke-width=".65"/>')
    fig.text(675, 47, '02:51 – 02:57', 21, 'sub', 'end')
    fig.text(mark, 47, '2.28 s', 21, 'ink', 'middle', 550)
    fig.path(f'M{mark} 57V418', 'ink', 1.4, 'stroke-dasharray="4 4"')
    for i in range(7):
        x = x0 + width*i/6
        fig.path(f'M{x} 416v8', 'sub')
        fig.text(x, 450, f'{i} s', 19, 'sub', 'middle')
    fig.path('M30 475H690')
    fig.text(36, 518, '左声道局部放大', 24, weight=600)
    fig.text(683, 517, '2.280 – 2.282 s', 21, 'sub', 'end')
    for i, label in enumerate(['0.2', '0', '−0.2']):
        y = 562+i*67
        fig.path(f'M87 {y}H681')
        fig.text(74, y+6, label, 19, 'sub', 'end')
    start = round(FS*MARK)
    for z, c, w in [(ref, 'ref', 3.4), (coded, 'alt', 1.75)]:
        data = z[start:start+math.floor(.002*FS)+1, 0]
        x = 87+np.arange(len(data))*594/(.002*FS)
        fig.path(polyline(x, 629-335*data), c, w, 'stroke-linejoin="round"')
    fig.save('null.svg')


def heatmap(fig, data, x, y, width, height):
    # 固定色标。所有图都使用同一份调色板，不逐图拉伸或自动调色。
    colors = np.array([(10,17,30), (24,40,65), (30,73,98), (45,114,125),
                       (105,160,151), (195,186,133), (247,201,112), (255,233,176), (255,254,235)])
    levels = np.clip(np.rint((data+115)*127/90), 0, 127).astype('uint8')
    palette = np.stack([np.interp(np.arange(128), np.linspace(0,127,len(c)), c) for c in colors.T], 1)
    image = Image.fromarray(levels)
    image.putpalette(palette.astype('uint8').tobytes())
    buf = io.BytesIO()
    image.save(buf, format='PNG', optimize=True)
    enc = base64.b64encode(buf.getvalue()).decode()
    fig.parts.append(f'<image x="{x:g}" y="{y}" width="{width:g}" height="{height}" '
                     f'preserveAspectRatio="none" xlink:href="data:image/png;base64,{enc}"/>')


def spectra(tracks):
    fig = Figure(1354, '同一段录音的四种编码规格',
                 '从上到下为三种码率的 MP3 和 CD 规格无损版。四幅时频图共用色标，虚线为 16 kHz。')
    left, width, height = 72, 612, 226
    fig.text(31, 46, '频率（kHz）', 21, 'sub')
    fig.text(685, 46, '每 25 Hz 的平均功率（dBFS）', 20, 'sub', 'end')
    heatmap(fig, np.linspace(-115,-25,512)[None,:], left, 71, width, 15)
    for j in range(7):
        fig.text(left+width*j/6, 114, f'−{115-15*j}', 19, 'sub', 'middle')
    levels = []
    names = ['MP3  128 kbps', 'MP3  256 kbps', 'MP3  320 kbps', 'CD  16 bit / 44.1 kHz']
    for j, (name, track) in enumerate(zip(names, tracks)):
        p = stft(track, FS)
        level = db(p[:,640:800].sum(1).mean())
        levels.append(level)
        y = 183 + 296*j
        fig.text(left, y-16, name, 23, weight=600)
        fig.text(684, y-16, f'16–20 kHz  ·  {level:.1f} dBFS'.replace(' -', ' −'), 20, 'sub', 'end')
        # 4 个相邻频点按功率平均。首尾各留 17.5 ms，对齐实际分析窗中心。
        values = db(p[:,:880].reshape(len(p), 220, 4).mean(-1).T[::-1])
        pad = width*.0175/DURATION
        heatmap(fig, values, left+pad, y, width-2*pad, height)
        for freq in [0, 8, 16, 22]:
            v = y+height*(1-freq/22)
            fig.text(57, v+6, freq, 19, 'sub', 'end', 600 if freq == 16 else 400)
            if freq == 16:
                fig.parts.append(f'<path d="M{left+pad} {v}h{width-2*pad}" stroke="white" '
                                 'stroke-width="1.3" opacity=".82" stroke-dasharray="5 6"/>')
        for sec in range(7):
            fig.path(f'M{left+width*sec/6:g} {y+height}v6', 'sub')
    for sec in range(7):
        fig.text(left+width*sec/6, 1331, f'{sec} s', 20, 'sub', 'middle')
    print('16–20 kHz 各版本电平', np.round(levels, 2), '相对 CD', np.round(levels-levels[-1], 2))
    fig.save('spectrum.svg')


def hires(original, converted):
    fig = Figure(516, 'CD 规格与 Hi-Res 的六秒平均频谱',
                 '同源音频统一在 96 kHz 下比较。虚线表示 CD 规格版，实线表示 24 bit / 96 kHz 原版。')
    fig.text(32, 44, '每 100 Hz 的功率（dBFS）', 21, 'sub')
    fig.text(686, 44, '频率（kHz）', 21, 'sub', 'end')
    left, width = 92, 580
    for j in range(6):
        y = 84+312*j/5
        fig.path(f'M{left} {y}h{width}')
        fig.text(76, y+7, f'−{20+40*j}', 19, 'sub', 'end')
    for j in range(7):
        x = left+width*j/6
        fig.path(f'M{x:g} 84V396')
        fig.text(x, 428, j*8, 20, 'sub', 'middle')
    # 使用全量程显示降采样滤波器的阻带，避免将两条曲线强行截平。
    x = left+width*22.05/48
    fig.path(f'M{x:g} 84V396', 'sub', 1.35, 'stroke-dasharray="3 4"')
    fig.text(x+13, 118, '22.05 kHz', 21, 'ink')
    for track, color, weight, dash, label, pos in [
        (original, 'ref', 3.7, '', '24 bit / 96 kHz', 101),
        (converted, 'alt', 2.6, 'stroke-dasharray="8 4"', '16 bit / 44.1 kHz', 389),
    ]:
        power = db(stft(track,96000).mean(0).reshape(-1,4).sum(1))
        assert -220 < power.min() and power.max() < -20
        px = left + width*(np.arange(len(power))+.5)/len(power)
        py = 84 + (-20 - power)*312/200
        fig.path(polyline(px,py), color, weight, f'stroke-linejoin="round" {dash}')
        fig.path(f'M{pos} 473h46', color, weight+1, dash)
        fig.text(pos+60, 480, label, 22, color, weight=550)
    fig.save('hires.svg')


def main(src):
    OUT.mkdir(parents=True, exist_ok=True)
    tracks, clips, hd = recordings(src)
    cover(clips[0])
    results(src)
    waveform(*clips)
    spectra(tracks)
    hires(*hd)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
