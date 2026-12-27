# merged-rules 去重与冲突整理报告

> 由 `scripts/build_merged_rules.py` 自动生成；原始 6 个上游 subtree 目录保持不变。
> **核心冲突优先级**：`reject > direct > proxy`（精确规则冲突时保留高优先级分类）。
> **输出格式**：Clash Classical YAML（兼容 Clash / Mihomo / FlClash，IP 规则统一附加 `no-resolve`）。

## 一、合并与去重统计

| 规则文件 | 原始有效条数 | 精确重复去除 | 跨类冲突去除 | 子域名/后缀冗余去除 | CIDR 合并去除 | 最终保留 | 文件大小 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `reject.yaml` | 272,486 | 7,534 | 0 | 1,507 | 0 | **263,445** | 10,372.9 KB |
| `private.yaml` | 160 | 0 | 0 | 0 | 0 | **160** | 6.1 KB |
| `direct.yaml` | 122,773 | 8,265 | 468 | 3,022 | 112 | **110,906** | 3,531.7 KB |
| `proxy.yaml` | 51,269 | 18,970 | 719 | 2,760 | 292 | **28,528** | 959.6 KB |
| `cncidr.yaml` | 16,434 | 1,823 | 0 | 0 | 3,617 | **10,994** | 453.8 KB |
| `tld-not-cn.yaml` | 817 | 0 | 0 | 0 | 0 | **817** | 21.1 KB |
| `microsoft.yaml` | 747 | 68 | 0 | 20 | 0 | **659** | 23.5 KB |
| `apple.yaml` | 2,753 | 55 | 0 | 186 | 942 | **1,570** | 58.2 KB |
| `google.yaml` | 112 | 0 | 0 | 0 | 0 | **112** | 4.7 KB |
| `telegramcidr.yaml` | 12 | 0 | 0 | 0 | 0 | **12** | 0.6 KB |
| `applications.yaml` | 98 | 0 | 0 | 0 | 0 | **98** | 3.1 KB |
| **合计** | **467,661** | **36,715** | **1,187** | **7,495** | **4,963** | **417,301** | — |

## 二、跨分类冲突处理明细（`reject > direct > proxy`）

- **`reject` 覆盖 `direct`**：移除 **468** 条（示例：`DOMAIN-SUFFIX,huang-biao.com`, `DOMAIN-SUFFIX,xulizui6.com`, `DOMAIN-SUFFIX,fastapi.net`, `DOMAIN-SUFFIX,xixhx.com`, `DOMAIN-SUFFIX,mvad.com`, `DOMAIN-SUFFIX,1haosuo.com`, `DOMAIN-SUFFIX,caomeixz7.xyz`, `DOMAIN-SUFFIX,vi-mayman.com`, `DOMAIN-SUFFIX,toponadss.com`, `DOMAIN-SUFFIX,chunyuqiufeng.com`）
- **`reject` 覆盖 `proxy`**：移除 **407** 条（示例：`DOMAIN,ads-integration.rustore.ru`, `DOMAIN-SUFFIX,featuregates.org`, `DOMAIN-SUFFIX,vid.me`, `DOMAIN-SUFFIX,badad.googleplex.com`, `DOMAIN-SUFFIX,madou.club`, `DOMAIN-SUFFIX,app-measurement-cn.com`, `DOMAIN-SUFFIX,salefile.googlecode.com`, `DOMAIN-SUFFIX,attributiontrackingga.googlecode.com`, `DOMAIN-SUFFIX,events.statsigapi.net`, `DOMAIN-SUFFIX,tubemogul.com`）
- **`direct` 覆盖 `proxy`**：移除 **312** 条（示例：`DOMAIN-SUFFIX,cloudflareglobal.net`, `DOMAIN-SUFFIX,hoyolab.com`, `DOMAIN-SUFFIX,inshotapp.com`, `DOMAIN-SUFFIX,itiger.com`, `DOMAIN-SUFFIX,samsungcloudcn.com`, `DOMAIN-SUFFIX,yunxi.net`, `DOMAIN-SUFFIX,bstatic.com`, `DOMAIN-SUFFIX,netbirds.com`, `DOMAIN-SUFFIX,biliintl.com`, `DOMAIN-SUFFIX,honkaiimpact3.com`）

