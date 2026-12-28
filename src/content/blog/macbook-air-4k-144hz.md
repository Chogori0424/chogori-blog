---
title: 'Mac 外接 4K 屏重启就黑，别漏了另一个口上的扩展坞'
description: '显示器直连 Mac，扩展坞的 HDMI 口一直空着。我换过好几根线，最后把合盖时的刷新率从 160Hz 改到 144Hz，保留了 10 位 HDR 和 2.5G 网口。'
category: '个人日志'
tags: ['MacBook Air', 'macOS', 'ROG XG27UCS', 'USB-C', '显示器', 'AI 排障']
pubDate: '2026-12-23'
heroImage: '../../assets/mac-144hz.svg'
heroImageAlt: 'MacBook Air 外接 4K 显示器，刷新率从 160 Hz 调至 144 Hz'
---

三个月来，我的 Mac 一重启，外屏就可能黑掉。办法是开盖，把刷新率降到 60Hz，亮了再调回 160Hz。同一台屏、同一根线能稳定用一整天，平时休眠唤醒也正常，拔掉线再插回去却可能又没信号。

<aside style="margin:1.4em 0;padding:1em 1.2em;border-left:4px solid #279887;background:color-mix(in srgb,#279887 8%,transparent);border-radius:0 10px 10px 0;line-height:1.85"><strong>先说结果</strong><br>问题和另一个口上的扩展坞有关。我现在把<strong>合盖时的外屏固定在 4K 144Hz，保留 HDR</strong>。<br>带坞重启只验证了一次，顺利进了桌面，热插拔时仍短黑过一次。两次开机之间我也改过 HDR 偏好、停用了旧脚本。这次只测了手上这只带 HDMI 的扩展坞，没用纯数据集线器做对照。</aside>

## <span id="一台屏幕两根-usb-c-线">设备和接法</span>

