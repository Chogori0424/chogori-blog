"""Build the measured FEAR and DREAMS comparison, without synthesizing spectrum data."""
from pathlib import Path
from functools import lru_cache
import argparse
import io
import base64
from html import escape
from xml.etree import ElementTree as ET
import hashlib
import json
import os
import numpy as np
from matplotlib import colormaps
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
THEME = 'dark'
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--theme', choices=('dark', 'light'), default='dark')
    THEME = parser.parse_args().theme
OUTPUT = ROOT / 'output' / f'comparison-{THEME}.png'
ORIGINAL = ROOT / 'public/uploads/cd-qq-apple-lossless/fear-dreams.png'
SOURCE_BOXES = {'am': (105, 252, 749, 506), 'qq': (854, 379, 1498, 506)}
FONT = os.getenv('CJK_FONT', '/System/Library/Fonts/Hiragino Sans GB.ttc')
SIZE = (2400, 1350)
PALETTES = {
    'light': ('#FFFFFF', '#E7EEF7', '#C9D6E6', '#132138', '#41546D', '#BBCBDE',
              '#007A68', '#995300', '#52647D', '#D9E4F1', '#5E799B22'),
    'dark': ('#0B101B', '#121A2A', '#2A374B', '#F2F6FC', '#AABBD1', '#41536C',
             '#60DFBF', '#FFC177', '#8292AB', '#172235', '#8AA7CE24'),
}
BG, CARD, BORDER, TEXT, MUTED, REF_LINE, AM, QQ, VS, MASK_BG, STRIPE = PALETTES[THEME]
TITLE_LOGO, TITLE_GAP = 32, 14
PLATFORMS = [('am', 'Apple Music', AM), ('qq', 'QQ 音乐', QQ)]
# Reserve the same gutter at both outer edges; neither plot loses any columns.
OUTER_PAD, AXIS_GUTTER, AXIS_GAP = 12, 100, 16
MARGIN, GAP, RADIUS = OUTER_PAD + AXIS_GUTTER, 64, 28
RIGHT = SIZE[0] - MARGIN
MID = SIZE[0] // 2
CARD_W = (RIGHT - MARGIN - GAP) // 2
COVER, COVER_Y, COVER_R = 144, 40, 18
TITLE_X, TITLE_Y, ALBUM_Y = MARGIN + COVER + 32, 80, 150
BADGE_X, BADGE_Y, BADGE_W, BADGE_H = (816, 1312), 76, 416, 72
BADGE_PAD, LOGO, PARAM_Y = 26, 18, (84, 137)
SPEC_TOP, SPEC_RULE, SPEC_BOTTOM = 214, 300, 794
CARD_X = (MARGIN, MID + GAP//2)
PLOT_PAD = 16
PLOT_X, PLOT_Y, PW, PH = tuple(x + PLOT_PAD for x in CARD_X), 328, CARD_W - 2*PLOT_PAD, 404
LABEL_Y, TIME_Y = 257, 764
FREQ = (0, 12, 24, 36, 48)
TIME_DIVS, DOT_RADIUS, AXIS_WEIGHT = 4, 4, 1
DOT_SIZE = DOT_RADIUS*2 + 1
AXIS_X = PLOT_X[0] - DOT_SIZE - AXIS_GAP
BADGE_GAP, BAR_LABEL_PAD, SCALE_PAD = 14, 17, 26
LABEL_CLEARANCE = 4
LABEL_LIMITS = (-105, -85)
HATCH, HATCH_LINE, HATCH_GAP = 24, 2, 20
SCALE_W, SCALE_H, SCALE_Y, SCALE_LABEL = SIZE[0] - 2*(MARGIN + 48), 16, 830, 869
PANEL_TOP, PANEL_BOTTOM = 905, SIZE[1] - 48
PANEL_TITLE, PANEL_PAD = 963, 40
BAR_TOP, BAR_BASE, TRACK_Y = 1022, 1226, 1263
BAR_LEFT, BAR_RIGHT, BAR_WIDTH, VALUE_GAP = 104, 36, 29, 23
DB_MIN, DB_MAX, GUIDES = -130, -70, (-120, -100, -80)
BADGE_FILL, BADGE_TEXT = CARD, TEXT
BADGE_VALUE = MUTED
ICON_SHA = {
    'am': '154614e5b28005c4d916528449347400bc2dab200e93864e23211a91b41b481b',
    'qq': '5707df602d7ce88832e1c8e74dcbf4f031c458ddbcd997ac909af5f039e696f5',
}
TIME_OFFSETS = tuple(round((PW-1)*i/TIME_DIVS) for i in range(TIME_DIVS+1))
TYPE = dict(title=61, album=30, badge=24, lufs=24, vs=22, param=28, sub=24,
            platform=32, rate=26, axis=25, mask=28, scale=23, disc=32,
            legend=24, track=23, value=20)


def paint(color):
    return f'var(--fd{PALETTES[THEME].index(color)})'


def data_url(data, kind='png'):
    return f'data:image/{kind};base64,' + base64.b64encode(data).decode()


def raster(image, x, y):
    buf = io.BytesIO()
    image.save(buf, format='PNG')
    raw = buf.getvalue()
    with Image.open(io.BytesIO(raw)) as saved:
        check(saved.tobytes() == image.tobytes(), 'SVG image encoding mismatch')
    svg.append(f'<image x="{x}" y="{y}" width="{image.width}" height="{image.height}" '
               f'href="{data_url(raw)}" style="image-rendering:pixelated"/>')


def start_svg(height=SIZE[1], label="人神斗 · Live 双平台频谱和两碟残差对比",
              title="人神斗 · Live ｜ Apple Music 与 QQ 音乐"):
    def theme(name):
        return ';'.join(f'--fd{i}:{v}' for i, v in enumerate(PALETTES[name]))

    path = ET.parse(ASSETS / 'apple-music.svg').getroot()[0].attrib['d']
    qq = data_url((ASSETS / 'qq.png').read_bytes())
    return [f"""<svg xmlns="http://www.w3.org/2000/svg" class="fd-chart" width="{SIZE[0]}" height="{height}"
 viewBox="0 0 {SIZE[0]} {height}" role="img" aria-label="{escape(label)}">
<title>{escape(title)}</title>
<style>
.fd-chart {{ {theme('light')}; font-family:"Hiragino Sans GB","PingFang SC","Microsoft YaHei",sans-serif }}
@media (prefers-color-scheme: dark) {{ .fd-chart {{ {theme('dark')} }} }}
[data-theme="dark"] .fd-chart, .fd-chart[data-theme="dark"] {{ {theme('dark')} }}
[data-theme="light"] .fd-chart, .fd-chart[data-theme="light"] {{ {theme('light')} }}
</style>
<defs>
<symbol id="fd-am" viewBox="191 133 559 753"><path fill="currentColor" fill-rule="evenodd" d="{path}"/></symbol>
<symbol id="fd-qq" viewBox="0 0 92 92"><image href="{qq}" width="92" height="92"/></symbol>
<clipPath id="fd-cover"><rect x="{MARGIN}" y="{COVER_Y}" width="{COVER}" height="{COVER}" rx="{COVER_R}"/></clipPath>
<pattern id="fd-stripe" width="{HATCH}" height="{HATCH}" patternUnits="userSpaceOnUse">
<path d="M0 {HATCH}L{HATCH} 0" stroke="var(--fd10)" stroke-width="{HATCH_LINE}"/></pattern>
</defs>
<rect width="100%" height="100%" fill="var(--fd0)"/>"""]


def marker(x, y, side):
    """Clockwise exterior arcs on the screen, preserving all measured pixels."""
    r = DOT_RADIUS
    arc = {
        'left': f'M{x} {y+r}a{r} {r} 0 0 1 0 {-2*r}',
        'bottom': f'M{x+r} {y}a{r} {r} 0 0 1 {-2*r} 0',
        'origin': f'M{x+r} {y}a{r} {r} 0 1 1 {-r} {-r}L{x} {y}',
    }[side]
    return f'<path d="{arc}Z" fill="{paint(MUTED)}"/>'


class ChartPen:
    """Mirror shared geometry into both renderers."""
    def __init__(self, image):
        self.draw = ImageDraw.Draw(image)

    def textbbox(self, *args, **kwargs):
        return self.draw.textbbox(*args, **kwargs)

    def rounded_rectangle(self, box, radius, fill, outline=None, width=1):
        self.draw.rounded_rectangle(box, radius, fill, outline, width)
        x, y, r, b = box
        style = f'fill="{paint(fill)}" stroke="{paint(outline)}"' if outline else f'fill="{fill}"'
        svg.append(f'<rect x="{x}" y="{y}" width="{r-x}" height="{b-y}" rx="{radius}" {style}/>')

    def rectangle(self, box, fill):
        self.draw.rectangle(box, fill)
        x, y, r, b = box
        svg.append(f'<rect x="{x}" y="{y}" width="{r-x+1}" height="{b-y+1}" fill="{paint(fill)}"/>')

    def dot(self, x, y, side):
        r = DOT_RADIUS
        layer = Image.new('RGB', (2*r, 2*r), MUTED)
        # Test pixel centres so no part of the marker enters the data rectangle.
        yy, xx = np.mgrid[-r:r, -r:r] + .5
        visible = {'left': xx < 0, 'bottom': yy > 0, 'origin': (xx < 0) | (yy > 0)}
        mask = (xx**2 + yy**2 <= r*r) & visible[side]
        canvas.paste(layer, (x-r, y-r), Image.fromarray(mask))
        svg.append(marker(x, y, side))

    def line(self, box, fill, width=1):
        self.draw.line(box, fill, width)
        x, y, r, b = box
        svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{paint(fill)}" '
                   f'stroke-width="{width}" shape-rendering="crispEdges"/>')


