# 《人神斗 · Live》实测图排版与复核

在项目根目录或审查包解压目录执行以下命令。需要 Python 3.10 以上版本。实测环境为 Python 3.15、Pillow 13.0、NumPy 2.5.5 和 Matplotlib 3.11.2。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow numpy matplotlib
.venv/bin/python scripts/build_comparison.py
```

默认使用 macOS 的冬青黑体。其他系统可在运行前设置 `export CJK_FONT="/path/to/NotoSansCJKsc-Regular.otf"`。字体不同会影响文字宽度。构建过程中不联网，输出为 `output/comparison-dark.png`，2400 × 1350 像素、RGB、无损 PNG。运行前后都不会修改站内文章或已发布的图。

## 数据来源

工作区原先没有单独的两张频谱 PNG。随包的两份输入是从陈奕迅补测原图 E.png 直接截取的带轴区域。该原图与站内 `public/uploads/cd-qq-apple-lossless/fear-dreams.png` 字节一致，SHA-256 为 `86058ba0dcdd5220e50b4a1095b117a4a79a716012cafb526906915802dde69d`。未使用 AI 图像、截图或重绘频谱。图中原有的时间和频率分辨率受这份实测导出图限制。

所有矩形按 Pillow 规则记录，左上角包含，右下角不包含。

| 输入 | 在原图中的截取框 | 输入内有效绘图区 | 有效像素 |
| --- | --- | --- | --- |
| assets/raw_am_spec.png | (0,117,787,554) | (105,135,749,389) | 644 × 254 |
| assets/raw_qq_spec.png | (749,117,1536,554) | (105,262,749,389) | 644 × 127 |

- `assets/cover.jpg` 是站内 fear-dreams-cover.jpg 的副本。透明图标 `assets/am.png` 和 `assets/qq.png` 分别取自 [Apple Music 官网黑色音符 SVG](https://music.apple.com/assets/favicon/favicon.svg?v=2)及 QQ 音乐官网标志。封面和图标缩放与测量像素分开处理。
- `data/residuals.json` 的 discs 数组取自站内 `data-v5.zip` 的 `batch3/pairs.csv`。读取 k 为 E1、E2 且 n 大于 0 的 res 字段，按曲号排列，排除整碟汇总行。采样率、位深和帧数来自 files.csv 的 E1-03-AM 和 E1-03-QQ。综合响度按 E.png 原标签录入，未重新测量。
- 两图时长均为 304.4667 秒，时间刻度按原脚本四等分并四舍五入到秒。共享色标依据 batch3/charts.py 的 magma 色表，范围为 −145 至 −15 dBFS，中间刻度 −105 与 −65 dBFS 按实际数值定位。Matplotlib 只生成色标，不映射频谱颜色。

## 验证与调整

1. 文件开头集中设置尺寸、边距、字号、坐标范围、刻度和颜色。输入裁切框、RGB 摘要与曲目数据保存在 JSON。更换导出图需复核实际轴线位置和原图摘要，不能仅修改文件名。
2. 脚本拒绝越界、透明图层、整行或整列纯黑纯白外框及摘要不符的输入。原色阶最低值 #000003 是实测底色，保留 QQ 顶部这一行。随包原图存在时还会交叉核对源文件摘要及有效区域的全部 RGB 值。
3. 仅按整数索引重复原有行列，分别铺至 1024 × 404 和 1024 × 202。禁止下采样、插值、平滑、调色和覆盖测量区域。右图 24 kHz 上方的斜纹和上限线位于无数据区。导出后回读 PNG，逐像素核对，再逆向去重恢复原图核对。任一不一致即报错，保留上次成功的文件。
4. 两碟均用 −130 至 −70 dB 的纵轴。柱高以原始浮点值计算，标签显示一位小数。最低点 −115.71417 dB 对应约 49 像素的柱高，没有人为设定最低柱高。数据超出纵轴或曲数不符时停止导出。

## 定稿排版与导出检查

- 左右卡片各有独立标题栏。两侧频谱显示区均为 1024 × 404 像素，从 y=328 到 y=731。24 kHz 和 0 kHz 对应边界 y=530 和 y=732。共享色标宽 2080 像素，中心位于画布中线 x=1200。
- 标题和正文统一使用 CJK_FONT 字体，按字号设置基线。Apple Music 使用独立透明音符。旧版 Apple 标志不再使用。
- 两碟均按 3.4 像素/dB 映射。−80、−100 和 −120 dB 参考线位于 y=1056、1124 和 1192。保留全部 31 根柱子，仅当原始值高于 −85 或低于 −105 dB 时显示一位小数标签。检查文字与柱体横向留白至少 4 像素。
- 脚本为每段文字记录独立字形蒙版，包含抗锯齿像素。重叠率为至少两个蒙版共同覆盖的像素数除以所有蒙版覆盖的像素并集大小。保存临时 PNG 后回读，逐段验证文字像素没有被后绘制的内容遮挡。文字越界、重叠、遮挡、柱体间距不足或频谱不符时停止，不覆盖成品。

## 定稿标志与对齐

- assets/apple-music.svg 为 Apple Music 官方站点的 mask-icon 原文件。am.png 由此文件透明栅格化并裁去空白。浅色下使用白底深色音符，深色下使用深底白色音符。qq.png 来自 [QQ 音乐官方标志](https://y.qq.com/mediastyle/yqq/img/logo@2x.png) 的图形部分。构建前校验两个 PNG 的 SHA-256，按可见高度 18 像素等比显示，胶囊左右内边距各 26 像素。
- 左侧频率轴独占 100 像素，外侧另留 12 像素，右侧对称留白。两卡绘图区左右内边距各 16 像素，共用时间刻度偏移。回读时校验刻度线像素、绘图区边界和完整频谱。遮罩两行文字中心相距 40 像素。
- 残差标注口径直接印在两卡标题栏。−80 和 −100 dB 使用相同的浅参考线。全部几何参数和字号见脚本开头。

## 双主题审查

执行 `.venv/bin/python scripts/build_comparison.py --theme light` 导出浅色版，使用 `--theme dark` 导出深色版。打开同目录下的 output/comparison-preview.html 可跟随系统或手动切换。点击图片可查看原尺寸。徽章跟随主题，实测频谱保留原色。浅色模式采用白色画布和蓝灰色卡片。频率轴只保留间隔 12 kHz 的五个主刻度，细轴线与圆点紧贴频谱边缘。平台标题使用相同主色，响度数值和刻度统一使用次要文字色。

## 单份 SVG

任一主题的构建命令都会同步生成相同的 output/comparison.svg 和可离线打开的 output/comparison-preview.html。预览页由 scripts/comparison-preview.html 模板生成，直接内联同一个 SVG。点击图表可放大。PNG 只是可选导出，预览不依赖 PNG 文件。

SVG 单独打开时跟随系统配色。接入博客时使用可信的构建产物内联 SVG，外层 html 的 data-theme="light" 或 data-theme="dark" 优先于系统偏好。通过 img 引用独立文件时，父页面 data-theme 不能跨文档传入。多处同时内联时需为每个实例的 fd- 标识及其引用加唯一前缀。

两栏平台标题与 Disc 标题均为 32px、字重 700。Apple Music 使用官方音符路径，标题随主题反差变化，深色徽章内始终为白色。QQ 音乐使用官方透明位图。频谱在 SVG 中各自只嵌入一次，采用经过校验的无损 PNG。坐标、文字和残差柱使用矢量元素。原始画布 2400 × 1350，缩放只影响屏幕显示，不增加频谱的测量分辨率。

## 批量生成文章图表

在仓库根目录安装上述依赖后执行 `.venv/bin/python scripts/build_audio_charts.py`，生成 `public/uploads/cd-qq-apple-lossless/charts/` 下的 17 张编号图和 1 张按专辑汇总的 SVG。站点直接引用这些文件，无需在部署环境安装 Python。源目录中的原始 PNG 及 `measurements.zip`、`data-v4.zip`、`data-v5.zip` 需保留。网易云音乐图标取自[官方站点图标](https://s1.music.126.net/style/favicon.ico)。

每张图宽 2400 像素，多行频谱按内容增加高度。按原图裁切有效区域并以整数索引复制像素，保留各批次原图的色阶。图 13 的裁切框见上表，其余频谱图的源坐标和输出位置记录在 `output/chart-crops.json`。频率轴与时间轴使用贴边的半圆，左下角由一个四分之三圆表示，圆点不会覆盖频谱像素。

正文和大图预览通过 img 引用同一份 SVG。系统主题与站点主题不一致时，WebKit 通过 `src/lib/audioChartTheme.ts` 在浏览器内覆盖已加载图表的媒体查询，仍使用原始嵌入图像。