我平时合盖用 [M5 MacBook Air](https://www.apple.com/newsroom/2026/03/apple-introduces-the-new-macbook-air-with-m5/)，MagSafe 单独供电。[华硕 ROG Strix XG27UCS](https://rog.asus.com/monitors/27-to-31-5-inches/rog-strix-xg27ucs/) 通过 USB-C 直连，走 DisplayPort Alt Mode，实际输出 3840 × 2160，桌面缩放相当于 1920 × 1080。另一个口接绿联九合一，主要用它的 2.5G 网口和 USB 接口。排查当天系统是 macOS 27.4 测试版，构建号 `26D5036l`，九月底的版本我记不准了。

<figure style="margin:1.6em 0"><a href="/uploads/mac-144hz/ports.svg" style="display:block"><img width="1080" height="558" loading="lazy" decoding="async" src="/uploads/mac-144hz/ports.svg" alt="2 号口直连显示器，1 号口接绿联 CM886，HDMI 空着" style="display:block;width:100%;height:auto;margin:0" /></a><figcaption style="font-size:.85em;margin-top:.6em">复现故障时的接法。日志里的 atc0 对应 1 号口，图中不表示接口与 MagSafe 的距离。</figcaption></figure>

## <span id="今天换个问法两个-160hz-到底差在哪儿">同样是 160Hz，信号不一样</span>

<span id="九月底我觉得多半是线的问题"></span>九月底，我先怀疑线。USB4 线、雷电线陆续换了好几根，没用。我也找过 Apple 官方客服，一度怀疑是系统版本的问题。最早陪我查的印象里是当时最新的 GPT-6.1 Sol，那次没解决。后来 Opus 5.5 写了个自动切刷新率的程序。直到今天，我和 GPT-6.3 Astra 才把黑屏和正常显示时的底层记录对上。

我们先启动采集程序，再拔线。程序在连接变化时自动存快照，我负责记下屏幕到底亮没亮。下表里，我最想比的是 B 和 D。

| 现场 | macOS 模式编号 | 外屏颜色格式 | 我看到的画面 |
| --- | --- | --- | --- |
| A · 拔线前 160Hz | 149 | RGB 10 位 HDR | 正常 |
| B · 重插后 160Hz | 149 | YCbCr 4:2:2 8 位 SDR | 黑屏 |
| C · 降到 60Hz | 156 | YCbCr 4:2:2 8 位 SDR | 恢复 |
| D · 再回 160Hz | 149 | RGB 10 位 HDR | 正常 |

两次的模式编号都是 149。显示器提供的身份与能力信息（EDID）逐字节相同，DisplayPort 都曾跑到四通道 HBR3，每通道 8.1Gb/s。B 那张快照里，Mac 甚至认为外屏在线、活动、没有休眠。

差别藏在输出格式里。黑屏那段是 8 位、有限范围的 YCbCr 4:2:2，显示流压缩（DSC）关闭。恢复后是 10 位、全范围 RGB，HDR10 和 DSC 都开着。可同样的 8 位格式到了 60Hz 又能亮，单凭颜色格式还解释不了黑屏。

## <span id="没插-hdmi-的扩展坞为什么也来申请显示资源">另一个口上的扩展坞</span>

下午 1 点 22 分，显示器接在 2 号口。异常请求来自 1 号口。

<pre><code>13:22:09.418  atc0   HPD 0-&gt;0
13:22:09.418  atc0   action=DisplayRequest
13:22:09.420  atc0   inactive sink</code></pre>

这是同一端口的三条日志摘录。热插拔检测信号（HPD）一直是低电平，端口驱动仍然发出了显示请求，紧接着又报告没有活动的接收端。我看了一眼桌上的扩展坞，HDMI 口从头到尾都空着。

<figure style="max-width:32rem;margin:1.5em auto"><div style="overflow:hidden;border-radius:12px"><img src="/uploads/mac-144hz/cm886.webp" width="800" height="800" alt="绿联 CM886 九合一的网口、HDMI 和 USB 接口" style="display:block;width:100%;height:auto;margin:-20% 0 0" /></div><figcaption style="font-size:.85em;margin-top:.6em">图源为 <a href="https://www.lulian.cn/product/1411.html">绿联 CM886，货号 55543</a>。图中标作“千兆网口”的 RJ45 实际支持 2.5GbE。</figcaption></figure>

- 拔掉扩展坞，合盖重插显示器，按键能唤醒了。看日志才发现，我顺手把显示器从 2 号口换到了 1 号口，一次改了两个变量。
- 显示器留在 1 号口，把扩展坞接到另一边。画面正常。再单独拔插显示器线，合盖又叫不醒了。
- 先让显示器出画面，再接扩展坞，160Hz HDR 和 2.5G 网卡可以一起工作。不接扩展坞重启，开机就有画面。

还有一轮，黑屏后只拔扩展坞没用，我又重插了显示器线才恢复。那次还有程序自动降到了 60Hz，没法单独判断重插效果。就我这套设备而言，两者能同时工作，不代表能同时唤醒成功。

## <span id="我差点下单换了个网卡">160Hz 要两条管线，144Hz 只要一条</span>

显示管线是 Mac 内部处理画面的通路，跟线里的四条 DisplayPort 传输通道是两回事。我们翻回黑屏时保存的设备树，逐项查看这台屏在不同刷新率下能选的颜色模式。

在我的 Mac 和 XG27UCS 上，4K 160Hz 的 10 位 RGB HDR 选项需要两条显示管线。只分到一条时，160Hz 只剩 8 位 4:2:2 SDR。换成 144Hz，一条就能保留 10 位 RGB HDR，仍然使用 DSC。

| 4K 刷新率 | 显示管线 | 可选 10 位 RGB HDR |
| --- | --- | --- |
| 160Hz | 1 条 | 否 |
| 160Hz | 2 条 | 是 |
| 144Hz | 1 条 | 是 |
| 120Hz | 1 条 | 是 |

以上是这台 Mac 的模式表。120Hz 只查了可选模式，没做重插测试。

我当时已经在比较绿联 35887 和 55092，打算换个网卡。看到这里，想先试试给扩展坞留一条显示管线。原本我想降到 120Hz，现在看来，可以先试 144Hz。

[Apple 的 M5 MacBook Air 外屏规格](https://support.apple.com/zh-cn/122212)列出单外屏最高 4K 240Hz，双外屏各最高 4K 144Hz。这个数字和我的结果相符，但官方没有在这里定义所有显示器的单管线 HDR 上限。

## <span id="144hz-第一次重插亮了又黑了">改成 144Hz 之后</span>

下午 2 点 32 分，我保留原来的线材、供电和扩展坞，只把合盖刷新率改成固定 144Hz。系统读回约 143.85Hz，单管线、RGB 10 位、HDR10、DSC 开启。缩放和颜色描述文件没变。

第一次合盖重插，按键能叫醒外屏了。过了一会儿，画面又丢了一次。

| 当地时间 | 重插后的系统记录 |
| --- | --- |
| 14:36:27.87 | 外屏首次进入 144Hz，RGB 10 位，DSC 开启 |
| 14:36:38.44 | 扩展坞一侧的十秒定时器到期，DisplayCrossbar 重新分配显示管线 |
| 14:36:38.87 | Mac 进入合盖休眠 |
| 14:36:48.35 | 输入设备触发完全唤醒 |
| 14:36:49.56 | 系统再次读到外屏为 144Hz HDR |

下面是这次重插时的 macOS 统一日志节选，只保留时间和消息片段。定时器到期仅 1 毫秒后，DisplayCrossbar 就记录了管线重新分配。

<pre><code>14:36:38.443  10 second _inactiveSinkDisplayReleaseTimer expired, _sinkInactive=1
14:36:38.444  reallocate for newly available peer pipes
14:36:38.871  Entering DarkWake state due to &#x27;Clamshell Sleep&#x27;
14:36:48.345  DarkWake to FullWake from Deep Idle [CDNVA] : due to HID Activity
14:36:49.518  set_mode: timingID: 93 colorID: 112</code></pre>

Mac 重新分配了显示管线。USB-C 连接标识没变，外屏却暂时从在线列表里消失了。上盖关着，系统判断外接桌面已经不在，于是进入合盖休眠。约 10 秒后，日志里出现键盘输入，画面恢复。这 10 秒是休眠到键盘唤醒的间隔，不代表干等就会亮。

<span id="下午-2-点-43-分我带着扩展坞重启了"></span>下午 2 点 43 分，我带坞重启一次，外屏和 2.5G 网口都正常。网口协商到 2500Base-T 全双工，外屏在启动过程中短暂选过 160Hz，最后回到了保存的 144Hz HDR。

我分别截取了当天两次开机后的前 90 秒，只统计外屏相关事件。

| 事件 | 09:17 · 160Hz | 14:43 · 144Hz |
| --- | ---: | ---: |
| 链路训练 | 4 次 | 1 次 |
| 接收端状态超时 | 2 次 | 0 次 |
| HPD 拉低 | 2 次 | 0 次 |

链路训练是 Mac 和显示器建立传输连接时的调试过程。两次开机里，记录到的链路训练结果都返回成功，下午这次只用了一次，耗时 64 毫秒。早上那次却在连上以后反复掉线。表中的“接收端状态超时”，指 Mac 等待显示器报告视频状态，直到超时也没等到。

## <span id="回头看opus-写的脚本为什么有时管用">旧脚本为什么时灵时不灵</span>

Opus 写的 `relink` 会把刷新率降到 60Hz，等一会儿再切回 160Hz。12 月 16 日有一次，两次切换只隔了五秒。下面是北京时间的日志摘录。

<pre><code>13:48:01  XG27UCS  3840×2160  160Hz → 60Hz   true
13:48:06  XG27UCS  3840×2160   60Hz → 160Hz  true</code></pre>

两行 `true` 只能说明系统接受了切换请求。后来我把脚本改成每次开机登录后跑一次。今天早上 9 点 18 分，日志里只有一句 `no active XG27UCS, skipping`。外屏已经掉出活动列表，脚本找不到能切换的对象。

今天下午手动复现时，我们把切换请求和显示管线的分配放在一起看。

| 时间 | Mac 做了什么 |
| --- | --- |
| 13:12:06 | 提交切换到 60Hz 的请求 |
| 13:12:15 | 空闲端口的释放定时器到期，显示资源重新分配 |
| 13:12:16 | WindowServer 再次把外屏设为 60Hz |
| 13:12:49 | 尝试回到 160Hz，仍是 8 位 4:2:2 |
| 13:13:01、13:13:10 | HPD 两次拉低，外屏又掉了 |
| 13:14:49 | 在 60Hz 下打开外屏 HDR |
| 13:15:04 | 回到 160Hz，RGB 10 位、DSC 开启，画面稳定 |

我的推测是，60Hz 可能让外屏先用较少的显示管线亮起来。等待期间，如果扩展坞一侧的空闲定时器到期，Mac 就有机会重新分配显示管线。此时再上 160Hz，可能正好具备恢复高刷的条件。旧脚本只等几秒，并不知道定时器什么时候到期。

12 月 16 日那次没有同步的底层记录，没法验证这个推测。今天 13:12:15 已经重新分配了显示管线，第一次升回 160Hz 还是掉了。后来我在 13:14:49 又打开了 HDR，到 13:15:04 才稳定。**中间多改了一个变量，不能把恢复单独归功于显示管线释放。**

## 你可以这样排查

1. 安全推出扩展坞上连接的存储设备。
2. 显示器的接口、线材和供电都不动，只拔掉另一个口上的扩展坞。
3. 重复平时最容易黑屏的操作，记下屏幕能否亮起、亮起后有没有再掉线。
4. 如果表现有区别，接回扩展坞，在平时用的开盖或合盖状态下把外屏固定到 144Hz，再试几次。我的模式表里也有 120Hz，但我没做过 120Hz 重插测试。

我的开盖配置还留在 160Hz，合盖用 144Hz HDR。只测了这一只带 HDMI 的扩展坞，没用纯数据集线器做对照。两次开机之间还调整过 HDR 偏好，停用了旧脚本。带坞重启成功了一次，热插拔仍短黑过一次，长期表现还得靠日常观察。
