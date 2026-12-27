#!/usr/bin/env python3
"""Merge and deduplicate Clash rules from the upstream subtree directories.

Outputs unified Clash Classical YAML rule-providers into `merged-rules/` and
a statistics/audit report into `merged-rules/report.md`.
Upstream subtree directories are never modified.

Conflict resolution priority (exact rules across core routing sets):
    reject > direct > proxy
"""

from __future__ import annotations

import ipaddress
from collections import Counter
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "merged-rules"

SUPPORTED_TYPES = {
    "DOMAIN",
    "DOMAIN-SUFFIX",
    "DOMAIN-KEYWORD",
    "DOMAIN-REGEX",
    "IP-CIDR",
    "IP-CIDR6",
    "PROCESS-NAME",
}
TYPE_ORDER = {
    "DOMAIN-SUFFIX": 0,
    "DOMAIN": 1,
    "DOMAIN-KEYWORD": 2,
    "DOMAIN-REGEX": 3,
    "IP-CIDR": 4,
    "IP-CIDR6": 5,
    "PROCESS-NAME": 6,
}

# (relative_path, parser_mode)
# parser_mode: "classical" | "loyal_domain" | "loyal_ipcidr" | "bare_suffix"
CATEGORIES: dict[str, dict] = {
    "reject": {
        "desc": "广告、追踪与黑名单拦截（冲突优先级最高）",
        "sources": [
            ("clash-rules-lite/blacklist-rules.txt", "classical"),
            ("clash-rules-release/reject.txt", "classical_or_domain"),
            ("LM-Firefly-Rules/Adblock/Adblock.list", "classical"),
        ],
    },
    "private": {
        "desc": "局域网与保留地址/私有域名（建议直连，置于规则靠前）",
        "sources": [
            ("clash-rules-release/private.txt", "loyal_domain"),
            ("clash-rules-release/lancidr.txt", "loyal_ipcidr"),
        ],
    },
    "direct": {
        "desc": "国内及直连域名/规则（冲突优先级：reject > direct > proxy）",
        "sources": [
            ("clash-rules-lite/direct-rules.txt", "classical"),
            ("clash-rules-release/direct.txt", "loyal_domain"),
            ("LM-Firefly-Rules/Domestic.list", "classical"),
        ],
    },
    "proxy": {
        "desc": "海外与代理域名/规则（不含 tld-not-cn，避免宽泛后缀吞并）",
        "sources": [
            ("clash-rules-lite/proxy-rules.txt", "classical"),
            ("clash-rules-lite/rules.txt", "bare_suffix"),
            ("clash-rules-release/proxy.txt", "loyal_domain"),
            ("clash-rules-release/gfw.txt", "loyal_domain"),
            ("clash-rules-release/greatfire.txt", "loyal_domain"),
            ("LM-Firefly-Rules/PROXY.list", "classical"),
        ],
    },
    "cncidr": {
        "desc": "中国大陆 IPv4/IPv6 网段（已合并重叠 CIDR 并统一附加 no-resolve）",
        "sources": [
            ("clash-rules-release/cncidr.txt", "loyal_ipcidr"),
            ("LM-Firefly-Rules/CN-IP.list", "classical"),
        ],
    },
    "tld-not-cn": {
        "desc": "非中国大陆顶级域名（独立保留，供按需兜底使用）",
        "sources": [
            ("clash-rules-release/tld-not-cn.txt", "loyal_domain"),
        ],
    },
    "microsoft": {
        "desc": "Microsoft 服务专题规则（可选策略组）",
        "sources": [
            ("clash-rules-lite/microsoft-rules.txt", "classical"),
            ("LM-Firefly-Rules/Microsoft.list", "classical"),
        ],
    },
    "apple": {
        "desc": "Apple 与 iCloud 服务专题规则（可选策略组）",
        "sources": [
            ("clash-rules-release/apple.txt", "loyal_domain"),
            ("clash-rules-release/icloud.txt", "loyal_domain"),
            ("LM-Firefly-Rules/Apple.list", "classical"),
        ],
    },
    "google": {
        "desc": "Google 服务专题规则（可选策略组）",
        "sources": [
            ("clash-rules-release/google.txt", "loyal_domain"),
        ],
    },
    "telegramcidr": {
        "desc": "Telegram IPv4/IPv6 网段（可选策略组，已附加 no-resolve）",
        "sources": [
            ("clash-rules-release/telegramcidr.txt", "loyal_ipcidr"),
        ],
    },
    "applications": {
        "desc": "常见本地应用进程规则（PROCESS-NAME）",
        "sources": [
            ("clash-rules-release/applications.txt", "classical"),
        ],
    },
}

