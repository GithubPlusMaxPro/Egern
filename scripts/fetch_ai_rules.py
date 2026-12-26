#!/usr/bin/env python3
"""从 v2fly/domain-list-community 源头拉取 AI 分类，自己转换成 Surge/Egern 规则集。

不经过第三方转换服务：源头公开、转换逻辑就在本仓库、每次更新的 diff 可审计。
输出 rules/category-ai.list。
"""
import time
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/"
ROOT_LIST = "category-ai-!cn"


def fetch(name):
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def collect(name, seen, rules):
    if name in seen:
        return
    seen.add(name)
    for raw in fetch(name).splitlines():
        line = raw.split("#")[0].strip()
        if not line:
            continue
        if line.startswith("include:"):
            collect(line[len("include:"):].split("@")[0].strip(), seen, rules)
            continue
        line = line.split("@")[0].strip()  # 去掉 @cn 等属性标记
        if line.startswith("full:"):
            rules.add("DOMAIN," + line[len("full:"):])
        elif line.startswith("keyword:"):
            rules.add("DOMAIN-KEYWORD," + line[len("keyword:"):])
        elif line.startswith("regexp:"):
            continue  # Surge/Egern 无正则域名规则，跳过（数量极少）
        elif line.startswith("domain:"):
            rules.add("DOMAIN-SUFFIX," + line[len("domain:"):])
        else:
            rules.add("DOMAIN-SUFFIX," + line)


def main():
    rules = set()
    collect(ROOT_LIST, set(), rules)
    out = Path(__file__).resolve().parent.parent / "rules" / "category-ai.list"
    out.parent.mkdir(exist_ok=True)
    header = "# category-ai-!cn, converted from v2fly/domain-list-community\n"
    out.write_text(header + "\n".join(sorted(rules)) + "\n", encoding="utf-8")
    print(f"已生成 {out}（{len(rules)} 条）")


if __name__ == "__main__":
    main()
