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

1. 先拦截指定 ULA 前缀，再处理局域网、Google 国内例外、私享空间与 Emby。
2. [Telegram 分区](docs/Telegram-routing.md)优先于通用 Telegram 规则。AI 使用明确域名和后缀，GitHub 在微软之前单独分流。
3. 由 `GEOSITE,category-ads-all` 统一拦截广告域名。YouTube 附加 gvt2.com，微软和苹果国内分类优先直连，国际分类沿用对应策略组。保留部分登录和商店域名作为补充。
4. Steam 下载沿用通用分流。其余流量依次匹配 cn、geolocation-!cn、GEOIP CN 和最终兜底。分类交集优先直连，前面的专用规则除外。

参见[地区与自动测速](docs/Region-node-groups.md)。切换前核对生成结果包含 telegram、category-ads-all、youtube、microsoft@cn、microsoft、apple-cn、apple、cn、geolocation-!cn 九个 GEOSITE 标签，确认规则集可下载，DNS 出口和所选地区有可用节点。

## 规则维护

模板中的 10 个远程规则集均由本仓库维护。转换器可以使用 CDN 缓存，客户端独立更新 GeoSite 和 GeoIP 数据库。

- 在 [LocalAreaNetwork.list](rules/LocalAreaNetwork.list) 中维护局域网直连。地址规则保留 `no-resolve`。必须先匹配 `Block_ULA.list`，否则 `fdbd::/16` 会被更宽的 `fc00::/7` 放行。
- 广告拦截只依赖本地 GeoSite 的域名分类，旧广告表的关键词和 IP 规则不再单独生效。`🛑 全球拦截` 同时负责 ULA 前缀拦截，切换到 DIRECT 会同时放行两类请求。
- 流媒体及境外云主机按服务专用规则、通用域名、IP 归属及兜底顺序分流。

## 回退

回退时请从同一份备份恢复模板和自建规则列表。仅切换旧 INI 仍会引用 main 中的自建列表。

## 更新

1. 修改本仓库后，在 MiSub 刷新转换结果；如仍显示旧配置，可给 INI 地址加版本参数，例如 `?v=geo5`。
2. 在 OpenClash / 客户端更新订阅。

DNS 由 MiSub 内置生成器或「设置 → 服务集成 → DNS 覆写」管理。请保留 `🌐 DNS 出口` 策略组，否则 DNS 出口引用会失效。

编辑 INI 时保留 `ruleset=`、`custom_proxy_group=` 的顺序，不要用会合并同名键的 INI 读写器。

## 文件

```text
config/Home_Routing.ini   主配置
rules/LocalAreaNetwork.list 局域网直连与路由器管理域名
rules/AI_Platforms.list    AI 平台分流（Gemini、Claude、ChatGPT、反重力）
rules/GitHub.list          GitHub、Copilot、GHCR
rules/                     ULA、Emby、私享空间、Telegram 分区和兼容列表
docs/                      地区组与 Telegram 分区说明
```

## 许可与来源

Copyright © 2026 imauzzc。配置、列表及文档按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans) 发布。模板及部分规则改编自 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)，来源和修改记录见 [LICENSE](LICENSE)。当前模板不从该项目下载规则集。
