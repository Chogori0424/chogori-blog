---
title: 'SV7 部署第一天，为什么我把 Mihomo 排到 Docker 前面？'
description: 'MoviePilot V3 已经启动，我却决定重装 Debian。复盘镜像拉取超时、误装桌面和几项可以暂缓的服务，列出第二天要逐项验证的顺序。'
category: '家庭服务器'
tags: ['SV7', 'Debian', '家庭服务器', 'Mihomo', 'Docker', 'MoviePilot', 'Tailscale', '115']
pubDate: '2026-09-23'
updatedDate: '2026-12-27'
heroImage: '../../assets/posts/sv7-cover.webp'
heroImageAlt: '贴有 Linux 企鹅标志的 Debian 家庭服务器示例，非文中的 SV7'
---

9 月 23 日晚上，MoviePilot V3 已经在 SV7 上跑起来了。CloudDrive2 挂上了 115，OpenList 也能登录。折腾了一整天，我却决定把装 Debian 的 U 盘留下来，明天再装一次。

最让我犹豫的是拉镜像。Docker Hub 的连接一会儿重置，一会儿超时。要是把负责网络出口的 Mihomo 也装进容器，下一次从空盘开始，**连第一个镜像都拉不下来时，靠什么把代理跑起来？**

两天前写[迁移计划](/blog/media-stack-moviepilot-openclaw-codex/)时，我把 Docker 排得很靠前。现在我准备先留好远程管理通道，再让宿主机自己能稳定出网。这篇记的是第一天结束时的决定。

## 一、第一天到底跑通了什么？<span id="基础配置其实已经验证成熟"></span>

| 项目 | 当天验证到哪一步 | 重装时怎么处理 |
| --- | --- | --- |
| Debian | 固定 IP、SSH、时区、网络校时、用户权限、固态盘与系统服务均已检查 | 直接从最小系统开始 |
| Tailscale | 已能作为远程管理通道 | 提到 Docker 之前 |
| Docker | 引擎、Compose、Buildx、目录权限和容器网络跑通，拉取镜像仍不稳定 | 先解决宿主机出站，再验证守护进程 |
| CloudDrive2、OpenList | 前者挂载了 115，后者完成部署、登录和接入 | 暂时移出首批安装清单 |
| MoviePilot V3 | 改用 SQLite，保留 Redis，服务已启动 | 旧库留作对照，另建测试目录 |

<span id="部署成功不是目标可重建才是"></span>能启动 MoviePilot，和能从手机上找到一部新加的片子并播放，中间还隔着转存、整理、生成 STRM 播放地址和 Emby 扫描。这几步今天还不能一起打勾。

## 二、装错的桌面，值不值得重来？<span id="第一件事服务器不需要桌面环境"></span>

安装 Debian 时我误选了桌面组件。GNOME 能正常用，可这台小主机以后会放在角落里，我平时从 MacBook 通过 SSH 远程登录。连不上时，接显示器和键盘，仍然能从本机的字符终端（TTY）进去排查。

<figure class="post-figure">
<a href="/uploads/posts/tasksel.webp"><img src="/uploads/posts/tasksel.webp" width="800" height="600" alt="Debian 11 安装器的软件选择页，桌面环境和 GNOME 已选中，SSH server 未选中" loading="lazy" decoding="async" /></a>
<figcaption>图 1　<a href="https://debian-handbook.info/browse/zh-CN/stable/sect.installation-steps.html">《Debian 管理员手册》</a>的 Debian 11 安装示例（Raphaël Hertzog、Roland Mas，<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>，已转为 WebP）。图中勾选的是桌面方案。我的重装计划会取消桌面，选上 SSH 服务。</figcaption>
</figure>

今天已经卸掉桌面组件，也查过残留。促使我重装的是时机：正式服务还没迁过来，机器上也还没有需要长期保留的媒体库。趁现在从空盘再走一遍，正好检验自己能不能照着记录恢复。

明天格式化之前，要先把需要的配置和数据备份到机器外，确认备份能读取，再核对目标盘。已经承担正式服务的机器，不能照搬我这次的决定。

## 三、先让宿主机连出去<span id="今天最大的坑不是-docker而是-docker-之前没有代理基础设施"></span>

拉取失败时，我想到过换镜像站、强制 IPv4，也怀疑过具体镜像。换了镜像站还是不稳定，继续换下去很难知道下一次重装该依赖哪一个。

我把两次的顺序放在一起：

