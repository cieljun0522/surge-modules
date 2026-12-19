#!/usr/bin/env python3
"""Sync the Surge module index from son.zhiaon.top into this repo.

Fetches /data/modules.json, writes a trimmed index/modules.json and a
human-readable index/INDEX.md grouped by category, newest first.
Run by GitHub Actions on a schedule; safe to run locally too.
"""
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE = "https://son.zhiaon.top/data/modules.json"
SITE = "https://son.zhiaon.top"
ROOT = Path(__file__).resolve().parent.parent


def fetch():
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def trim(m):
    cat = m.get("category") or {}
    return {
        "name": m.get("name"),
        "slug": m.get("slug"),
        "author": m.get("author"),
        "category": cat.get("name") if isinstance(cat, dict) else cat,
        "tags": m.get("tags") or [],
        "version": m.get("version"),
        "updatedAt": m.get("updatedAt"),
        "description": m.get("description"),
        "repositoryUrl": m.get("repositoryUrl"),
        "page": f"{SITE}/modules/{m.get('slug')}",
    }


def main():
    modules = [trim(m) for m in fetch()]
    modules.sort(key=lambda m: m.get("updatedAt") or "", reverse=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    index_dir = ROOT / "index"
    index_dir.mkdir(exist_ok=True)
    (index_dir / "modules.json").write_text(
        json.dumps(modules, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    by_cat = {}
    for m in modules:
        by_cat.setdefault(m["category"] or "其他", []).append(m)

    lines = [
        "# Surge 模块索引",
        "",
        f"数据来源：[son.zhiaon.top]({SITE})，共 {len(modules)} 个模块，最后同步：{now}。",
        "由 GitHub Actions 每 6 小时自动同步。模块版权归原作者，安装请前往模块页面或原仓库。",
        "",
        "## 最近更新（前 50）",
        "",
        "| 模块 | 作者 | 分类 | 版本 | 更新时间 |",
        "|---|---|---|---|---|",
    ]
    for m in modules[:50]:
        lines.append(
            f"| [{m['name']}]({m['page']}) | {m['author']} | {m['category']} "
            f"| {m['version']} | {(m['updatedAt'] or '')[:10]} |"
        )
    for cat in sorted(by_cat, key=lambda c: -len(by_cat[c])):
        items = by_cat[cat]
        lines += ["", f"## {cat}（{len(items)}）", "",
                  "| 模块 | 作者 | 版本 | 更新时间 | 原仓库 |",
                  "|---|---|---|---|---|"]
        for m in items:
            repo = f"[仓库]({m['repositoryUrl']})" if m["repositoryUrl"] else "-"
            name = (m["name"] or "").replace("|", "\\|")
            lines.append(
                f"| [{name}]({m['page']}) | {m['author']} | {m['version']} "
                f"| {(m['updatedAt'] or '')[:10]} | {repo} |"
            )
    (index_dir / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"synced {len(modules)} modules at {now}")


if __name__ == "__main__":
    main()