CORE_PRIORITY = ["reject", "direct", "proxy"]


def normalize_rule(raw_line: str, mode: str) -> tuple[str, str] | tuple[str, str, str] | None:
    """Return ('ok', rtype, val), ('dropped', reason, raw), or None for blanks/comments."""
    s = raw_line.strip()
    if not s or s.startswith("#") or s.startswith("//") or s == "payload:":
        return None
    if s.startswith("- "):
        s = s[2:].strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        s = s[1:-1].strip()
    if not s:
        return None

    if mode == "classical_or_domain":
        mode = "classical" if "," in s else "loyal_domain"

    if mode == "classical":
        if "," not in s:
            return ("dropped", "invalid_classical", s)
        parts = [p.strip() for p in s.split(",")]
        rtype = parts[0].upper()
        val = parts[1]
        if rtype not in SUPPORTED_TYPES:
            return ("dropped", f"unsupported:{rtype}", s)
        if rtype == "DOMAIN-SUFFIX":
            val = val.lstrip(".").lower()
        elif rtype in ("DOMAIN", "DOMAIN-KEYWORD"):
            val = val.lower()
        elif rtype in ("IP-CIDR", "IP-CIDR6"):
            try:
                net = ipaddress.ip_network(val, strict=False)
            except ValueError:
                return ("dropped", "invalid_cidr", s)
            rtype = "IP-CIDR6" if net.version == 6 else "IP-CIDR"
            val = str(net)
        # DOMAIN-REGEX and PROCESS-NAME keep original casing
        if not val:
            return ("dropped", "empty_value", s)
        return ("ok", rtype, val)

    if mode == "loyal_domain":
        if s.startswith("+."):
            return ("ok", "DOMAIN-SUFFIX", s[2:].lower())
        if s.startswith("."):
            return ("ok", "DOMAIN-SUFFIX", s[1:].lower())
        return ("ok", "DOMAIN", s.lower())

    if mode == "bare_suffix":
        return ("ok", "DOMAIN-SUFFIX", s.lstrip(".").lower())

    if mode == "loyal_ipcidr":
        try:
            net = ipaddress.ip_network(s, strict=False)
        except ValueError:
            return ("dropped", "invalid_cidr", s)
        rtype = "IP-CIDR6" if net.version == 6 else "IP-CIDR"
        return ("ok", rtype, str(net))

    raise ValueError(f"Unknown mode: {mode}")


def prune_redundant(rules: set[tuple[str, str]]) -> tuple[list[tuple[str, str]], dict[str, int]]:
    """Remove rules strictly covered by a broader rule of the same category."""
    suffixes = {v for t, v in rules if t == "DOMAIN-SUFFIX"}
    domains = {v for t, v in rules if t == "DOMAIN"}
    v4_nets = [ipaddress.IPv4Network(v) for t, v in rules if t == "IP-CIDR"]
    v6_nets = [ipaddress.IPv6Network(v) for t, v in rules if t == "IP-CIDR6"]
    others = [(t, v) for t, v in rules if t not in ("DOMAIN-SUFFIX", "DOMAIN", "IP-CIDR", "IP-CIDR6")]

    def has_parent_suffix(host: str, include_self: bool) -> bool:
        parts = host.split(".")
        start = 0 if include_self else 1
        for i in range(start, len(parts)):
            if ".".join(parts[i:]) in suffixes:
                return True
        return False

    kept_suffixes = []
    dropped_suffix = 0
    for s in suffixes:
        if has_parent_suffix(s, include_self=False):
            dropped_suffix += 1
        else:
            kept_suffixes.append(("DOMAIN-SUFFIX", s))

    kept_domains = []
    dropped_domain = 0
    for d in domains:
        if has_parent_suffix(d, include_self=True):
            dropped_domain += 1
        else:
            kept_domains.append(("DOMAIN", d))

    collapsed_v4 = list(ipaddress.collapse_addresses(v4_nets)) if v4_nets else []
    collapsed_v6 = list(ipaddress.collapse_addresses(v6_nets)) if v6_nets else []
    dropped_cidr = (len(v4_nets) - len(collapsed_v4)) + (len(v6_nets) - len(collapsed_v6))

    merged = (
        kept_suffixes
        + kept_domains
        + others
        + [("IP-CIDR", str(n)) for n in collapsed_v4]
        + [("IP-CIDR6", str(n)) for n in collapsed_v6]
    )
    merged.sort(key=lambda item: (TYPE_ORDER.get(item[0], 99), item[1]))
    return merged, {
        "suffix_covered_suffix": dropped_suffix,
        "suffix_covered_domain": dropped_domain,
        "cidr_collapsed": dropped_cidr,
    }


