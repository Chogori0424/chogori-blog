---
title: '我的私人音乐库：从 beets 到 115、Navidrome 与 NaviBeat'
description: '1,200 张专辑放在 115，Mac 负责整理，SV7 负责索引。记下核对发行版、保留歌词和封面的做法，以及为什么曲目查得到，播放还要等几秒。'
category: '家庭服务器'
tags: ['Navidrome', 'NaviBeat', '115', 'beets', 'Codex', 'FLAC', 'SV7', '家庭影音']
pubDate: '2026-12-16'
updatedDate: '2026-12-27'
heroImage: '/uploads/navidrome-music-library-cover.svg'
heroImageAlt: 'Navidrome 私人音乐库，使用 beets、115 和 NaviBeat'
---

Apple Music 仍是我每天听歌用的服务。可我想留下一张专辑时，常常还想留住某次再版、某个混音或一套原声带。只在播放列表里点个收藏，将来未必还能找到同一版。

12 月 12 日统计目录时，115 上已经有约 1,200 张专辑、1.2 万首曲目。Mac 和 iPhone 都能通过 NaviBeat 连上 Navidrome。现在更花时间的是分清手里是哪一版、哪些标签应该保留，以及为什么专辑列表立刻就能打开，点播放却还要等几秒。

## 一、一首歌从 Mac 到 iPhone 要经过哪里？<span id="一先明确每一层的职责"></span>

我的音乐系统依然运行在松下 Let’s note SV7（i5-8250U、8 GB 内存）的 Debian 家庭服务器上，Navidrome 通过 Docker 部署，目前使用 0.65.0。

和之前的 Emby 影视系统不同，音乐库更多依赖文件内的标签。文件名主要用于人工管理，专辑归属、艺人、年份和曲序则需要由正确的元数据表达。

<figure class="post-figure">
<a href="/uploads/navidrome-music-library-architecture.svg"><img width="1120" height="440" src="/uploads/navidrome-music-library-architecture.svg" alt="私人音乐库架构：Mac 本地入库、115 资产层、SV7 Navidrome 服务层与 Apple 客户端" loading="lazy" decoding="async" /></a>
<figcaption>图 1　从入库到播放。Mac 整理文件，115 保存正式副本，SV7 建索引，NaviBeat 用来听歌。</figcaption>
</figure>

各层职责如下：

| 组件 | 职责 |
| --- | --- |
| MacBook Air M5 | 本地暂存、清洗、验证音乐 |
| Codex + beets | 查询发行资料、规范标签、核对曲目与执行入库 |
| 115 | 保存正式音乐文件及随附元数据 |
| SV7 / Navidrome | 扫描索引、检索、播放接口、收藏及播放统计 |
| NaviBeat | Mac、iPhone 上的日常播放体验 |

这里最重要的一点是：**我把标签写回 115 上的正式文件。** 即使未来更换服务端，已经整理好的 FLAC、歌词和封面仍然可以被其他播放器使用。不过收藏、歌单、播放次数等应用状态依旧需要单独备份，不能仅靠音频文件恢复。

## 二、部署：让音乐目录和应用数据彼此独立

Navidrome 本身不难部署。下面是按照现有架构简化的 Compose 参考配置，不是从服务器导出的原始配置；路径、运行用户和网络访问方式应根据各自环境调整。

~~~yaml
services:
  navidrome:
    image: deluan/navidrome:0.65.0
    restart: unless-stopped
    user: "1000:1000"
    ports:
      - "127.0.0.1:4533:4533"
    environment:
      ND_MUSICFOLDER: /music
      ND_DATAFOLDER: /data
    volumes:
      - ./data:/data
      - /mnt/115/music:/music:ro
~~~

`/music` 指向宿主机上已经可用的音乐挂载目录，只读映射；`/data` 放在本地 SSD，保存数据库及默认缓存。上例仅绑定本机端口，适用于在宿主机上配置反向代理或 SSH 转发的情况，不应直接照搬为局域网访问配置。宿主机上的 115 挂载必须先准备好，并允许容器运行用户读取；如果挂载失效，应该先恢复挂载，再进行扫描，避免空目录被当成正常库处理。

我没有把清洗程序放进 Navidrome，也不让它承担远程文件整理的任务。对于需要人工修复的音乐，先在 Mac 本地完成，再同步到正式库。

## 三、交给 Codex 和 beets 的工作，哪些要自己核对？<span id="三真正的核心codex--beets-入库流程"></span>

