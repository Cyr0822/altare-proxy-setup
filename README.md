# altare代理搭建

合并以下 4 个上游 GitHub 仓库的个人私有汇总库，使用 `git subtree`（保留完整上游提交历史，未使用 `--squash`）统一管理。

> **说明**：因 GitHub 仓库名不支持中文，仓库 slug 使用 `altare-proxy-setup`，中文项目名「altare代理搭建」保留在仓库简介与本 README 中。

---

## 一、目录结构与来源

| 子目录 | 上游仓库 | 分支 | 提交数 | 文件数 / 大小 | 用途说明 |
| --- | --- | --- | ---: | --- | --- |
| [`altare-free-vps-tutorial/`](./altare-free-vps-tutorial/) | [konka0812/altare-free-vps-tutorial](https://github.com/konka0812/altare-free-vps-tutorial) | `main` | 7 | 4 个 / 0.26 MB | Altare 永久免费服务器搭建 Reality + Hysteria2 双协议节点教程（Clash 订阅） |
| [`clash-rules-lite/`](./clash-rules-lite/) | [zhanyeye/clash-rules-lite](https://github.com/zhanyeye/clash-rules-lite) | `main` | 230 | 7 个 / 0.02 MB | 自定义 Clash 轻量代理规则方案源码（含 `.github` 与 `README.md`） |
| [`clash-rules-lite-release/`](./clash-rules-lite-release/) | [zhanyeye/clash-rules-lite](https://github.com/zhanyeye/clash-rules-lite) | `release` | 1 | 5 个 / 0.01 MB | `clash-rules-lite` 发布分支快照（与合入时 `main` 中 5 个 `.txt` 规则内容一致） |
| [`LM-Firefly-Rules/`](./LM-Firefly-Rules/) | [LM-Firefly/Rules](https://github.com/LM-Firefly/Rules) | `master` | 18 | 2000 个 / 13.77 MB | Clash 策略组、规则集（Classical / MRS）及 Subconverter 相关资源备份 |
| [`clash-rules/`](./clash-rules/) | [Loyalsoldier/clash-rules](https://github.com/Loyalsoldier/clash-rules) | `master` | 61 | 4 个 / 0.06 MB | `Loyalsoldier/clash-rules` 说明文档、`LICENSE` 与工作流（规则文件位于 `release` 分支） |
| [`clash-rules-release/`](./clash-rules-release/) | [Loyalsoldier/clash-rules](https://github.com/Loyalsoldier/clash-rules) | `release` | 1 | 14 个 / 9.31 MB | Clash Premium 规则集 `.txt` 发布文件（`apple`、`direct`、`gfw`、`proxy`、`reject`、`cncidr` 等） |
| [`merged-rules/`](./merged-rules/) | 本地脚本生成 | — | — | 11 个 YAML + 报告 | 统一去重后的 Clash Classical YAML 规则集与 [统计审计报告](./merged-rules/report.md)（不改动上游目录） |
| [`scripts/build_merged_rules.py`](./scripts/build_merged_rules.py) | 本地脚本 | — | — | 1 个 Python 脚本 | 一键重跑合并、去重、冲突消解（`reject > direct > proxy`）与 CIDR 合并 |

---

## 二、统一去重规则（`merged-rules/`）

原始 3 个规则库格式各异且存在大量重复与冲突。`scripts/build_merged_rules.py` 在**不动上游 6 个 subtree 目录**的前提下，将它们归一化为 **Clash Classical YAML**（兼容 Clash / Mihomo / FlClash，IP 规则统一附 `no-resolve`），执行：

- 精确去重（移除 **36,715** 条重复）
- 核心跨类冲突消解，优先级 **`reject > direct > proxy`**（移除 **1,187** 条冲突）
- 同类子域名/父后缀冗余清理（移除 **7,495** 条冗余）
- 重叠/相邻 IPv4 与 IPv6 CIDR 合并（精简 **4,963** 条网段）
- 剔除 Clash 不支持的 `USER-AGENT` 规则（**13** 条）

合计将 **467,661** 条有效规则精简至 **417,301** 条。完整统计、冲突样本、被剔除规则与宽泛 `DOMAIN-KEYWORD` 提醒见 [merged-rules/report.md](./merged-rules/report.md)。

每次同步上游 subtree 后，运行以下命令即可重新生成：

```bash
python scripts/build_merged_rules.py
```

建议在 Clash / Mihomo 中按此顺序引用 `rule-providers`（`behavior: classical`）：

1. `applications.yaml`（进程直连/按需）
2. `private.yaml`（局域网直连）
3. `reject.yaml`（广告拦截）
4. `microsoft.yaml` / `apple.yaml` / `google.yaml`（按需分流）
5. `direct.yaml`（国内直连）
6. `proxy.yaml`（海外代理）
7. `telegramcidr.yaml`（Telegram IP 段，按需走代理）
8. `cncidr.yaml`（国内 IP 段直连，放域名规则之后）
9. `tld-not-cn.yaml`（非 `.cn` 顶级域，按需兜底）

---

## 三、后续同步上游更新

> **提示**：`.git/config` 中的 `upstream-*` remote 仅保存在本地克隆中，不会随 `git push` 上传。在新机器重新克隆本仓库后，请先执行一次下方「添加上游 remote」。

### 1. 添加上游 remote

```bash
git remote add upstream-altare-free-vps-tutorial https://github.com/konka0812/altare-free-vps-tutorial.git
git remote add upstream-clash-rules-lite https://github.com/zhanyeye/clash-rules-lite.git
git remote add upstream-LM-Firefly-Rules https://github.com/LM-Firefly/Rules.git
git remote add upstream-clash-rules https://github.com/Loyalsoldier/clash-rules.git
```

### 2. 拉取常规分支更新（`git subtree pull`）

```bash
git subtree pull --prefix=altare-free-vps-tutorial upstream-altare-free-vps-tutorial main
git subtree pull --prefix=clash-rules-lite upstream-clash-rules-lite main
git subtree pull --prefix=LM-Firefly-Rules upstream-LM-Firefly-Rules master
git subtree pull --prefix=clash-rules upstream-clash-rules master
```

### 3. 更新 `release` 快照分支（注意上游强推）

`Loyalsoldier/clash-rules` 与 `zhanyeye/clash-rules-lite` 的 `release` 分支通常会被上游 force-push 为单提交快照，直接 `git subtree pull` 可能出现无关历史冲突。建议先 `fetch`，再视情况用以下方式替换为最新快照：

```bash
# 示例：刷新 clash-rules-release
git fetch --no-tags upstream-clash-rules release
git read-tree --prefix=clash-rules-release/ -u --reset upstream-clash-rules/release
git commit -m "chore: update clash-rules-release snapshot"
```

---

## 四、版权与许可

本仓库为个人私有归档，各子目录内容版权与开源协议归各自原仓库所有，详见各子目录内的 `LICENSE` / `README.md`。