def format_yaml_line(rtype: str, val: str) -> str:
    if rtype in ("IP-CIDR", "IP-CIDR6"):
        entry = f"{rtype},{val},no-resolve"
    else:
        entry = f"{rtype},{val}"
    escaped = entry.replace("'", "''")
    return f"  - '{escaped}'"


def write_yaml(path: Path, rules: Iterable[tuple[str, str]], header_comment: str) -> None:
    lines = [f"# {header_comment}", "payload:"]
    lines.extend(format_yaml_line(t, v) for t, v in rules)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    raw_counts: dict[str, int] = {}
    rule_sets: dict[str, set[tuple[str, str]]] = {}
    dropped_entries: list[tuple[str, str, str, str]] = []
    source_stats: dict[str, list[tuple[str, int]]] = {}

    for cat, cfg in CATEGORIES.items():
        s: set[tuple[str, str]] = set()
        total = 0
        per_src: list[tuple[str, int]] = []
        for rel, mode in cfg["sources"]:
            src_path = REPO_ROOT / rel
            if not src_path.exists():
                raise FileNotFoundError(f"Missing source file: {src_path}")
            src_cnt = 0
            with src_path.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    res = normalize_rule(line, mode)
                    if res is None:
                        continue
                    if res[0] == "dropped":
                        dropped_entries.append((cat, rel, res[1], res[2]))
                        continue
                    _, rtype, val = res
                    s.add((rtype, val))
                    src_cnt += 1
                    total += 1
            per_src.append((rel, src_cnt))
        raw_counts[cat] = total
        rule_sets[cat] = s
        source_stats[cat] = per_src

    # Cross-category exact conflict resolution: reject > direct > proxy
    conflict_removed: dict[str, Counter] = {c: Counter() for c in CORE_PRIORITY}
    conflict_samples: dict[str, list[str]] = {}
    seen_core: dict[tuple[str, str], str] = {}
    for cat in CORE_PRIORITY:
        to_remove = set()
        for rule in rule_sets[cat]:
            if rule in seen_core:
                winner = seen_core[rule]
                to_remove.add(rule)
                key = f"{winner} > {cat}"
                conflict_removed[cat][winner] += 1
                samples = conflict_samples.setdefault(key, [])
                if len(samples) < 10:
                    samples.append(f"{rule[0]},{rule[1]}")
            else:
                seen_core[rule] = cat
        rule_sets[cat] -= to_remove

    # Prune within-category redundancies and write YAML files
    final_stats = []
    keywords_by_cat: dict[str, list[str]] = {}
    for cat, cfg in CATEGORIES.items():
        exact_dups = raw_counts[cat] - (len(rule_sets[cat]) + sum(conflict_removed.get(cat, Counter()).values()))
        pruned_rules, prune_info = prune_redundant(rule_sets[cat])
        out_path = OUT_DIR / f"{cat}.yaml"
        write_yaml(
            out_path,
            pruned_rules,
            f"altare代理搭建 merged-rules/{cat}.yaml — {cfg['desc']} ({len(pruned_rules)} rules)",
        )
        size_kb = out_path.stat().st_size / 1024
        final_stats.append({
            "cat": cat,
            "raw": raw_counts[cat],
            "exact_dups": exact_dups,
            "conflicts": sum(conflict_removed.get(cat, Counter()).values()),
            "suffix_cov_suffix": prune_info["suffix_covered_suffix"],
            "suffix_cov_domain": prune_info["suffix_covered_domain"],
            "cidr_collapsed": prune_info["cidr_collapsed"],
            "final": len(pruned_rules),
            "size_kb": size_kb,
        })
        kws = [v for t, v in pruned_rules if t == "DOMAIN-KEYWORD"]
        if kws:
            keywords_by_cat[cat] = kws

    # Write report.md
    report_lines = [
        "# merged-rules 去重与冲突整理报告",
        "",
        "> 由 `scripts/build_merged_rules.py` 自动生成；原始 6 个上游 subtree 目录保持不变。",
        "> **核心冲突优先级**：`reject > direct > proxy`（精确规则冲突时保留高优先级分类）。",
        "> **输出格式**：Clash Classical YAML（兼容 Clash / Mihomo / FlClash，IP 规则统一附加 `no-resolve`）。",
        "",
        "## 一、合并与去重统计",
        "",
        "| 规则文件 | 原始有效条数 | 精确重复去除 | 跨类冲突去除 | 子域名/后缀冗余去除 | CIDR 合并去除 | 最终保留 | 文件大小 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    total_raw = sum(r["raw"] for r in final_stats)
    total_final = sum(r["final"] for r in final_stats)
    for r in final_stats:
        sub_removed = r["suffix_cov_suffix"] + r["suffix_cov_domain"]
        report_lines.append(
            f"| `{r['cat']}.yaml` | {r['raw']:,} | {r['exact_dups']:,} | {r['conflicts']:,} | "
            f"{sub_removed:,} | {r['cidr_collapsed']:,} | **{r['final']:,}** | {r['size_kb']:,.1f} KB |"
        )
    report_lines.append(
        f"| **合计** | **{total_raw:,}** | **{sum(r['exact_dups'] for r in final_stats):,}** | "
        f"**{sum(r['conflicts'] for r in final_stats):,}** | "
        f"**{sum(r['suffix_cov_suffix'] + r['suffix_cov_domain'] for r in final_stats):,}** | "
        f"**{sum(r['cidr_collapsed'] for r in final_stats):,}** | **{total_final:,}** | — |"
    )

    report_lines.extend(["", "## 二、跨分类冲突处理明细（`reject > direct > proxy`）", ""])
    for cat in CORE_PRIORITY:
        for winner, cnt in conflict_removed[cat].most_common():
            key = f"{winner} > {cat}"
            samples = ", ".join(f"`{s}`" for s in conflict_samples.get(key, []))
            report_lines.append(f"- **`{winner}` 覆盖 `{cat}`**：移除 **{cnt:,}** 条（示例：{samples}）")

    report_lines.extend([
        "",
        "## 三、已剔除的不兼容规则（Clash / Mihomo 不支持）",
        "",
        f"共剔除 **{len(dropped_entries)}** 条：",
        "",
    ])
    for cat, rel, reason, raw in dropped_entries:
        report_lines.append(f"- `{cat}` / `{rel}`（`{reason}`）：`{raw}`")

    report_lines.extend([
        "",
        "## 四、宽泛 `DOMAIN-KEYWORD` 规则提醒（建议按需审阅）",
        "",
        "> `clash-rules-lite` 含少量宽泛关键词规则（如 `porn`、`sex`、`microsoft`、`xbox`），可能出现误伤（例如 `sex` 会命中 `essex.ac.uk`），此处忠实保留并集中列出，供你按需删减：",
        "",
    ])
    for cat, kws in keywords_by_cat.items():
        report_lines.append(f"- **`{cat}.yaml`**（{len(kws)} 条）：" + ", ".join(f"`{k}`" for k in kws))

    report_lines.extend([
        "",
        "## 五、来源清单",
        "",
    ])
    for cat, items in source_stats.items():
        joined = "；".join(f"`{rel}`（{cnt:,}）" for rel, cnt in items)
        report_lines.append(f"- **`{cat}.yaml`**：{joined}")

    (OUT_DIR / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8", newline="\n")

    print(f"Generated {len(final_stats)} YAML files + report.md in {OUT_DIR}")
    for r in final_stats:
        print(
            f"  {r['cat']:14s}: raw={r['raw']:7d} exact_dup={r['exact_dups']:6d} "
            f"conflict={r['conflicts']:4d} sub_prune={r['suffix_cov_suffix']+r['suffix_cov_domain']:6d} "
            f"cidr_merge={r['cidr_collapsed']:4d} -> final={r['final']:7d} ({r['size_kb']:7.1f} KB)"
        )
    print(f"  Dropped unsupported rules: {len(dropped_entries)}")


if __name__ == "__main__":
    main()
