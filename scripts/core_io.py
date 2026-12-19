# -*- coding: utf-8 -*-
"""统一输出编码（所有脚本入口必须先调用 `use_utf8_stdout()`）。

背景：Windows 上 Python 默认按 locale 编码写 stdout。未设 `PYTHONUTF8=1` 时，
英文系统（cp1252）直接 `print` 含中文的 JSON 会抛 `UnicodeEncodeError`，
表现为排盘脚本「跑到最后一步崩溃」，退出码异常，Agent 拿不到盘面。

策略：
- **管道／重定向（非 TTY）**：统一改 UTF-8，保证 Agent、CI、文件读取一致；
- **终端（TTY）**：保留控制台自身编码（避免中文在 GBK 控制台变成乱码），
  但把 errors 改为 replace，保证任何情况下都不因编码崩溃。
"""
from __future__ import annotations

import sys


def use_utf8_stdout() -> None:
    """把 stdout／stderr 调到「不崩溃且机器可读」的状态。失败时静默跳过。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream.isatty():
                stream.reconfigure(errors="replace")
            else:
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
