#!/usr/bin/env python3
"""把可莉 Loon 插件 (.lpx) 转成 Egern 可用的模板参数版 (.sgmodule)。

背景：Egern 能识别 Loon 插件 [Argument] 段并生成开关界面，但拨动的值
传不进 Script v2 的 ${参数} 引用，脚本永远拿到默认值。
Surge 风格的 #!arguments + {{{参数}}} 占位符在 Egern 里是通的
（Maasea 模块同款机制），所以这里只动两处：
  1. 参数声明：[Argument] 的 switch/select/input -> #!arguments 模板字段
  2. 参数引用：脚本里的 ${name} / enable=${name} -> {{{字段名}}}
其余 [Rule] / [Rewrite] / [Script] / [MitM] 原样保留。

用法：
  python3 scripts/convert.py         # 拉取上游两个插件并转换到 modules/
  python3 scripts/convert.py in.lpx out.sgmodule
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

SOURCES = {
    "Bilibili_remove_ads": "https://raw.githubusercontent.com/axtyet/Luminous/main/upstream/Kelee/lpx/Bilibili_remove_ads.lpx",
    "YouTube_remove_ads": "https://raw.githubusercontent.com/axtyet/Luminous/main/upstream/Kelee/lpx/YouTube_remove_ads.lpx",
}

# 字段名美化：参数名 -> 模板字段名（不写则用 tag 清洗后的文本）
FIELD_NAMES = {
    "displayUpList": "最常访问显示方式",
    "blockUpload": "屏蔽上传按钮",
    "blockShorts": "屏蔽Shorts按钮",
    "blockImmersive": "屏蔽选段按钮",
}

# 默认值覆盖：参数名 -> 新默认值（不写则用原插件默认值）
DEFAULT_OVERRIDES = {
    "blockUpload": "true",
    "blockShorts": "true",
    "blockImmersive": "true",
    "captionLang": "off",
}


def parse_argument(line):
    m = re.match(r"^(\w+)\s*=\s*(switch|select|input)\s*,\s*(.*)$", line.strip())
    if not m:
        return None
    name, typ, rest = m.groups()
    tag = re.search(r"tag=([^,]+)", rest)
    desc = re.search(r"desc=(.*)$", rest)
    values_part = rest[: tag.start()].rstrip(", ") if tag else rest
    values = [v.strip().strip('"') for v in values_part.split(",") if v.strip()]
    return {
        "name": name,
        "type": typ,
        "default": DEFAULT_OVERRIDES.get(name, values[0] if values else ""),
        "options": values,
        "tag": tag.group(1).strip() if tag else name,
        "desc": desc.group(1).strip() if desc else "",
    }


def field_name(arg):
    if arg["name"] in FIELD_NAMES:
        return FIELD_NAMES[arg["name"]]
    cleaned = re.sub(r"[\[\]【】\s,，:：/]", "", arg["tag"])
    return cleaned or arg["name"]


def convert(text):
    lines = text.splitlines()
    args, out, in_argument = [], [], False
    for line in lines:
        if re.match(r"^\[Argument\]", line):
            in_argument = True
            continue
        if in_argument:
            if re.match(r"^\[", line):
                in_argument = False
            else:
                arg = parse_argument(line)
                if arg:
                    arg["field"] = field_name(arg)
                    args.append(arg)
                continue
        out.append(line)

    if not args:
        raise ValueError("没找到 [Argument] 参数，无法转换")

    by_name = {a["name"]: a for a in args}

    def placeholder(name):
        return "{{{" + by_name[name]["field"] + "}}}"

    body = "\n".join(out)

    def obj_repl(m):
        names = re.findall(r"\$\{(\w+)\}", m.group(1))
        parts = []
        for n in names:
            a = by_name[n]
            val = placeholder(n) if a["type"] == "switch" else f'"{placeholder(n)}"'
            parts.append(f'"{n}":{val}')
        return '"{' + ",".join(parts).replace('"', '\\"') + '}"'

    body = re.sub(r"\{((?:\$\{\w+\}\s*,\s*)*\$\{\w+\})\}", obj_repl, body)
    body = re.sub(
        r"\$\{(\w+)\}",
        lambda m: placeholder(m.group(1)) if m.group(1) in by_name else m.group(0),
        body,
    )

    decl = "#!arguments=" + ",".join(f"{a['field']}:{a['default']}" for a in args)
    descs = []
    for a in args:
        hint = a["desc"] or a["tag"]
        if a["type"] == "switch":
            hint += "（true开启，false关闭）"
        elif a["type"] == "select":
            hint += "（可选 " + "、".join(a["options"]) + "）"
        descs.append(f"{a['field']}: {hint}")
    desc_line = "#!arguments-desc=" + "\\n".join(descs)

    result = []
    inserted = False
    for line in body.splitlines():
        if line.startswith("#!name=") and "模板参数版" not in line:
            line = line.rstrip() + "（Egern模板参数版）"
        result.append(line)
        if not inserted and line.startswith("#!author="):
            result += [decl, desc_line]
            inserted = True
    if not inserted:
        idx = next(i for i, l in enumerate(result) if l.startswith("["))
        result[idx:idx] = [decl, desc_line, ""]
    return "\n".join(result) + "\n", args


def validate(text, args):
    filled = text
    for a in args:
        filled = filled.replace("{{{" + a["field"] + "}}}", a["default"])
    assert "{{{" not in filled, "有占位符没被替换"
    leftovers = [x for x in re.findall(r"\$\{(\w+)\}", filled) if x != "url"]
    assert not leftovers, f"有参数引用没转换: {leftovers}"
    for m in re.findall(r'"(\{.*?\})"', filled):
        json.loads(m.replace('\\"', '"'))


def main():
    root = Path(__file__).resolve().parent.parent
    if len(sys.argv) == 3:
        jobs = [(Path(sys.argv[1]).read_text(encoding="utf-8"), Path(sys.argv[2]))]
    else:
        jobs = []
        for name, url in SOURCES.items():
            print(f"拉取 {url}")
            with urllib.request.urlopen(url, timeout=30) as r:
                text = r.read().decode("utf-8")
            (root / "upstream").mkdir(exist_ok=True)
            (root / "upstream" / f"{name}.lpx").write_text(text, encoding="utf-8")
            jobs.append((text, root / "modules" / f"{name}.sgmodule"))
    for text, out_path in jobs:
        converted, args = convert(text)
        validate(converted, args)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(converted, encoding="utf-8")
        print(f"已生成 {out_path}（{len(args)} 个模板字段）")


if __name__ == "__main__":
    main()
