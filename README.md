# Loon 与 Mihomo 分流规则

## 分流顺序

Loon 和 Mihomo 按下表从上到下匹配 13 份业务规则，命中第一条后停止。点击文件名可查看原始订阅内容。`DIRECT` 固定直连，`Global` 按顺序自动切换，其余业务组各自保存手动选择。

| 分流规则 | 策略组名称 | 出口与选择方式 |
| --- | --- | --- |
| [MyDirect.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyDirect.list) | DIRECT | 固定直连 |
| [MyGlobal.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/MyGlobal.list) | Global | 故障转移，美国 → 新加坡 → 日本 → 香港 → 手动 |
| [AI.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/AI.list) | AI | 美国 / 新加坡 / 日本 / 香港 |
| [Trading.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Trading.list) | Trading | 美国 / 新加坡 / 日本 / 香港 |
| [TikTok.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/TikTok.list) | TikTok | 美国 / 新加坡 / 日本 / 香港 |
| [SteamDownload.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamDownload.list) | DIRECT | 固定直连 |
| [SteamCN.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/SteamCN.list) | DIRECT | 固定直连 |
| [OneDrive.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/OneDrive.list) | OneDrive | DIRECT / 美国 / 新加坡 / 日本 / 香港 |
| [iCloud.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/iCloud.list) | iCloud | DIRECT / 美国 / 新加坡 / 日本 / 香港 |
| [Apple.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Apple.list) | Apple | DIRECT / 美国 / 新加坡 / 日本 / 香港 |
| [Microsoft.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Microsoft.list) | Microsoft | DIRECT / 美国 / 新加坡 / 日本 / 香港 |
| [Speedtest.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/Speedtest.list) | Speedtest | DIRECT / 美国 / 新加坡 / 日本 / 香港 |
| [GlobalProxy.list](https://raw.githubusercontent.com/iknowzxc/proxy_rule/main/GlobalProxy.list) | Global | 故障转移，美国 → 新加坡 → 日本 → 香港 → 手动 |

### 匹配优先级

- `MyDirect` 和 `MyGlobal` 优先匹配个人例外。`MyGlobal` 与表末的 `GlobalProxy` 共用 `Global`，两者的匹配优先级不同。
- `AI`、`Trading` 和 `TikTok` 可分别选择地区。AI 专用域名先于 Microsoft 和 Google 通用规则匹配。
- Steam 下载和国内服务优先直连。`dl.steam.clngaa.com` 命中 `SteamDownload`，`cm.steampowered.com` 命中 `SteamCN`，国际商店 `store.steampowered.com` 命中 `GlobalProxy`。
- `OneDrive` 先于 `Microsoft`，`iCloud` 先于 `Apple`。这样可以单独切换云服务的出口。
- `GlobalProxy` 最后匹配 Telegram、GitHub、社交媒体、Google、Steam 国际服务和其他通用代理域名。已识别的 Netflix、Disney+、Spotify 和 YouTube 专用规则不纳入该列表。

表中仅列出业务规则。局域网、广告拦截、国内地址和插件规则由各客户端单独处理。未命中任何规则的流量走 `Final`，可选美国 / 新加坡 / 日本 / 香港 / DIRECT，默认选美国。将 `Final` 切到 `DIRECT` 不影响 `Global`。

### 故障转移与手动选择

- **Global** 按美国 → 新加坡 → 日本 → 香港 → 手动的顺序，使用健康检查通过的首个候选。GitHub 和 Catbox 分别命中 `GlobalProxy` 和 `MyGlobal`，都按这个顺序选择出口。
- **美国** 优先使用 PanStar 美国，先尝试 VLESS，再尝试 Hysteria 2。两者均不可用时切到 FC 美国。只有美国组整体不可用时，`Global` 才继续尝试新加坡。
- **新加坡、日本、香港** 各自只使用当地的 FC 测速组。四个 FC 地区组的测速容差均为 100 ms。直接选定某个地区时，地区组只在本地区内切换。
- **手动** 是 `Global` 的最后一个候选。可从全部有效节点中指定一个节点，列表已过滤流量、到期等提示。Loon 和 Mihomo 分别保存所选节点。

## 使用说明

- Loon 订阅远程规则，Mihomo 的 `rule-providers` 使用 `behavior: classical` 和 `format: text`。文件内仅包含匹配条件，策略组在客户端指定。
- Mihomo 通过 `美国` 组下载全部 13 份业务规则，两条备用 DNS（`1.1.1.1` 和 `8.8.8.8` 的 DoH）也固定走 `美国`。即使 `Global` 切到其他地区，规则下载和备用 DNS 仍走 `美国`。
- 统一订阅上表中的 `.list` 文件。旧配置中的个人直连、Steam 下载和交易规则分别迁移到 `MyDirect.list`、`SteamDownload.list` 和 `Trading.list`。

## 规则维护

- 直接编辑 `MyDirect.list`、`MyGlobal.list`、`Trading.list`、`SteamDownload.list`。生成器不会改写这四份文件。
- 另外九份从 [上游清单](scripts/sources.json) 生成。在 [overrides](overrides) 中编辑同名 JSON，`add` 用于补充，`remove` 用于排除。两项都写完整规则行，不带策略名。
- `GlobalProxy` 分别读取 Telegram、GitHub、Steam、社交媒体、Google 和 GFW 规则，合并去重后仍只发布一个 `GlobalProxy.list`。AI 和 TikTok 保留现有补充规则，按上表顺序优先匹配。
- [分流测试](scripts/routes.json) 按表中顺序检查各域名首次命中的业务规则。插件、DNS 和真实网络连通性需在设备上另行验证。

### GitHub Actions

[Update rules](https://github.com/iknowzxc/proxy_rule/actions/workflows/update-rules.yml) 计划每天北京时间 04:17 运行。推送相关文件时只做检查。手动运行默认也只检查，勾选 `publish` 才允许写入 `main`。

1. 下载并检查上游，默认走 GitHub Raw，失败后重试并尝试同一仓库的 jsDelivr 地址。空文件、错误页面、无法解析的规则、数量低于基线 80% 或高于 125% 都会阻止发布。
2. 合并并应用例外，检查分流顺序、流媒体冲突和 Mihomo 配置。查看运行摘要中的增删明细。关键词、IP 网段、受保护的共享域和大批量变更，以及 AI 和 TikTok 的规则删除，仍会暂停整次发布。
   - AI 和 TikTok 已有且仍保留的域名后缀会覆盖其子域名。生成器跳过这些重复新增项。
   - 其他未经认可的 AI 和 TikTok 新域名会出现在运行摘要的待审清单中。Actions 给出警告，将这些新规则排除在候选文件之外，其余通过校验的变更可照常发布。
   - 复核后，将认可的域名加入 [分流测试](scripts/routes.json) 中对应的分类。需要长期排除时，把完整规则写入对应 `overrides` 文件的 `remove`。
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
