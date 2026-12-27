# Loon 与 Mihomo 分流规则

按表中顺序匹配。订阅文件只包含匹配条件，出口由客户端指定。点击文件名可获取 `main` 分支的原始文本。

| 文件 | 规则数 | 范围 |
| --- | ---: | --- |
| [MyDirect.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyDirect.list) | 6 | 个人直连，包含脉脉 |
| [MyGlobal.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyGlobal.list) | 4 | 个人代理，包含 Catbox |
| [AI.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/AI.list) | 349 | AI 服务和编程助手 |
| [Trading.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Trading.list) | 109 | 证券与交易服务 |
| [TikTok.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/TikTok.list) | 81 | TikTok |
| [SteamDownload.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamDownload.list) | 8 | Steam 下载节点 |
| [SteamCN.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamCN.list) | 17 | Steam 国内服务 |
| [OneDrive.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/OneDrive.list) | 16 | OneDrive 和 SharePoint |
| [iCloud.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/iCloud.list) | 61 | iCloud 云服务 |
| [Apple.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Apple.list) | 1,523 | Apple 账户、App Store 和系统服务 |
| [Microsoft.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Microsoft.list) | 651 | Microsoft 和 Office |
| [Speedtest.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Speedtest.list) | 8 | 测速服务 |
| [GlobalProxy.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/GlobalProxy.list) | 8,458 | 通用代理，含 Telegram、GitHub、社交媒体、Google 和 Steam 国际服务 |

## 使用说明

- Loon 用远程规则订阅，Mihomo 的 `rule-providers` 使用 `behavior: classical` 和 `format: text`。
- 先匹配 OneDrive，再匹配 Microsoft。iCloud 放在 Apple 前面。SteamDownload、SteamCN 和其他专用规则放在 GlobalProxy 前面。
- GlobalProxy 排除了已识别的 Netflix、Disney+、Spotify 和 YouTube 专用条目。共享域名及 IP 仍可能匹配其他规则。最终出口取决于客户端的剩余规则和兜底策略。
- 旧版订阅仍引用 `direct.yaml`、`steam_download.yaml` 和 `trading.yaml`，因此保留这三个兼容文件。新配置统一使用上表中的 `.list` 文件。

## 规则来源

这是手动整理的静态版本。MyDirect 合并原直连和脉脉规则，MyGlobal 合并原代理和 Catbox 规则。Trading 和 SteamDownload 沿用仓库原有内容。

其余列表从已有订阅与以下上游整理，做了分类、去重、兼容性过滤和例外处理。保留原作者的许可和署名。

- [blackmatrix7 / ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 提供 Apple、Microsoft、iCloud、OneDrive、Steam、Speedtest 及其他服务规则。见 [GPL v2](LICENSES/GPL-2.0.txt)。
- [Loyalsoldier / clash-rules](https://github.com/Loyalsoldier/clash-rules) 提供 GFW、Google、iCloud 和 Telegram 网段等规则。见 [GPL v3](LICENSES/GPL-3.0.txt)。
- [ACL4SSR / ProxyGFWlist](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/ProxyGFWlist.list) 提供综合代理规则。
- [dorokuma / mihomo-rules](https://github.com/dorokuma/mihomo-rules) 和 [可莉的 Loon 规则](https://kelee.one/) 提供 AI、TikTok 等分类的部分匹配条件。
