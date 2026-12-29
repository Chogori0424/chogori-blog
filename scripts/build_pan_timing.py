"""运行 python scripts/build_pan_timing.py 重绘冷启动时间线。依赖 Matplotlib 3.10 和 Noto Sans CJK。"""
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib as mpl
from matplotlib.figure import Figure

OUT = Path(__file__).resolve().parents[1] / 'public/uploads/baidu-pan-splash/timing.svg'
# 相对首次 /xep/getcfg 的启动时间（毫秒），不是请求持续时间。
EVENTS = [
    (0, '启动配置', '/xep/getcfg', 'config'),
    (60, '首条广告连接', 'api-v3.mentamob.com', 'ad'),
    (90, '穿山甲', 'api-access.pangolin-sdk-toutiao.com', 'ad'),
    (120, '优量汇', 'v2mi.gdt.qq.com', 'ad'),
    (340, '百度广告', 'mobads.baidu.com', 'ad'),
    (720, '开屏配置', '/buy/ad/conf', 'config'),
]
PALETTE = {
    'paper': ('#ffffff', '#15191f'),
    'ink': ('#162435', '#f2f5fa'),
    'muted': ('#506075', '#b6c3d3'),
    'rule': ('#d6dfe9', '#394452'),
    'axis': ('#8595aa', '#78879a'),
    'blue': ('#105bc4', '#82bcff'),
}
color = {key: pair[0] for key, pair in PALETTE.items()}
mpl.rcParams.update({'svg.fonttype': 'none', 'svg.hashsalt': 'pan', 'font.family': 'Noto Sans CJK JP'})
fig = Figure(figsize=(10, 680 / 72), dpi=72, facecolor=color['paper'])
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 720), ylim=(680, 0))
ax.set_axis_off()


def label(x, y, value, size=20, tone='ink', align='left', bold=False):
    ax.text(x, y, value, fontsize=size, ha=align, va='baseline',
            weight='bold' if bold else 'normal', color=color[tone])


def line(x1, y1, x2, y2, tone='rule', width=1.5):
    ax.plot([x1, x2], [y1, y2], lw=width, color=color[tone], clip_on=False)


def position(ms):
    return 210 + ms * 0.5


def point(x, y, kind):
    marker, tone = ('o', 'blue') if kind == 'ad' else ('D', 'ink')
    ax.scatter(x, y, marker=marker, s=300 if kind == 'ad' else 225,
               color=color[tone], edgecolors=color['paper'], linewidths=1.5, zorder=3)


first, last = EVENTS[1][0], EVENTS[-1][0]
label(28, 48, '百度网盘冷启动请求时间线', 31, bold=True)
label(692, 46, '20:58  /  Surge iOS', 21, 'muted', 'right')
line(28, 70, 692, 70)
label(28, 117, '首条广告连接比开屏配置早', 28, bold=True)
label(380, 117, f'约 {last-first} ms', 32, 'blue', bold=True)

label(28, 166, '请求', 20, 'muted')
label(692, 166, '发起 (ms)', 20, 'muted', 'right')
ticks = range(0, last + 1, 180)
for ms in ticks:
    label(position(ms), 166, str(ms), 20, 'muted', 'center')
line(28, 181, 692, 181)
for i, (ms, name, host, kind) in enumerate(EVENTS):
    y = 211 + 74 * i
    label(28, y + 8, name, 25, bold=True)
    label(28, y + 36, host, 22, 'muted')
    label(692, y + 8, str(ms), 25, align='right', bold=True)
    line(position(0), y, position(last), y, width=2)
    for tick in ticks:
        x = position(tick)
        line(x, y - 5, x, y + 5, 'axis')
    point(position(ms), y, kind)
line(28, 636, 692, 636)
label(28, 666, '首次 /xep/getcfg 为零点，精度约 10 ms', 20, 'muted')
for x, kind, name in [(455, 'config', '网盘配置'), (590, 'ad', '广告连接')]:
    point(x, 659, kind)
    label(x + 18, 666, name, 20, 'muted')

# 保留可选取文字，浏览器使用本地简体中文字体。固定主题由 Astro 路由生成。
buf = StringIO()
fig.savefig(buf, format='svg', metadata={'Date': None})
ns = 'http://www.w3.org/2000/svg'
ET.register_namespace('', ns)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
svg = ET.fromstring(buf.getvalue())
svg.remove(svg.find(f'{{{ns}}}metadata'))
svg.attrib.update(width='1440', height='1360', role='img', **{'aria-labelledby': 'title desc'})
for index, (tag, value) in enumerate([
    ('title', '百度网盘冷启动请求时间线'),
    ('desc', '菱形表示网盘配置，圆点表示广告连接。' + '，'.join(
        f'{name} {ms} 毫秒' for ms, name, _, _ in EVENTS) + '。'),
]):
    node = ET.Element(tag, id=tag)
    node.text = value
    svg.insert(index, node)
for node in svg.iter():
    if 'style' in node.attrib:
        style = node.get('style')
        for key, hex_code in color.items():
            style = style.replace(hex_code, f'var(--{key}, {hex_code})')
        node.set('style', style.replace("font-family: 'Noto Sans CJK JP'; ", ''))
css = svg.find(f'.//{{{ns}}}style')
css.text += '\ntext { font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif; font-variant-numeric: tabular-nums; }\n@media (prefers-color-scheme: dark) { svg {\n'
css.text += ''.join(f'  --{key}: {dark};\n' for key, (_, dark) in PALETTE.items()) + '} }\n'
ET.indent(svg)
ET.ElementTree(svg).write(OUT, encoding='utf-8')
