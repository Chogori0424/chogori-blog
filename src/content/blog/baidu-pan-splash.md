---
title: 'Surge 去除百度网盘开屏广告模块开发实录'
description: '百度网盘的开屏配置请求比第一批广告连接晚了约 660 毫秒。记录一次 iPhone 抓包、Map Local 测试和 Surge 规则脚本的实现，附模块源码与真机测试结果。'
category: '网络代理'
tags: ['Surge', 'iPhone', '百度网盘', '去广告']
pubDate: '2026-12-30'
heroImage: '../../assets/posts/baidu-pan-splash.webp'
heroImageAlt: '同一部 iPhone 上，停用模块时出现美团酒店倒计时广告，启用后进入百度网盘首页'
---

我的 Surge 里一直有条百度网盘去广告规则，拦的是 `/rest/2.0/pcs/adv`。看请求记录，规则确实命中了。再看手机，美团酒店的开屏广告还在倒计时。

从后台划掉百度网盘，重新打开，这次换成了淘宝闪购。两次都有摇一摇跳转。

我只想去掉这几秒的广告，首页和传输页都不打算动。最后写了个 Surge iOS 模块，借网盘启动时的两条请求计时，短暂拦截一批广告域名。想直接试用的可以跳到[模块安装](#install)。

## 一、抓包找开屏接口

我把 iPhone 用 USB 接到 Mac，一边用 iPhone 镜像反复冷启动网盘，一边让 Codex 通过 `surge-cli` 读取手机上 Surge 的请求记录。

先看域名和路径，再对几个候选接口做 HTTP 捕获。原来的配置已经对 `pan.baidu.com` 开了 MITM，这次不用再扩大解密范围。下面两条请求只看路径，很容易一起拦掉。

| 请求路径 | 抓到的参数 | 对应位置 |
| --- | --- | --- |
| `/buy/ad/get` | `pathname=/8001/homeHeaderIOS` | 首页顶部 |
| `/buy/ad/conf` | `type=splashMode` | 开屏配置 |

我先拿第二条做实验。响应里有 `mode` 和 `mode_v2`，值都是 2，旁边还有两组 `tag` 和 `ecpm`。这几个字段没有现成的说明，我用 Surge 的 Map Local 模拟了一份响应，把这几组值全部置零，只匹配带 `type=splashMode` 的请求。

第一次冷启动直接进了首页。第二次又出了美团广告。回头查记录，这一轮两条 `splashMode` 请求都命中了 Map Local，网盘随后还发了一条带 `from=open_screen` 的广告上报。

到这里，至少可以排除正则没匹配上。至于 `mode=0` 对客户端意味着什么，光靠这两次测试还看不出来。

## 二、广告 SDK 比开屏配置早了 660 毫秒

平时翻 Surge 记录，我习惯先按域名过滤。这次把过滤条件去掉，按请求开始时间排序，才发现漏看了几条很早就发出去的连接。

<figure class="post-figure">
<a href="/uploads/baidu-pan-splash/timing.svg"><img src="/uploads/baidu-pan-splash/timing.svg" width="1440" height="1360" alt="以网盘启动配置请求为零点，约 60 毫秒时已出现广告连接，约 720 毫秒时才发出开屏配置请求" loading="lazy" decoding="async" /></a>
<figcaption>图 1　20:58 冷启动时的部分请求。横轴表示各条请求相对第一条 /xep/getcfg 的启动时间，单位为毫秒。</figcaption>
</figure>

以出现淘宝闪购的这次冷启动为例，网盘发出 `/xep/getcfg` 约 60 毫秒后，Surge 就记录到了 `api-v3.mentamob.com` 的连接。穿山甲、优量汇和百度广告也陆续开始连接。直到约 720 毫秒，网盘才发出第一条 `/buy/ad/conf` 请求。

这个顺序解释不了客户端怎么挑选广告，却给了我一个很实用的判断依据。**要拦住第一批广告连接，等到看到 `splashMode` 再动手就晚了。**

## 三、用两条请求给规则脚本计时

把这批广告域名直接写成 `DOMAIN,...,REJECT` 最省事。问题是，别的 App 也在用同一批广告 SDK。我不想为了百度网盘的开屏，让这条规则全天生效。

于是我又看了看排在最前面的 `/xep/getcfg`。同一个路径连着请求了两次，一条带 `app=netdisk`，另一条带 `app=yike`。我把参数也加进匹配条件，只用前一条开始计时。

模块里有两个脚本入口，共用同一份 [pan-splash.js](https://github.com/Chogori0424/surge-rules/blob/main/modules/baidu-pan/pan-splash.js)。

- **PanSplashStart** 处理 HTTP 请求。遇到 `app=netdisk` 的启动配置就记下当前时间，随后遇到 `type=splashMode` 的开屏配置再更新一次。两条请求都原样放行。
- **PanSplashGate** 负责判断是否拦截。我把 20 个精确域名放在 Surge [逻辑规则](https://manual.nssurge.com/rules/logical.html)的前半段，域名匹配后才运行[规则脚本](https://manual.nssurge.com/scripting/rule.html)。

脚本里真正做判断的就这几行，时间单位是毫秒。

```js
const age = now - Number($persistentStore.read(key));
const retry = /^(?:ads-bid|adsbid|adxbid)\.leadmoad\.com$/i.test($request.hostname);
$done({matched: age >= 0 && age < (retry ? 15000 : 5000)});
```

这里有个容易忽略的细节。假设网盘启动后第 1 秒又请求了一次开屏配置，普通广告域名就会拦到第 6 秒。计时起点是**最近一次匹配到的请求**，每次命中都会往后顺延。

## 四、为什么给三个域名单独留了 15 秒

最初所有域名都拦 5 秒。启用后第一次测试没看到广告，停用模块，美团酒店又出现了。补上两个备用域名再启用，下一轮却弹出了一张婴儿车广告。

那次开屏上报的渠道是 `vlion`。我把同一轮里反复被拒绝的连接单独筛出来，发现 `adsbid.leadmoad.com` 在最后一条开屏配置请求发出约 **5.08 秒** 后又连上了，已经收到了数据。

这条连接发生时，婴儿车广告早就显示了。它有没有给下一次启动预加载素材，我没法从这份记录里确认。能确定的是，5 秒挡不住后续重试。

我把 `ads-bid`、`adsbid` 和 `adxbid` 这三个 `leadmoad.com` 下的主机单独调到 15 秒，其余 17 个维持 5 秒。后来复测，其中一轮在启动配置请求发出将近 14 秒时，还能看到 `ads-bid.leadmoad.com` 的重试被拒绝。

## 五、真机复测

测试环境是百度网盘 iOS 13.40.5、Surge iOS 6.100.0，网络为 Wi-Fi。保留原有 Surge 规则，没清缓存，也没重装网盘。每轮都从后台划掉 App 再打开。

| 测试条件 | 实际结果 |
| --- | --- |
| Map Local 将开屏配置置零 | 第一次进首页，第二次仍显示美团广告 |
| 停用新增模块 | 美团酒店倒计时和摇一摇跳转恢复 |
| 启用本地版 1.2.0 | 连续三次冷启动均进入首页，未见第三方开屏广告 |

最后三轮我同时看了镜像画面和 Surge 记录。每轮都有广告连接被拒绝。等拦截时间过去，再用 `rule match` 查穿山甲和 `adsbid.leadmoad.com`，两者都重新匹配到我原来的直连规则。

百度网盘自己的“美好由我，全盘掌握”启动画面仍然保留。三次结果只代表这台手机当晚的表现，蜂窝网络、长期使用以及仅启用这个模块的效果都还没测。

## 六、模块安装<span id="install"></span>

[模块订阅地址](https://raw.githubusercontent.com/Chogori0424/surge-rules/main/modules/baidu-pan/BaiduPan-Splash.sgmodule) · [GitHub 源码和测试用例](https://github.com/Chogori0424/surge-rules/tree/main/modules/baidu-pan)

复制上面的订阅链接，在 Surge iOS 的模块管理里添加远程模块。使用规则模式，开启脚本和 MITM，并确认已信任自己生成的 Surge CA 证书。远程版会自动加载同目录的脚本，和这次实测的本地版只差脚本地址。装过本地版的，只启用一份即可。

安装前有两点需要留意。

- 模块会把 `pan.baidu.com` 加入 MITM。脚本只保存一个时间戳，但 Surge 的 HTTPS 解密范围覆盖这个主机上的其他请求。
- 规则按域名和时间判断，无法区分发起连接的 App。如果刚打开网盘就切到其他 App，同一批广告域名也可能暂时被拦。排查时可以只关掉“百度网盘开屏去广告”，保留其他规则做对照。
