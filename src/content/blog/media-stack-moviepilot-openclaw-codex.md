---
title: '把 115 媒体库搬到 SV7，重装 Emby 后还剩下什么？'
description: '从一部《星际穿越》的目录说起。我打算怎样保留影片资料、迁走 Windows 上的播放服务，再让 MoviePilot、OpenClaw 和 Codex 分工。'
category: '家庭服务器'
tags: ['家庭影音', '媒体服务器', '115', 'MoviePilot', 'OpenClaw', 'Codex', 'Emby', 'STRM']
pubDate: '2026-09-21'
updatedDate: '2026-12-27'
heroImage: '../../assets/posts/media-cover.webp'
heroImageAlt: '路由器和存储设备组成的小型家庭服务器示例'
---

我想让那台 Windows 游戏主机关机。平时用 MacBook Air，只有玩游戏才需要开台式机，可想随时打开 Emby 看电影，那台电脑就得一直开着。

所以我买了一台用松下 Let’s note SV7 笔记本主板改装的小主机。打算迁过去时，有个问题比换机器更让我在意：**假如明天重装 Emby，之前手工改过的片名、年份、合集和海报，还能找回来吗？**

这篇写的是 2026 年 9 月 21 日的迁移方案。当时 Windows 上已经能看，Linux 上的自动化还在计划中。两天后真正动手，安装顺序和要保留的服务都有了调整，见[SV7 部署第一天](/blog/sv7-day-one-rebuild-mihomo-before-docker/)。

## 一、先弄清现在是怎么播的<span id="当前基础已经跑通的-windows-媒体链路"></span>

视频放在 115 网盘。Windows 上的 Emby 扫描本地 STRM 文件，每个文件里记着一个播放地址。点击播放时，OpenList 解析网盘路径，通过 HTTP 302 重定向把请求引向实际文件。日常播放我用 SenPlayer 和 iOS 上的 Rex。需要挂载网盘、浏览蓝光原盘时，再用 CloudDrive2（CD2）。

这套办法已经能稳定播放，台式机也不用存下整套视频。费时间的是新增影片。转存、核对片名、挑海报、生成本地文件，往往需要我在几个软件之间来回切。

## 二、把《星际穿越》搬走，要带上哪些文件？<span id="最重要的原则emby-不能成为元数据真相源"></span>

假设我把《星际穿越》从 Emby 迁到 Jellyfin。只有视频文件，新软件还得重新识别。我想把片名、年份、演员等信息写进 NFO 描述文件，海报和背景图也跟着影片走。这样换软件后，只要它支持这套命名和元数据格式，就有机会直接读回之前的整理结果。

<figure class="post-figure">
<a href="/uploads/posts/tmm.webp"><img src="/uploads/posts/tmm.webp" width="1432" height="936" alt="tinyMediaManager 的媒体文件页，右下方列出影片、NFO 描述文件、海报和背景图" loading="lazy" decoding="async" /></a>
<figcaption>图 1　<a href="https://www.tinymediamanager.org/screenshots/">tinyMediaManager 5 官方截图</a>。打开 Media files（媒体文件），右下角能看到哪些资料已经单独保存。下文换成《星际穿越》举例。</figcaption>
</figure>

我计划在 115 的正式目录里保留这四份文件：

```text
Movies/
└── Interstellar (2014)/
    ├── Interstellar (2014).mkv
    ├── Interstellar (2014).nfo
    ├── poster.jpg
    └── fanart.jpg
```

而本地 STRM 媒体库同步保存对应的元数据：

```text
strm/
└── Movies/
    └── Interstellar (2014)/
        ├── Interstellar (2014).strm
        ├── Interstellar (2014).nfo
        ├── poster.jpg
        └── fanart.jpg
```

同名的两份文件，后缀分别是 `.mkv` 和 `.strm`。网盘上是影片，SV7 上是播放地址。同一份元数据只由一处负责写入，另一处同步副本，避免改完海报又被下一次扫描覆盖。

这能省掉重新匹配影片的工作。至于播放进度、用户、订阅和自动化规则，还得另行备份数据库或配置，靠这些文件恢复不了。

## 三、一部新片怎么进入媒体库<span id="最终架构一个入口多个明确分工的执行层"></span>

<span id="115唯一的长期媒体资产库"></span>我想让来自不同地方的文件先汇到 115 的待整理目录。三个入口走法不同，到了这里才共用后面的处理步骤。

| 来源 | 到待整理目录之前 |
| --- | --- |
| 115 分享 | 直接转存，核对目标路径 |
| 磁力或 ED2K 链接 | 交给 115 离线下载，等任务完成 |
| 百度、夸克或本地文件 | 跨盘任务先存到来源网盘，必要时经 SV7 中转。本地文件可以直接上传。核对 115 上的结果后再清中转缓存 |

<span id="openlist从播放核心退回多网盘适配层"></span>SV7 的 NVMe 固态盘主要放系统、STRM、元数据和临时缓存。跨盘搬运由单独的中转程序（Transfer Worker）负责，按需要使用 OpenList 或各网盘的接口。搬运暂时停了，已入库的片子也应该能播。这一点要等播放地址迁走后再验证。

### 谁能改目录，谁只能读？