def check(ok, message):
    if not ok:
        raise ValueError(message)


@lru_cache(None)
def font(role):
    return ImageFont.truetype(FONT, TYPE[role])


def text(x, y, value, role, color=TEXT, align='l', bold=False):
    value = str(value)
    if role in ('axis', 'scale', 'track'):
        bold, color = False, MUTED
    face = font(role)
    # Use one baseline for all scripts within the same row.
    baseline = y + round(TYPE[role] * .36)
    opts = dict(font=face, anchor=align+'s', stroke_width=int(bold))
    if role in ('badge', 'lufs', 'vs'):
        # Align the visible ink, not the font's ascender and descender metrics.
        bounds = pen.textbbox((0, 0), value, **opts)
        sample = Image.new('L', (bounds[2]-bounds[0], bounds[3]-bounds[1]))
        ImageDraw.Draw(sample).text((-bounds[0], -bounds[1]), value, 255, **opts)
        l, t, r, b = sample.getbbox()
        baseline = y - bounds[1] - (t+b)//2
        if align == 'r':
            x -= bounds[0]+r
        elif align == 'l':
            x -= bounds[0]+l
    a, b, c, d = pen.textbbox((x, baseline), value, **opts)
    check(0 <= a < c <= SIZE[0] and 0 <= b < d <= SIZE[1], 'Clipped label: ' + value)
    if role == 'value':
        pen.rectangle((a, b, c, d), CARD)
    anchor = {'l': 'start', 'm': 'middle', 'r': 'end'}[align]
    fill = paint(color)
    svg.append(f'<text x="{x}" y="{baseline}" font-size="{TYPE[role]}" '
               f'font-weight="{700 if bold else 400}" text-anchor="{anchor}" '
               f'fill="{fill}">{escape(value)}</text>')
    glyph = Image.new('L', (c-a, d-b))
    ImageDraw.Draw(glyph).text((x-a, baseline-b), value, fill=255, **opts)
    ink = np.asarray(glyph) > 0
    coverage[b:d, a:c] += ink
    canvas.paste(color, (a, b, c, d), glyph)
    labels.append((value, (a, b, c, d), np.asarray(canvas.crop((a, b, c, d))), ink))


