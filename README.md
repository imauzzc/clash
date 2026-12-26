# Clash 订阅转换规则

供 MiSub / Subconverter 使用的自定义规则模板，维护业务分流、地区节点和 Telegram 目标 IP 分区。

## 使用

在 MiSub 的「设置 → 服务集成 → 规则与配置方案」中填写：

```text
https://raw.githubusercontent.com/imauzzc/clash/main/config/Home_Routing.ini
```

这是转换模板，需配合节点订阅生成 Clash / Mihomo 配置，不能直接当成节点订阅导入。转换时保持 `sort=false`。

## 混合分流

目标客户端为 Mihomo，需要 GeoSite.dat 和支持 CN 的 GeoIP 数据。转换器应能透传 `[]GEOSITE`。按下列顺序首匹配生效。

1. 拦截指定 ULA 前缀，处理局域网和 Google 国内例外，再由上游自动更新的轻量广告规则 [AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule)（`AWAvenue-Ads-Rule-Surge-RULE-SET.list`，约 1,000 条）过滤常见广告与埋点，替代体积庞大的 `GEOSITE,category-ads-all` 以降低路由器内存占用。广告规则优先于下面所有业务，无额外白名单。
2. 依次匹配私享空间、Emby、[Telegram 分区](docs/Telegram-routing.md)、AI、GitHub 和 YouTube。GitHub 使用 `GEOSITE,github`，部分库也会将 npm 归入此组。
3. 微软及苹果国内分类优先直连，国际分类沿用对应策略组。保留部分登录和商店域名作为补充。
4. Steam 下载沿用通用分流。其余流量依次匹配 cn、geolocation-!cn、GEOIP CN 和最终兜底。分类交集优先直连，前面的专用规则除外。

参见[地区与自动测速](docs/Region-node-groups.md)。切换前核对生成结果包含 telegram、github、youtube、microsoft@cn、microsoft、apple-cn、apple、cn、geolocation-!cn 九个 GEOSITE 标签，确认规则集可下载，DNS 出口和所选地区有可用节点。

## 规则维护

模板中的 8 个自建远程规则集由本仓库维护，广告规则直接引用上游 [AWAvenue-Ads-Rule](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) 并由客户端定时自动更新。转换器可以使用 CDN 缓存，客户端独立更新 GeoSite 和 GeoIP 数据库。

- 在 [LocalAreaNetwork.list](rules/LocalAreaNetwork.list) 中维护局域网直连。地址规则保留 `no-resolve`。必须先匹配 `Block_ULA.list`，否则 `fdbd::/16` 会被更宽的 `fc00::/7` 放行。
- 广告拦截使用上游轻量规则 `AWAvenue-Ads-Rule-Surge-RULE-SET.list`，避免加载 20 万+ 行的 `GEOSITE,category-ads-all`。`🛑 全球拦截` 同时负责 ULA 前缀拦截，切换到 DIRECT 会同时放行两类请求。
- 流媒体及境外云主机按服务专用规则、通用域名、IP 归属及兜底顺序分流。

## 版本切换和验证

旧订阅可能仍引用已移除的 GitHub 和 Telegram 兼容表，请重新转换模板并更新订阅。局域网保留私有地址与本地域名，厂商公网管理域名按通用规则处理。若设备管理页面无法访问，可使用局域网 IP 或在 LAN 表中只补实际使用的域名。

AI 仅将 chatgpt.livekit.cloud 及其子域名归入语音专用匹配。广告库可能优先拦截部分登录、功能开关和遥测域名。更新后请重点检查登录、对话、语音和 Copilot，结合实际命中记录判断是否需要例外。

## 自动检查

[Validate routing](https://github.com/imauzzc/clash/actions/workflows/validate.yml) 在推送、拉取请求、手动运行和每周一 06:23（UTC+8）执行。任务只有仓库读取权限，使用模拟节点，不访问私人订阅。上游变化会使检查失败，需人工核对后再改规则。

- 在仓库根目录运行 `python3 scripts/validate_rules.py` 检查文件、重复域名、后缀覆盖、CIDR 和地区交叉。可加 `--telegram cidr.txt --geosite GeoSite.dat` 对照 [Telegram 官方清单](https://core.telegram.org/resources/cidr.txt) 及本地数据库。
- 按工作流指定版本将 MiSub 放入 `.ci/misub`，执行 `npm install --prefix .ci --ignore-scripts js-yaml@4.1.1` 和 `node scripts/test_misub.mjs`，验证两种下载路径、策略组引用、节点筛选和转换顺序。

## 回退

回退时请从同一份备份恢复模板和自建规则列表。仅切换旧 INI 仍会引用 main 中的自建列表。

## 更新

1. 修改本仓库后，在 MiSub 刷新转换结果；如仍显示旧配置，可给 INI 地址加版本参数，例如 `?v=geo6`。
2. 在 OpenClash / 客户端更新订阅。

DNS 由 MiSub 内置生成器或「设置 → 服务集成 → DNS 覆写」管理。请保留 `🌐 DNS 出口` 策略组，否则 DNS 出口引用会失效。

编辑 INI 时保留 `ruleset=`、`custom_proxy_group=` 的顺序，不要用会合并同名键的 INI 读写器。

## 文件

```text
config/Home_Routing.ini   主配置
rules/LocalAreaNetwork.list 局域网地址和本地域名
rules/AI_Platforms.list    AI 平台分流（Gemini、Claude、ChatGPT、反重力）
rules/                     ULA、Emby、私享空间、Telegram 分区列表
docs/                      地区组与 Telegram 分区说明
```

## 许可与来源

Copyright © 2026 imauzzc。配置、列表及文档按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans) 发布。模板及部分规则改编自 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)，来源和修改记录见 [LICENSE](LICENSE)。当前模板不从该项目下载规则集。