| 第一天 | 第二天计划 |
| --- | --- |
| Debian → Docker → Tailscale → 媒体服务，代理以后再说 | Debian → Tailscale → 宿主机 Mihomo → Docker → 媒体服务 |

这样改有两个好处。第一，Docker 停掉的时候，排障还用得上远程连接和宿主机代理。第二，拉不到镜像时，可以先在宿主机检查出口，再看 Docker 自己有没有用上它。

**终端能联网，不代表 Docker 守护进程也能。** 我准备先确认宿主机能取回 GitHub 上的发布文件，再按照 [Docker 守护进程的代理配置文档](https://docs.docker.com/engine/daemon/proxy/)设置出口，保留局域网和 Tailscale 网段直连。最后分别从 Docker Hub 和 GitHub 容器仓库（GHCR）拉取需要的镜像，重启后再试。只有这些都通过，才知道改顺序有没有帮上忙。

### 为什么选 Mihomo，暂时不装管理面板？<span id="为什么暂时只装-mihomo不再叠-gui"></span>

我平时用 Clash 和 Surge，现有配置也能接着用。sing-box 需要另外迁移规则，容器里的 OpenWrt 又会把出口绑回 Docker。眼下先让 Mihomo 原生运行在 Debian 上，用 fallback（故障切换）策略组和健康检查减少手动选节点的次数。

<span id="后续旁路由也不急着一次做满"></span>MetaCubeXD、终端管理界面和 Clash Party 桌面端先不装。等本机和 Docker 都稳定了，再考虑给 Apple TV 或 VR 设备单独分流。家里的 DHCP、DNS、网关和 VLAN 暂时不动，免得我重启一台媒体服务器，全家都得等它上线。

## 四、跑通的服务，哪些先放下？

### CloudDrive2 和 OpenList<span id="clouddrive2-和-openlist跑通了但第二次不准备直接装"></span>

在 Windows 上，我习惯用 CD2 挂载网盘，OpenList 负责解析播放地址。这次先试 MoviePilot 和 115 插件能做多少。如果确实要像操作本地目录一样处理文件、播放原盘，或某段 302 跳转仍依赖 OpenList，再把对应服务加回来。**旧播放路径继续保留，SV7 的首批服务另算。**

### qBittorrent<span id="qbittorrent-也正式从主链移除"></span>

原计划让 qBittorrent 接收 MoviePilot 的下载任务。回头看自己的使用习惯，磁力和 ED2K 链接大多交给 115 云下载就能处理。少数需要本地下载的文件，再开 Windows 主机处理和上传。这样 SV7 暂时不用一直留着下载盘和清理任务。

### MoviePilot V3 和数据库<span id="moviepilot-v3从要不要用变成真正的核心"></span>

一开始想用 PostgreSQL，碰上镜像拉取问题，又得额外维护一套数据库，最后改成 SQLite，保留 Redis。眼下只有我一个用户，先用这个组合验证[选型时列出的几种难整理的文件](/blog/moviepilot-symedia-cms-comparison/)。

原来的 STRM 目录保留一份作迁移参考。新目录按新规则生成，先对照少量影片的路径、资料和播放结果，确认没问题再扩大范围。

## 五、明天照着这张清单重来<span id="明天的正式重构顺序"></span>

1. **最小系统。** 确认备份和安装盘，装 Debian，检查固定地址、SSH、时区、校时、更新和磁盘状态。
2. **远程管理。** 接入 Tailscale，从另一台设备确认能连回主机。
3. **网络出口。** 在宿主机启动 Mihomo，分别试外部下载和内网直连。
4. **容器。** 安装 Docker Engine 和 Compose，配置守护进程，实际拉取镜像并检查重启后的表现。
5. **媒体服务。** 启动 MoviePilot V3 和 Redis，确认 SQLite 数据能保留。再接 STRM、Emby，最后才考虑 Caddy 和 Telegram。

<span id="第一天最大的收获"></span>今天如果只记一句“MoviePilot 安装成功”，下次重装还得从找镜像站开始。这份清单里，我最想先验证的恰好是第四步。

<small class="photo-credit">封面为家庭服务器示例照片，非本人设备。摄影：<a href="https://commons.wikimedia.org/wiki/File:Home_Server_Debian.jpg">PauleMiranda / Wikimedia Commons</a>（<a href="https://creativecommons.org/licenses/by-sa/4.0">CC BY-SA 4.0</a>），已裁切并压缩。</small>
