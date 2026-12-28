---
title: 'iOS 更新切到蜂窝网络后，Surge 该拦哪两个域名？'
description: '一次切换网络后，Surge 在 cdn-apple.com 下统计到 8.48 GB 流量。沿着请求记录找下载主机，再分别验证蜂窝、Wi-Fi 和壁纸下载。'
category: '网络代理'
tags: ['Surge', 'iOS', 'Apple CDN', '代理规则']
pubDate: '2026-05-06'
updatedDate: '2026-12-27'
heroImage: '../../assets/posts/ios-cover.webp'
heroImageAlt: '桌面上的 iPhone 主屏幕'
---

<span id="用-surge-精确阻断-ios-更新的蜂窝下载链路"></span>系统更新在 Wi-Fi 下开始下载，还没下完，手机就切到了蜂窝网络。事后我在 Surge 的流量统计里看到了这一行：

```text
cdn-apple.com -> 8.48GB
```

<span id="问题"></span>这是整个域名后缀下的汇总，**不能把 8.48 GB 全算成一个更新包的大小**。我想拦住的只是蜂窝网络上的更新下载，还得让手机能检查更新，回到 Wi-Fi 后能继续下载。

## 一、先分清检查更新和下载文件<span id="原因"></span>

先去“设置 → 通用 → 软件更新 → 自动更新”检查下载选项。自动下载开关决定系统何时主动获取更新，和已经开始的下载切换网络后怎样处理，是两个问题。

<figure class="post-figure portrait">
<a href="/uploads/posts/auto-update.webp"><img src="/uploads/posts/auto-update.webp" width="640" height="1320" alt="iPhone 软件更新中的自动安装、自动下载与系统文件选项" loading="lazy" decoding="async" /></a>
<figcaption>图 1　<a href="https://support.apple.com/zh-cn/118575">Apple 支持的自动更新界面示例</a>。不同 iOS 版本的选项可能有差异。</figcaption>
</figure>

再看连接记录。我把这次涉及的主机按用途分成两组。Apple 可能调整分发路径，下面这张表只覆盖本文讨论的请求。

| 用途 | 主机 | 本次处理 |
| --- | --- | --- |
| 查询更新和适用信息 | `mesu.apple.com`、`gdmf.apple.com` | 保留原策略 |
| 下载更新或软件包资源 | `updates.cdn-apple.com`、`appldnld.apple.com` | 仅在蜂窝网络拒绝 |

<span id="分析"></span>直接拒绝整个 `cdn-apple.com` 有两个问题。壁纸等其他内容也可能用到这个内容分发网络（CDN），而第二个下载主机 `appldnld.apple.com` 又根本不属于这个后缀。

## 二、让网络类型和主机名同时满足条件<span id="解决方案"></span>

按照 Surge 手册的[逻辑规则](https://manual.nssurge.com/rules/logical.html)和[网络类型匹配](https://manual.nssurge.com/rules/protocol-and-network.html)，在现有 `[Rule]` 段里，把下面两行放在宽泛的 Apple 分流和兜底规则之前：

```ini
AND,((DOMAIN,updates.cdn-apple.com),(SUBNET,TYPE:CELLULAR)),REJECT
AND,((DOMAIN,appldnld.apple.com),(SUBNET,TYPE:CELLULAR)),REJECT
```

`AND` 要求两个条件同时成立。`DOMAIN` 只匹配写出的完整主机名，`SUBNET,TYPE:CELLULAR` 限定当前出口是蜂窝网络。在 Wi-Fi 下，这两行不命中，请求继续交给后面的规则。

这次修订按官方手册更新了写法。**上面的流量数字来自原记录，下面是验证步骤，尚未用这版规则在原设备上复测。** 同一主机上的其他资源仍可能被拦住，换到新主机或没有经过 Surge 的流量也不会受这两行控制。

## 三、切换网络后看新请求<span id="验证"></span>

先确认配置载入成功，Surge 处于规则模式。测试时留意流量计数，看到结果就停止，避免为了验证又下载一整包。

| 测试 | 预期结果 |
| --- | --- |
| 蜂窝网络检查更新 | 能查询版本信息，查询请求没有命中这两条拒绝规则 |
| 蜂窝网络新建下载连接 | 上面两个下载主机的请求命中 `REJECT` |
| 切回 Wi-Fi 重新下载 | 两条规则都不命中，按原策略下载 |
| 蜂窝网络加载一张新壁纸 | 查看它实际访问的主机，确认没有被误拦 |

如果流量还在增长，先分清旧连接和新请求。已有连接未必会重新匹配。新请求仍走直连时，检查它有没有经过 Surge、主机名是否相同、前面是否已有规则命中。遇到其他软件下载异常，先停用这两行重试，再根据记录缩小影响范围。

<span id="总结"></span>这也是我[维护 Surge 规则](/blog/surge-rule-engineering/)时保留反例的原因。能拦住下载，只验证了一半。

<small class="photo-credit">封面照片来自 <a href="https://commons.wikimedia.org/wiki/File:IPhone_Home_Screen_(23724266304).jpg">freestocks.org from Olsztyn, Poland / Wikimedia Commons</a>（<a href="https://creativecommons.org/publicdomain/zero/1.0/deed.en">CC0</a>），已裁切并压缩。</small>
