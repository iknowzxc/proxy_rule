# Loon 与 Mihomo 分流规则

## 分流顺序

两端按下表从上到下匹配 13 份业务规则，命中第一条后停止。点击文件名可查看原始订阅内容。`DIRECT` 固定直连，其余策略组均可手动选择出口。

| 分流规则 | 策略组名称 | 策略组功能（均为手动选择） |
| --- | --- | --- |
| [MyDirect.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyDirect.list) | DIRECT | — |
| [MyGlobal.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyGlobal.list) | PROXY | 从全部有效节点中手动选择 |
| [AI.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/AI.list) | AI | 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [Trading.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Trading.list) | Trading | 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [TikTok.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/TikTok.list) | TikTok | 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [SteamDownload.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamDownload.list) | DIRECT | — |
| [SteamCN.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamCN.list) | DIRECT | — |
| [OneDrive.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/OneDrive.list) | OneDrive | DIRECT / 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [iCloud.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/iCloud.list) | iCloud | DIRECT / 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [Apple.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Apple.list) | Apple | DIRECT / 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [Microsoft.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Microsoft.list) | Microsoft | DIRECT / 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [Speedtest.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Speedtest.list) | Speedtest | DIRECT / 美国 / 新加坡 / 日本 / 香港 / PROXY |
| [GlobalProxy.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/GlobalProxy.list) | PROXY | 与 MyGlobal 共用 PROXY |

### 匹配优先级

- 个人例外最先匹配。`MyDirect` 强制直连，`MyGlobal` 和末尾的 `GlobalProxy` 共用同一个 `PROXY` 选择。
- `AI`、`Trading`、`TikTok` 各自记住出口。只有选中 `PROXY` 的组才跟随它切换节点。AI 专用域名先于 Microsoft 和 Google 通用规则匹配。
- Steam 下载和国内服务优先直连。`dl.steam.clngaa.com` 命中 `SteamDownload`，`cm.steampowered.com` 命中 `SteamCN`，国际商店 `store.steampowered.com` 命中 `GlobalProxy`。
- `OneDrive` 先于 `Microsoft`，`iCloud` 先于 `Apple`。这样可以单独切换云服务的出口。
- `GlobalProxy` 最后匹配 Telegram、GitHub、社交媒体、Google、Steam 国际服务和其他通用代理域名。已识别的 Netflix、Disney+、Spotify 和 YouTube 专用规则不纳入该列表。

表中只列业务规则。局域网、广告拦截、国内地址和插件等规则由各客户端单独处理。未命中任何规则的流量走 `Final`，手选顺序为美国 / 新加坡 / 日本 / 香港 / PROXY / DIRECT，默认美国。将 `Final` 切到 `DIRECT` 时，`MyGlobal` 和 `GlobalProxy` 仍走 `PROXY`。

### 地区与节点

- **美国** 按顺序故障转移，优先使用 PanStar 美国（VLESS → Hysteria 2），不可用时切到 FC 美国。
- **新加坡、日本、香港** 和美国一样使用 `fallback`，各自只有同地区的 FC 测速组，组内节点由测速决定。整个地区不可用时不会自动切换到其他地区。四个 FC 地区组的测速容差均为 100 ms。
- **PROXY** 可手动指定单个节点，过滤流量、到期等提示。两端各自保存选择。直接选定节点后，该节点不可用时需手动切换。

## 使用说明

- Loon 订阅远程规则，Mihomo 的 `rule-providers` 使用 `behavior: classical` 和 `format: text`。文件内仅包含匹配条件，策略组在客户端指定。
- Mihomo 通过 `美国` 组下载上表的 13 份规则，两条备用 DNS 也走 `美国`。切换 `PROXY` 或 `Final` 不会改变这两项设置。
- 统一订阅上表中的 `.list` 文件。旧配置中的个人直连、Steam 下载和交易规则分别迁移到 `MyDirect.list`、`SteamDownload.list` 和 `Trading.list`。

## 规则维护

- 直接编辑 `MyDirect.list`、`MyGlobal.list`、`Trading.list`、`SteamDownload.list`。生成器不会改写这四份文件。
- 另外九份从 [上游清单](scripts/sources.json) 生成。在 [overrides](overrides) 中编辑同名 JSON，`add` 用于补充，`remove` 用于排除。两项都写完整规则行，不带策略名。
- `GlobalProxy` 分别读取 Telegram、GitHub、Steam、社交媒体、Google 和 GFW 规则，合并去重后仍只发布一个 `GlobalProxy.list`。AI 和 TikTok 保留现有补充规则，按上表顺序优先匹配。
- [分流测试](scripts/routes.json) 按表中顺序检查各域名首次命中的业务规则。插件、DNS 和真实网络连通性需在设备上另行验证。

### GitHub Actions

[Update rules](https://github.com/iknowzxc/proxy_rule/actions/workflows/update-rules.yml) 计划每天北京时间 04:17 运行。推送相关文件时只做检查。手动运行默认也只检查，勾选 `publish` 才允许写入 `main`。

1. 下载并检查上游，默认走 GitHub Raw，失败后重试并尝试同一仓库的 jsDelivr 地址。空文件、错误页面、无法解析的规则、数量低于基线 80% 或高于 125% 都会阻止发布。
2. 合并并应用例外，检查分流顺序、流媒体冲突和 Mihomo 配置。查看运行摘要中的增删明细。关键词、IP 网段、受保护的共享域和大批量变更需要人工复核。AI 和 TikTok 的删除以及未经认可的新域名也会暂停发布。
3. 仅定时任务或明确勾选发布的手动任务可以提交九份生成文件。无变化则跳过，遇到并发提交则停止。发布后由客户端按原有订阅周期更新。

### 本地检查

在仓库根目录执行以下命令。生成器只依赖 Python 标准库，第二步需要能执行 `mihomo`。输出单独写入 `candidate/`，不会替换订阅。

```sh
python3 -B -m unittest discover -s scripts
python3 -B scripts/build.py --output candidate --mihomo mihomo
```

## 规则来源

MyDirect 合并原直连和脉脉规则，MyGlobal 合并原代理和 Catbox 规则。Trading 和 SteamDownload 沿用仓库原有内容。

以下来源经分类、去重、兼容性过滤和例外处理，保留原作者的许可和署名。

- [blackmatrix7 / ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 提供 Apple、Microsoft、iCloud、OneDrive、Steam、Speedtest 及其他服务规则。见 [GPL v2](LICENSES/GPL-2.0.txt)。
- [Loyalsoldier / clash-rules](https://github.com/Loyalsoldier/clash-rules) 提供 GFW、Google、iCloud 和 Telegram 网段等规则。见 [GPL v3](LICENSES/GPL-3.0.txt)。
- [ACL4SSR / ProxyGFWlist](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/ProxyGFWlist.list) 提供综合代理规则。
- [dorokuma / mihomo-rules](https://github.com/dorokuma/mihomo-rules) 和 [可莉的 Loon 规则](https://kelee.one/) 提供 AI、TikTok 等分类的部分匹配条件。
- [MetaCubeX / meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 提供 AI、TikTok 分类。见 [GPL v3](LICENSES/GPL-3.0.txt)。
- [Sukka / Surge](https://github.com/SukkaW/Surge) 提供 [AIGC 规则](https://github.com/SukkaLab/ruleset.skk.moe/blob/master/List/non_ip/ai.conf)。见 [AGPL v3](LICENSES/AGPL-3.0.txt)。