## 三、已剔除的不兼容规则（Clash / Mihomo 不支持）

共剔除 **13** 条：

- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,iQiYi*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,PPStream*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,QIYI*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,QYPlayer*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,live4iphone*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,qqlive4iphone*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,TencentMidasConnect*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,MOO%E9%9F%B3%E4%B9%90*`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,QQ%E9%9F%B3%E4%B9%90`
- `direct` / `LM-Firefly-Rules/Domestic.list`（`unsupported:USER-AGENT`）：`USER-AGENT,TikTok*`
- `proxy` / `LM-Firefly-Rules/PROXY.list`（`unsupported:USER-AGENT`）：`USER-AGENT,InstantVideo.US*`
- `proxy` / `LM-Firefly-Rules/PROXY.list`（`unsupported:USER-AGENT`）：`USER-AGENT,Prime%20Video*`
- `proxy` / `LM-Firefly-Rules/PROXY.list`（`unsupported:USER-AGENT`）：`USER-AGENT,LINE%20TV*`

## 四、宽泛 `DOMAIN-KEYWORD` 规则提醒（建议按需审阅）

> `clash-rules-lite` 含少量宽泛关键词规则（如 `porn`、`sex`、`microsoft`、`xbox`），可能出现误伤（例如 `sex` 会命中 `essex.ac.uk`），此处忠实保留并集中列出，供你按需删减：

- **`reject.yaml`**（22 条）：`admarvel`, `admaster`, `admdfs`, `admobile`, `adnewnc`, `adsage`, `adsame`, `adsensor`, `adserver`, `adservice`, `adsmogo`, `adsrvmedia`, `adsserving`, `adsystem`, `adwords`, `appsflyer`, `googleads`, `omniture`, `porn`, `sex`, `uploadmobiledata`, `xvideos`
- **`direct.yaml`**（3 条）：`-tiktokcdn-com`, `microsoft`, `xbox`
- **`proxy.yaml`**（13 条）：`-spotify-com`, `.hbogoasia.`, `abematv.akamaized.net`, `avoddashs`, `bbcfmt`, `dualstack.apiproxy-`, `dualstack.ichnaea-web-`, `github`, `jooxweb-api`, `openai`, `spotify.com`, `uk-live`, `voddazn`
- **`microsoft.yaml`**（4 条）：`1drv`, `microsoft`, `msn`, `xbox`

## 五、来源清单

- **`reject.yaml`**：`clash-rules-lite/blacklist-rules.txt`（8）；`clash-rules-release/reject.txt`（218,275）；`LM-Firefly-Rules/Adblock/Adblock.list`（54,203）
- **`private.yaml`**：`clash-rules-release/private.txt`（132）；`clash-rules-release/lancidr.txt`（28）
- **`direct.yaml`**：`clash-rules-lite/direct-rules.txt`（6）；`clash-rules-release/direct.txt`（108,094）；`LM-Firefly-Rules/Domestic.list`（14,673）
- **`proxy.yaml`**：`clash-rules-lite/proxy-rules.txt`（230）；`clash-rules-lite/rules.txt`（75）；`clash-rules-release/proxy.txt`（26,944）；`clash-rules-release/gfw.txt`（4,537）；`clash-rules-release/greatfire.txt`（12）；`LM-Firefly-Rules/PROXY.list`（19,471）
- **`cncidr.yaml`**：`clash-rules-release/cncidr.txt`（5,404）；`LM-Firefly-Rules/CN-IP.list`（11,030）
- **`tld-not-cn.yaml`**：`clash-rules-release/tld-not-cn.txt`（817）
- **`microsoft.yaml`**：`clash-rules-lite/microsoft-rules.txt`（78）；`LM-Firefly-Rules/Microsoft.list`（669）
- **`apple.yaml`**：`clash-rules-release/apple.txt`（165）；`clash-rules-release/icloud.txt`（53）；`LM-Firefly-Rules/Apple.list`（2,535）
- **`google.yaml`**：`clash-rules-release/google.txt`（112）
- **`telegramcidr.yaml`**：`clash-rules-release/telegramcidr.txt`（12）
- **`applications.yaml`**：`clash-rules-release/applications.txt`（98）
