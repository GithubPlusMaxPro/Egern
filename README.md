egren相关模块

# KeLee → Egern 模板参数版

把可莉 Loon 插件自动转换成 Egern 能改参数的模板参数版。

## 为什么要转

Egern 能识别 Loon 插件 `[Argument]` 段并生成开关界面，但拨动的值传不进
Script v2 的 `${参数}` 引用，脚本永远拿到默认值（YouTube 隐藏 Shorts、
哔哩哔哩空降助手等开关拨了没效果）。

Surge 风格的 `#!arguments` + `{{{参数}}}` 占位符在 Egern 里是通的
（Maasea 模块同款机制），所以转换只动两处：

1. 参数声明：`[Argument]` 的 switch/select/input → `#!arguments` 模板字段
2. 参数引用：脚本里的 `${name}` / `enable=${name}` → `{{{字段名}}}`

其余 `[Rule]` / `[Rewrite]` / `[Script]` / `[MitM]` 原样保留。

## 使用

在 Egern 里通过模块 URL 导入 `modules/` 下的 `.sgmodule`，参数在模块
编辑页的模板参数字段里改（开关填 `true`/`false`）。

- `modules/YouTube_remove_ads.sgmodule`：默认隐藏上传/Shorts/选段按钮，
  字幕翻译关闭
- `modules/Bilibili_remove_ads.sgmodule`：默认值与原插件一致，空降助手默认关

## 自动更新

GitHub Actions 每天拉取上游插件、重新转换并提交（见
`.github/workflows/update.yml`），也可以手动触发 workflow_dispatch。
本地运行：`python3 scripts/convert.py`

转换后会做校验：占位符全部可替换、脚本参数 JSON 合法、无残留 `${参数}` 引用。

## 目录结构

```
.
├── modules/                  # 生成的模板参数版模块（Egern 导入链接指向这里）
│   ├── Bilibili_remove_ads.sgmodule
│   └── YouTube_remove_ads.sgmodule
├── scripts/
│   └── convert.py            # 转换脚本
├── upstream/                 # 上游原插件快照（Actions 自动更新）
├── .github/workflows/
│   └── update.yml            # 每天自动拉取上游并重新转换
├── icon/                     # 个人图标
├── httpdns.yaml              # 个人配置
├── httpdns-old.yaml
└── YouTube.lpx
```

## 说明

- 上游：https://github.com/axtyet/Luminous/tree/main/upstream/Kelee/lpx
- 字段名和默认值覆盖在 `scripts/convert.py` 的 `FIELD_NAMES` / `DEFAULT_OVERRIDES` 里改
- 本仓库只做格式转换，插件逻辑与脚本版权归原作者