最初我也考虑过使用 Music Tag Web 一类的图形化标签工具，但现在实际使用的方案是以 beets 为基础，由 Codex 在线匹配发行信息并执行入库工作。对于中文音乐以及存在多个发行版本的专辑，单纯依赖自动匹配并不能保证结果正确。

<figure class="post-figure">
<a href="/uploads/navidrome-music-library-pipeline.svg"><img width="1120" height="590" src="/uploads/navidrome-music-library-pipeline.svg" alt="音乐入库流水线：本地暂存、发行核对、标签清洗、质量验收、115 上传及增量索引" loading="lazy" decoding="async" /></a>
<figcaption>图 2　入库前先核对发行版本和曲目。不能确定的专辑暂留本地，核实后再合并到 115。</figcaption>
</figure>

每批资源首先进入本地待入库目录。确定对应的发行版本之后，再根据 MusicBrainz、Discogs 等资料核对曲目、碟号、发行年份及专辑类型。自动匹配不确定的项目不应该直接覆盖原有信息，尤其是华语专辑的再版、精选集和演唱会。

我目前更倾向于把流程拆成三个检查点：

1. **发行级核对**：确认是原版、再版、豪华版还是不同混音，核对碟数与完整曲目表。
2. **文件级核对**：检查音频格式、标签、歌词、图片，以及曲号、碟号是否一致。
3. **正式库合并**：确认新增与现有专辑的冲突，再上传 115，最后让 Navidrome 更新索引。

Codex 负责查资料、生成匹配方案和执行受控的批量操作，beets 负责标签管理等基础工作。我不希望 AI 只凭文件名猜测发行版本，也不希望它直接遍历整个网盘做无差别修复。

对于已经清洗好的旧专辑，优先保留可靠元数据；如果只是修复歌手头像，就不应该顺便修改音频、歌词或其他标签。

## 四、目录与标签：让音乐离开服务器依然可用

在 115 的正式库里，常规流行音乐按艺人和专辑组织，群星、古典音乐、OST 及其他音乐采用各自适合的分类方式。下面是一份简化示例，不代表服务器的实际绝对路径。

~~~text
Music/
├── 流行音乐/
│   └── 艺人/
│       ├── artist.jpg
│       └── 专辑名 [年份]/
│           ├── 01 - 曲名.flac
│           ├── 01 - 曲名.lrc
│           ├── 01 - 曲名.ttml
│           └── cover.jpg
├── 古典音乐/
├── OST/
└── 其他音乐/
~~~

单碟第一首写成 `01 - 曲名.flac`，文件里的碟号和总碟数仍填 1。多碟平铺时，两张 CD 的第一首分别写成 `01-01 - 曲名.flac`、`02-01 - 曲名.flac`。合作专辑优先按主要专辑艺人归档，单曲演唱者则由曲目级标签表达。中文显示尽量统一为简体，但不能因此破坏正式发行名称和原始信息。

| 标签 | 用途 |
| --- | --- |
| TITLE / ARTIST | 曲名、曲目艺人 |
| ALBUM / ALBUMARTIST | 专辑名称、专辑归属 |
| DATE | 对应发行日期 |
| TRACKNUMBER / DISCNUMBER | 曲序、碟序 |
| SOURCE | 音源来源 |
| MIXTYPE | 区分 Stereo、Dolby Atmos 等混音 |

SOURCE 和 MIXTYPE 是我的自定义管理字段，不意味着每个客户端都会直接展示。对于 ALAC 转 FLAC，我只接受无损音频数据转换，并重新核对标签、歌词与封面；Dolby Atmos 则是不同的混音版本，不应通过转成普通 FLAC 来假装保留空间音频。

过去的一批 FLAC 整理中，我通过比较清洗前后的解码音频 MD5，确认音频内容没有变化。这个校验方式比直接比较文件哈希更适合标签清洗：修改元数据会改变整个文件的字节内容，但不一定改变解码后的 PCM。

## 五、歌词与封面：中文音乐库最容易被忽略的部分

Navidrome 可以读取嵌入歌词和外置歌词，但能不能呈现逐字歌词、翻译和时间轴，最终仍取决于客户端支持。

我的处理方向是保留可靠的原始歌词，优先补充 LRC，并在有高质量来源时保留 TTML。TTML 不应被默认视为已经兼容所有 Subsonic 客户端；实际显示效果还需要在播放端验证。没有准确歌词的歌曲宁愿暂时留空，也不要为了提高覆盖率而填入错误版本的歌词。

