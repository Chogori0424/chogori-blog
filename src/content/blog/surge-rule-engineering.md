---
title: 'Surge 规则越加越多，怎么判断哪条能删？'
description: '从一条临时直连规则入手，按命中顺序定位问题，用正反两个请求检查影响范围，再给例外写上撤回条件。'
category: '网络代理'
tags: ['Surge', 'Quantumult X', '代理规则']
pubDate: '2026-05-04'
updatedDate: '2026-12-27'
heroImage: '../../assets/posts/surge-cover.webp'
heroImageAlt: '交换机端口与连接到不同端口的彩色网线'
---

一条临时直连规则救回了应用登录。几个月后，规则还在，应用已经更新了好几版。现在删掉它，会不会又登不上去？

我希望翻到这条规则时，能直接知道三件事：**它排在这里的原因、当时修好的请求、删掉后该怎么测。**

## 一、先看实际命中，再决定改哪一层

在 Surge 的规则模式里，普通规则从上到下匹配，先命中的那条决定请求怎么走。假设有下面两行，域名只作示例：

```ini
DOMAIN-SUFFIX,example.com,DIRECT
DOMAIN,login.example.com,REJECT
```

访问 `login.example.com` 时，第一行已经匹配，第二行没有机会生效。要让登录域名单独走一条策略，就得把具体域名放到宽泛的后缀之前。实际排障时，我会先打开请求记录，确认域名、命中规则和最终策略。

<figure class="post-figure">
<a href="/uploads/posts/rule-order.webp"><img src="/uploads/posts/rule-order.webp" width="1062" height="507" alt="Surge 手册说明普通规则的匹配顺序，以及预匹配与全局模式两种例外" loading="lazy" decoding="async" /></a>
<figcaption>图 1　<a href="https://manual.nssurge.com/rules/overview.html#evaluation-order">Surge 官方手册的匹配顺序说明</a>。带 pre-matching 的规则会优先判断。切到全局直连或全局代理时，普通规则列表不参与判断。</figcaption>
</figure>

## 二、按用途整理，按优先级排列<span id="规则先分层"></span>

我把规则分成四类，方便查找。下面是维护时的分类，实际排列仍要看哪些域名会相互覆盖。

| 用途 | 需要写清的事 |
| --- | --- |
| 基础直连 | 哪些局域网或运营商服务必须留在本地网络 |
| 代理分流 | 哪些服务需要特定出口，策略组失效时怎么处理 |
| 广告与追踪 | 拦截哪个请求，正常登录、支付或内容加载会不会共用域名 |
| 临时例外 | 为哪个版本添加，什么时候复查，满足什么条件就删除 |

<span id="命名要能说明意图"></span>策略组叫 `streaming-global`，比叫 `proxy2` 容易查。临时规则也一样，`temp-direct-for-bank-app-2026-05` 至少留下了用途和月份。真正要紧的撤回条件，我会写在规则旁边。

## 三、用两个请求检查一次改动<span id="每次变更都要可回退"></span>

以[限制 iOS 更新的蜂窝下载](/blog/ios-update-cellular-apple-cdn-surge/)为例，只看更新包有没有停下来还不够。我还得在同一张蜂窝网上试一次正常的壁纸下载，再切回 Wi-Fi 看更新能不能继续。

- **应该改变的请求**：确认命中了新规则，动作符合预期。
- **应该保持原样的请求**：确认仍走原策略，尤其要查同一域名后缀下的其他服务。

<span id="后续计划"></span>我会把一次改动放在一个 Git 提交里，用 `git diff` 核对范围。需要同步到 Quantumult X 时，按它的语法另做验证。到了复查日，先临时停用例外，重新发起请求。如果原来的故障没有复现，正常功能也没受影响，再删除；如果故障回来，就恢复规则，把应用版本和下次复查条件补上。

<small class="photo-credit">封面照片来自 <a href="https://commons.wikimedia.org/wiki/File:EthernetSwitch.jpg">Raysonho @ Open Grid Scheduler / Grid Engine / Wikimedia Commons</a>（<a href="https://creativecommons.org/publicdomain/zero/1.0/deed.en">CC0</a>），已裁切并压缩。</small>
