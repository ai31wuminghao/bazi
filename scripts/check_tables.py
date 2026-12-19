# -*- coding: utf-8 -*-
"""
数据表可复现性校验：把脚本内嵌硬表重新导出到临时目录，与 data/ 逐字节比对。

用途：证明 data/ 是脚本的确定性副本——任何平台上重新导出都与仓库内容完全一致
（含行尾与 BOM），不是「跑一遍导出没报错」这种假检查。

用法：python check_tables.py            # 打印 JSON，退出码 0=一致 / 1=有差异 / 2=导出失败
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.path.join(HERE, "..", "data"))


def _read(p: str) -> bytes:
    with open(p, "rb") as f:
        return f.read()


def _classify(a: bytes, b: bytes) -> str:
    """a=新导出，b=data/ 现有。返回差异类型。"""
    if a == b:
        return "一致"
    if a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n"):
        return "仅行尾差异（CRLF/LF）"
    if a.replace(b"\xef\xbb\xbf", b"") == b.replace(b"\xef\xbb\xbf", b""):
        return "仅 BOM 差异"
    la, lb = a.decode("utf-8", "replace").splitlines(), b.decode("utf-8", "replace").splitlines()
    for i, (x, y) in enumerate(zip(la, lb), 1):
        if x != y:
            return f"内容差异（第 {i} 行：新导出「{x[:40]}」／data「{y[:40]}」）"
    return f"内容差异（行数不同：新导出 {len(la)} 行／data {len(lb)} 行）"


def main() -> int:
    import core_io
    core_io.use_utf8_stdout()

    with tempfile.TemporaryDirectory(prefix="bazi_tables_") as tmp:
        env = dict(os.environ)
        env["BAZI_DATA_DIR"] = tmp
        env["BAZI_DATA_QUIET"] = "1"
        env["PYTHONUTF8"] = "1"
        try:
            p = subprocess.run([sys.executable, os.path.join(HERE, "export_tables.py")],
                               cwd=HERE, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        except OSError as e:  # 解释器不可用等
            print(f"导出失败：{e}", file=sys.stderr)
            return 2
        if p.returncode != 0:
            print("导出失败（退出码 %d）：\n%s" % (p.returncode, p.stderr.strip()),
                  file=sys.stderr)
            return 2

        new_files = {f for f in os.listdir(tmp) if not f.startswith(".")}
        old_files = {f for f in os.listdir(DATA) if not f.startswith(".")} \
            if os.path.isdir(DATA) else set()

        diffs = []
        for f in sorted(new_files & old_files):
            kind = _classify(_read(os.path.join(tmp, f)), _read(os.path.join(DATA, f)))
            if kind != "一致":
                diffs.append({"文件": f, "差异": kind})

        checks = {
            "导出成功": True,
            "文件集合一致（脚本即唯一事实源）": new_files == old_files,
            "逐字节一致（含行尾与 BOM）": not diffs,
            "data/ 无导出未覆盖的多余文件": not (old_files - new_files),
        }
        out = {
            "校验对象": os.path.relpath(DATA, os.path.dirname(HERE)),
            "表数": len(new_files),
            "自检": checks,
            "全部通过": all(checks.values()),
            "差异": diffs,
            "仅 data/ 有": sorted(old_files - new_files),
            "仅导出有": sorted(new_files - old_files),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["全部通过"] else 1


if __name__ == "__main__":
    sys.exit(main())