1. <span id="moviepilot媒体自动化中枢"></span>**MoviePilot** 负责搜索、订阅、识别和整理，把文件移到正式目录。多版本电影和剧集识别不准时，先停下来人工核对。
2. <span id="独立刮削器初期继续沿用-tmm-思路"></span>**元数据工具** 初期沿用 tinyMediaManager（tMM）的做法，匹配影片资料并写入 NFO 和图片。确认输出无误后，再同步到本地。
3. <span id="p115strmhelper负责-115-到-strm-的执行层"></span>**P115StrmHelper** 计划用来增量生成 STRM 和处理 115 的播放跳转。切换之前，先对照现有 OpenList 的播放结果。
4. <span id="emby降级成一个可替换的前端和播放服务器"></span>**Emby** 扫描本地目录，读取已有资料，管理用户和播放进度。在线自动刮削（从网上匹配影片资料）会收紧，以免改掉人工确认过的内容。

<span id="cd2继续保留但不进入关键自动化链"></span>CD2 继续留作人工操作和特殊播放的选择。日常自动整理尽量直接调用接口，这样某次挂载断了，就少一个需要排查的地方。

<span id="为什么没有继续叠加-symediacmsfastemby-和-hermes"></span>为什么没把 Symedia、CloudMediaSync 和 FastEmby 一起装上？我不想在查一份失效的 STRM 时，先猜是哪一个程序改了文件名。几套方案各自适合什么场景，我单独写了[媒体库工具选型](/blog/moviepilot-symedia-cms-comparison/)。

## 四、手机发出一句话之后<span id="openclaw以后-telegram-和-iphone-的统一控制入口"></span>

假设我在 Telegram 里发出一条请求：

> 帮我订阅这部剧，优先 4K Dolby Vision，没有就 HDR10。

计划由 OpenClaw 接收消息，通过模型上下文协议（MCP）调用 MoviePilot，查询已有版本、创建订阅、检查任务状态。百度或夸克的跨盘任务再交给中转程序。等这条路走通，再考虑接入 OpenClaw 的 iOS 客户端、定时检查和事件通知。已有一个消息入口，暂时用不上第二个网关 Hermes。

换一个问题，分工就不同了。

> 为什么昨晚那部电影没有进入 Emby？

<span id="codex服务器里的工程师而不是另一个总管"></span>我希望先查转存有没有完成、整理后文件在哪、STRM 有没有生成、Emby 有没有扫到。只有问题落到容器、挂载、脚本或配置时，再让 Codex 查日志、给出修改和回退办法。**一次订阅请求不需要改服务器配置的权限。**

### 换一台机器，要带走什么？

部署配置、脚本和操作说明准备交给 Git 管理，SV7 上的工作目录大致是这样：

```text
/opt/media-stack/
├── compose.yml
├── .env
├── openclaw/
├── moviepilot/
├── emby/
├── openlist/
├── p115/
├── transfer-worker/
├── metadata/
├── strm/
├── scripts/
├── monitoring/
├── backups/
└── docs/
```

这是运行目录，不能整棵提交。令牌、Cookie 和授权信息放在本机的环境变量或密钥文件里，排除 `.env`、数据库、备份和缓存。重建时，先恢复配置和需要保留的应用数据，再从正式目录生成本地索引。

## 五、什么时候可以把游戏主机关掉？<span id="迁移实施顺序"></span>

<figure class="post-figure">
<a href="/uploads/posts/emby-library.webp"><img src="/uploads/posts/emby-library.webp" width="1498" height="837" alt="Emby 添加媒体库时，选择电影类型并填写要扫描的目录" loading="lazy" decoding="async" /></a>
<figcaption>图 2　<a href="https://emby.media/support/articles/Library-Setup.html">Emby 官方建库示例</a>使用的是 Windows 路径。迁到 SV7 后，Folders（文件夹）要选 Emby 容器内能读到的 STRM 目录。</figcaption>
</figure>

我给迁移排了四步，每次只换一部分。

1. 准备 Linux、Docker Compose、Git 和 Codex，确认重启后能远程连回 SV7。
2. 部署 MoviePilot、115 插件和 Emby。先用一部电影验证从生成 STRM 到客户端实际播放的全过程。
3. 再接入独立的元数据流程和跨盘中转。换一套空媒体库，看看能否重新读到核对过的片名和海报。
4. 最后接入 Telegram、OpenClaw 和自动检查。出错时要能查到卡在哪一步。

<span id="最终想要的体验"></span>我最想做的验收很简单：关掉 Windows 主机，找一部以前整理好的电影，再找一部刚加进来的。两部都能在手机上打开，片名、字幕和海报也对，才算可以把那台电脑留给游戏。

## 参考项目

- [MoviePilot](https://github.com/jxxghp/MoviePilot)
- [115 网盘 STRM 助手 / P115StrmHelper](https://github.com/DDSRem-Dev/MoviePilot-Plugins)
- [OpenClaw iOS 文档](https://docs.openclaw.ai/platforms/ios)
- [OpenList 文档](https://doc.oplist.org/)
- [Emby](https://emby.media/)
- [tinyMediaManager](https://www.tinymediamanager.org/)

<small class="photo-credit">封面为家庭服务器示例照片，非本人设备。摄影：<a href="https://commons.wikimedia.org/wiki/File:Home_server_equipment.jpg">Alan Levine / Wikimedia Commons</a>（<a href="https://creativecommons.org/licenses/by/2.0">CC BY 2.0</a>），已裁切并压缩。</small>
