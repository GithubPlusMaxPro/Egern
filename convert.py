#!/usr/bin/env python3
"""兼容入口：workflow 仍在调用根目录 convert.py，实际脚本在 scripts/convert.py。"""
import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "scripts" / "convert.py"), run_name="__main__")