专辑封面方面，我希望文件自身具备可移植的封面信息，同时在专辑目录保留一张静态 `cover.jpg`。即便 macOS Finder 不显示 FLAC 缩略图，也不能据此认定 FLAC 的 Picture 块不存在，应该用标签工具检查。

中文歌手头像的自动匹配也遇到过问题。我的修复范围只限于有独立艺人目录的中文歌手，将头像放在对应目录的 `artist.jpg`；对于没有独立目录的合作艺人，则保留服务端在线匹配机制。这样不会为了一个展示问题破坏本来已经整理好的音乐文件。

最近还在研究动态专辑封面。NaviBeat 已经提供相关功能，但 Apple Music 的 MP4 动态封面不是可以直接当成普通图片使用的资源。我的方向是保留静态封面作为兜底，先在单张专辑的副本中测试 Animated WebP 等格式及封面优先级，再考虑批量纳入正式库。这部分还没有完成全库兼容性验收。

## 六、网盘挂载的代价：索引正常不等于播放体验正常

目前遇到的一个实际问题是，曲目和专辑信息能够正常显示，但有时开始播放需要等待数秒，部分封面甚至要十多秒才出现。

Navidrome 可以在本地数据库里很快返回索引信息，而读取音乐文件或提取封面仍可能触发远端访问。115 挂载层的文件读取延迟是目前优先怀疑的方向，但没有分层测量之前，还不能断定所有延迟都来自 115。

我的排查顺序是：

- 对照本地 SSD 与远程挂载中的同一张专辑，比较文件首字节读取时间。
- 检查 Navidrome 的图片缓存、转码缓存和数据库是否位于本地。
- 分别测试局域网与远程访问，区分服务端读取和客户端请求调度。
- 正式库只进行必要的增量操作，避免频繁全库扫描和远程哈希校验。

115 上传过程中还遇到过 405 响应。遇到这种异常或者 429、验证码等限制时，应该停止连续重试，保存已完成清单，等待正常访问恢复后再定点继续，而不是让自动化不断重复请求。

对我来说，远程挂载方案的优势是低存储成本和集中管理，但它并不等价于本地 SSD 的随机读取性能。真正需要优化的是播放链路，而不是为了更快起播就降低音乐文件的音质。

## 七、为什么最终选择 NaviBeat

这套系统最终主要服务于 MacBook Air 和 iPhone。相比功能数量，我更在意客户端的中文支持、专辑浏览、歌词、封面以及接近 Apple Music 的原生交互体验。

Mac 上试过多款 Subsonic 客户端，NaviBeat 是目前更符合我使用习惯的一款。它也并非完全没有问题：此前 macOS 全屏播放界面顶部出现过异常灰条，经过 TestFlight 版本反馈后得到修复。这类问题说明客户端本身也在持续迭代，不能把服务端兼容性直接等同于客户端体验。

音频输出方面，Mac 主要连接桌面音响，或者通过 FiiO KA13 搭配 Sony MDR-MV1；iPhone 日常使用 Technics AZ80。是否真正直放、是否发生转码，应查看客户端音频路径与服务端设置，而不是仅凭曲目页面显示 FLAC 就认定整条链路无损。

## 八、现阶段结论

从最初几十首歌到一万多首曲目的目录规模，这套系统最值得保留的不是某个播放器或标签工具，而是清晰的入库边界：

**本地完成整理和验收，115 保存音乐资产，Navidrome 负责索引与播放，客户端负责最终体验。**

下一步仍然是提高已有专辑的版本匹配准确率、完善歌词和动态封面，以及改善远程挂载的首播延迟。我不准备为了这些问题再增加一整套重复管理音乐文件的服务；能够通过标准标签和现有流程解决的，就尽量在入库阶段解决。

## 参考资料

- [Navidrome：Docker 部署](https://www.navidrome.org/docs/installation/docker/)
- [Navidrome：标签规范](https://www.navidrome.org/docs/usage/library/tagging/)
- [Navidrome：配置项](https://www.navidrome.org/docs/usage/configuration/options/)
- [beets：配置文档](https://beets.readthedocs.io/en/stable/reference/config.html)
- [MusicBrainz](https://musicbrainz.org/)
- [Discogs](https://www.discogs.com/)