def audit_text(result):
    used = np.count_nonzero(coverage)
    overlap = np.count_nonzero(coverage > 1)
    print(f'{len(labels)} labels, overlap: {overlap}/{used} ({overlap/used:.6%})')
    check(overlap == 0, 'Overlapping text')
    for value, box, original, ink in labels:
        saved = np.asarray(result.crop(box))
        check(np.array_equal(saved[ink], original[ink]), 'Occluded text: ' + value)


def rounded(box, fill=CARD, radius=RADIUS):
    pen.rounded_rectangle(box, radius, fill, outline=BORDER, width=1)


def logo(key, x, y, size=LOGO):
    path = ASSETS / (key + '.png')
    check(hashlib.sha256(path.read_bytes()).hexdigest() == ICON_SHA[key], 'Unknown brand asset')
    icon = Image.open(path).convert('RGBA')
    if key == 'am' and THEME == 'dark':
        # Use the official silhouette as a mask, leaving the badge untouched.
        alpha = icon.getchannel('A')
        icon = Image.new('RGBA', icon.size, 'white')
        icon.putalpha(alpha)
    icon = icon.crop(icon.getchannel('A').getbbox())
    icon = icon.resize((round(size * icon.width / icon.height), size), Image.Resampling.LANCZOS)
    check(icon.getbbox()[3]-icon.getbbox()[1] == size, 'Icon height mismatch')
    canvas.paste(icon, (x, y - size//2), icon)
    color = paint(TEXT)
    svg.append(f'<use href="#fd-{key}" x="{x}" y="{y-size//2}" width="{icon.width}" '
               f'height="{size}" color="{color}"/>')
    return icon.width


def header():
    cover = Image.open(ASSETS / 'cover.jpg').convert('RGB')
    check(cover.width == cover.height, 'Cover must be square')
    mask = Image.new('L', (COVER, COVER))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, COVER-1, COVER-1), COVER_R, 255)
    canvas.paste(cover.resize(mask.size, Image.Resampling.LANCZOS), (MARGIN, COVER_Y), mask)
    src = data_url((ASSETS / 'cover.jpg').read_bytes(), 'jpeg')
    svg.append(f'<image href="{src}" x="{MARGIN}" y="{COVER_Y}" width="{COVER}" '
               f'height="{COVER}" clip-path="url(#fd-cover)"/>')
    text(TITLE_X, TITLE_Y, '人神斗 · Live', 'title', bold=True)
    text(TITLE_X, ALBUM_Y, '陈奕迅  /  FEAR and DREAMS', 'album', MUTED)
    for x, (key, name, _) in zip(BADGE_X, PLATFORMS):
        pen.rounded_rectangle((x, BADGE_Y, x+BADGE_W, BADGE_Y+BADGE_H), BADGE_H//2, BADGE_FILL, outline=BORDER)
        cy = BADGE_Y + BADGE_H//2
        width = logo(key, x+BADGE_PAD, cy)
        text(x+BADGE_PAD+width+BADGE_GAP, cy, name, 'badge', BADGE_TEXT)
        text(x+BADGE_W-BADGE_PAD, cy, f"{meta[key]['lufs']:.1f} LUFS", 'lufs', BADGE_VALUE, 'r')
    text((sum(BADGE_X)+BADGE_W)//2, cy, 'vs', 'vs', VS, 'm')
    text(RIGHT, PARAM_Y[0], '4096 Hann  /  L/R Avg', 'param', TEXT, 'r')
    text(RIGHT, PARAM_Y[1], '双声道平均功率', 'sub', MUTED, 'r')


def check_edges(pixels, key):
    for edge in (pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]):
        check(not (np.all(edge == 0) or np.all(edge == 255)), f'{key}: black/white frame')


def read_plot(key):
    src = Image.open(ASSETS / f'raw_{key}_spec.png')
    check(src.format == 'PNG' and src.mode in ('RGB', 'RGBA'), 'Expected RGB(A) PNG')
    x0, y0, x1, y1 = meta[key]['box']
    check(0 <= x0 < x1 <= src.width and 0 <= y0 < y1 <= src.height, 'Crop outside image')
    crop = src.crop((x0, y0, x1, y1))
    if crop.mode == 'RGBA':
        check(crop.getchannel('A').getextrema() == (255, 255), 'Unexpected transparency')
    pixels = np.asarray(crop.convert('RGB'))
    check_edges(pixels, key)
    # Dark magma floor (#000003) is valid, even across an entire Nyquist row.
    check(hashlib.sha256(pixels.tobytes()).hexdigest() == meta[key]['rgb_sha256'],
          f'{key}: plot differs from verified measurement crop')
    if ORIGINAL.is_file():
        check(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == meta['source_sha256'],
              'Original measurement export changed')
        with Image.open(ORIGINAL) as original:
            check(np.array_equal(pixels, np.asarray(original.crop(SOURCE_BOXES[key]).convert('RGB'))),
                  'Crop mismatch against original export')
    return pixels


def place_plot(src, x, height):
    h, w = src.shape[:2]
    check(w <= PW and h <= height, 'Downsampling measurement pixels is forbidden')
    # Repeat whole rows/columns only. No interpolation, antialiasing or LUT mapping.
    rows = np.arange(height) * h // height
    cols = np.arange(PW) * w // PW
    block = src[rows[:, None], cols]
    y = PLOT_Y + PH - height
    raster(Image.fromarray(block), x, y)
    canvas.paste(Image.fromarray(block), (x, y))
    return (x, y, x+PW, y+height), src, rows, cols


def nyquist(x):
    half = PH//2
    stripes = Image.new('RGBA', (PW, half), MASK_BG)
    draw = ImageDraw.Draw(stripes)
    for i in range(-half, PW, HATCH):
        draw.line((i, half, i+half, 0), fill=STRIPE, width=HATCH_LINE)
    canvas.paste(stripes, (x, PLOT_Y), stripes)
    for fill in (paint(MASK_BG), 'url(#fd-stripe)'):
        svg.append(f'<rect x="{x}" y="{PLOT_Y}" width="{PW}" height="{half}" fill="{fill}"/>')
    cy = PLOT_Y + half//2
    text(x+PW//2, cy-HATCH_GAP, '超出可表示频带', 'mask', TEXT, 'm')
    text(x+PW//2, cy+HATCH_GAP, '奈奎斯特上限  24 kHz', 'sub', MUTED, 'm')
    pen.line((x, PLOT_Y+half-2, x+PW-1, PLOT_Y+half-2), QQ, 2)


def colorbar():
    lo, *_, hi = meta['dbfs']
    x = MID - SCALE_W//2
    colors = colormaps[meta['cmap']](np.linspace(0, 1, SCALE_W), bytes=True)[:, :3]
    canvas.paste(Image.fromarray(np.tile(colors[None], (SCALE_H, 1, 1))), (x, SCALE_Y))
    raster(canvas.crop((x, SCALE_Y, x+SCALE_W, SCALE_Y+SCALE_H)), x, SCALE_Y)
    text(x-SCALE_PAD, SCALE_Y+SCALE_H//2, 'dBFS', 'axis', MUTED, 'r')
    for db in meta['dbfs']:
        px = x + round((db-lo)/(hi-lo)*(SCALE_W-1))
        pen.dot(px, SCALE_Y+SCALE_H, 'bottom')
        text(px, SCALE_LABEL, db, 'scale', MUTED, 'm')


def spectra():
    for left in CARD_X:
        rounded((left, SPEC_TOP, left+CARD_W, SPEC_BOTTOM))
        pen.line((left+1, SPEC_RULE, left+CARD_W-1, SPEC_RULE), BORDER)
    check(PLOT_Y > SPEC_RULE and TIME_Y < SPEC_BOTTOM, 'Card spacing mismatch')
    # End each mark at the last pixel before the measured spectrum.
    # Flush outer edges keep the full measurement rectangle unobstructed.
    pen.rectangle((PLOT_X[0]-AXIS_WEIGHT, PLOT_Y, PLOT_X[0]-1, PLOT_Y+PH-1), MUTED)
    for freq in FREQ:
        y = PLOT_Y + round((1-freq/FREQ[-1])*PH)
        text(AXIS_X, y, '48 kHz' if freq == 48 else freq, 'scale' if freq == 48 else 'axis', MUTED, 'r')
        if freq:  # The first time tick already marks the shared origin.
            pen.dot(PLOT_X[0], y, 'left')
    proof = []
    for x, (key, name, _) in zip(PLOT_X, PLATFORMS):
        m = meta[key]
        icon_width = logo(key, x, LABEL_Y, TITLE_LOGO)
        text(x+icon_width+TITLE_GAP, LABEL_Y, name, 'platform', TEXT, bold=True)
        text(x+PW, LABEL_Y, f"{m['bits']} bit / {m['rate']//1000} kHz", 'rate', MUTED, 'r')
        if key == 'qq':
            nyquist(x)
        proof.append(place_plot(read_plot(key), x, PH*m['rate']//96000))
        pen.rectangle((x, PLOT_Y+PH, x+PW-1, PLOT_Y+PH+AXIS_WEIGHT-1), MUTED)
        for i, offset in enumerate(TIME_OFFSETS):
            px = x + offset
            t = round(m['frames']/m['rate']*i/TIME_DIVS)
            pen.dot(px, PLOT_Y+PH, 'origin' if i == 0 else 'bottom')
            align = 'l' if i == 0 else 'r' if i == TIME_DIVS else 'm'
            text(px, TIME_Y, f'{t//60}:{t%60:02}', 'axis', MUTED, align)
    colorbar()
    return proof


def disc(number, values):
    x = MARGIN + (number-1)*(CARD_W+GAP)
    rounded((x, PANEL_TOP, x+CARD_W, PANEL_BOTTOM))
    text(x+PANEL_PAD, PANEL_TITLE, f'Disc {number}', 'disc', bold=True)
    text(x+CARD_W-PANEL_PAD, PANEL_TITLE, f'统一至 48 kHz  ·  相对残差 (dB)  ·  仅标注 < {LABEL_LIMITS[0]} 或 > {LABEL_LIMITS[1]} dB', 'legend', MUTED, 'r')
    left, right = x+BAR_LEFT, x+CARD_W-BAR_RIGHT
    step = (right-left)/len(values)

    def level(v):
        return BAR_BASE - round((v-DB_MIN)/(DB_MAX-DB_MIN)*(BAR_BASE-BAR_TOP))

    for a, b in zip(GUIDES, GUIDES[1:]):
        expected = (a-b)*(BAR_BASE-BAR_TOP)/(DB_MAX-DB_MIN)
        check(abs(level(b)-level(a)-expected) < 1, 'Nonlinear residual guides')
    for v in (*GUIDES, DB_MIN):
        y = level(v)
        pen.line((left, y, right, y), REF_LINE if v in (-80, -100) else BORDER, 1)
        pen.dot(left, y, 'origin' if v == DB_MIN else 'left')
        text(left-BAR_LABEL_PAD, y, v, 'scale', MUTED, 'r')
    pen.rectangle((left-AXIS_WEIGHT, BAR_TOP, left-1, BAR_BASE), MUTED)
    pen.rectangle((left, BAR_BASE, right, BAR_BASE+AXIS_WEIGHT-1), MUTED)
    bars = []
    for i, v in enumerate(values):
        check(DB_MIN < v <= DB_MAX, 'Residual outside axis bounds')
        cx, y = round(left+(i+.5)*step), level(v)
        bars.append((cx-BAR_WIDTH//2, y, cx+BAR_WIDTH//2, BAR_BASE-1))
        pen.rectangle(bars[-1], AM)
        if v < LABEL_LIMITS[0] or v > LABEL_LIMITS[1]:
            text(cx + (5 if i == 0 else 0), y-VALUE_GAP, f'{v:.1f}', 'value', TEXT, 'm')
        pen.dot(cx, BAR_BASE, 'bottom')
        text(cx, TRACK_Y, f'{i+1:02}', 'track', MUTED, 'm')
    for x0, y0, x1, y1 in bars:
        check(not coverage[y0:y1+1, x0-LABEL_CLEARANCE:x1+1+LABEL_CLEARANCE].any(),
              'Residual label too close to bar')


def build():
    check([len(d) for d in meta['discs']] == [16, 15], 'Expected 16 + 15 tracks')
    a, q = meta['am'], meta['qq']
    check((a['rate'], q['rate'], a['bits'], q['bits']) == (96000, 48000, 24, 24), 'Format mismatch')
    check(a['frames'] == 2*q['frames'], 'Durations differ')
    check(meta['cmap'] == 'magma' and meta['dbfs'] == [-145, -105, -65, -15], 'Scale mismatch')
    header()
    proof = spectra()
    for i, values in enumerate(meta['discs'], 1):
        disc(i, values)
    OUTPUT.parent.mkdir(exist_ok=True)
    tmp = OUTPUT.with_suffix('.tmp.png')
    canvas.save(tmp)
    with Image.open(tmp) as result:
        check(result.size == SIZE, 'Incorrect PNG dimensions')
        audit_text(result)
        check(all(box[2]-box[0] == PW and box[3] == PLOT_Y+PH
                  for box, *_ in proof), 'Unequal spectrum width or baseline')
        for x, left in zip(PLOT_X, CARD_X):
            check(x-left == left+CARD_W-x-PW == PLOT_PAD, 'Unbalanced plot gutter')
        ticks = [np.asarray(result.crop((x, PLOT_Y+PH, x+PW, PLOT_Y+PH+DOT_SIZE)))
                 for x in PLOT_X]
        check(np.array_equal(*ticks), 'Time tick mismatch')
        for box, src, rows, cols in proof:
            actual = np.asarray(result.crop(box))
            check_edges(actual, box)
            check(np.array_equal(actual, src[rows[:, None], cols]), 'Changed spectrum pixels')
            restored = actual[np.unique(rows, return_index=True)[1][:, None],
                              np.unique(cols, return_index=True)[1]]
            check(np.array_equal(restored, src), 'Non-reversible pixel mapping')
    chart = '\n'.join(svg + ['</svg>'])
    ET.fromstring(chart)
    (OUTPUT.parent / 'comparison.svg').write_text(chart, encoding='utf-8')
    template = (ROOT / 'scripts/comparison-preview.html').read_text(encoding='utf-8')
    (OUTPUT.parent / 'comparison-preview.html').write_text(template.replace('<!-- chart -->', chart), encoding='utf-8')
    tmp.replace(OUTPUT)
    print('Verified both RGB crops and 31 tracks:', OUTPUT)


if __name__ == '__main__':
    meta = json.loads((ROOT / 'data/residuals.json').read_text(encoding='utf-8'))
    canvas = Image.new('RGB', SIZE, BG)
    svg = start_svg()
    pen = ChartPen(canvas)
    coverage = np.zeros(SIZE[::-1], dtype=np.uint16)
    labels = []
    build()
