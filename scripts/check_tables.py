# -*- coding: utf-8 -*-
"""
数据表可复现性校验：把脚本内嵌硬表重新导出到临时目录，与 data/ 逐字节比对。

用途：证明 data/ 是脚本的确定性副本——任何平台上重新导出都与仓库内容完全一致
（含行尾与 BOM），不是「跑一遍导出没报错」这种假检查。

用法：python check_tables.py            # 打印 JSON，退出码 0=一致 / 1=有差异 / 2=导出失败
"""
from __future__ import annotations

import csv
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


def _validate_ziwei_brightness(d: str) -> dict:
    """v1.6：紫微两版亮度表结构与逐格差异表校验。"""
    zhi = list("寅卯辰巳午未申酉戌亥子丑")
    allowed = set("庙旺得利平不陷")
    checks = {}
    tables = {}
    for fname, key in (("紫微_主星亮度表.csv", "紫微亮度表_iztro结构"),
                       ("紫微_主星亮度表_quanshu.csv", "紫微亮度表_quanshu结构")):
        p = os.path.join(d, fname)
        rows = None
        if os.path.isfile(p):
            with open(p, encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))
        ok = (bool(rows) and rows[0] == ["星"] + zhi and len(rows) == 15
              and all(len(r) == 13 for r in rows[1:])
              and len({r[0] for r in rows[1:]}) == 14
              and all(ch in allowed for r in rows[1:] for ch in r[1:]))
        checks[key] = ok
        if ok:
            tables[fname] = rows
    diff_ok = False
    if len(tables) == 2 and checks.get("紫微亮度表_iztro结构") and checks.get("紫微亮度表_quanshu结构"):
        a = {r[0]: r[1:] for r in tables["紫微_主星亮度表.csv"][1:]}
        b = {r[0]: r[1:] for r in tables["紫微_主星亮度表_quanshu.csv"][1:]}
        expected = [(s, z, a[s][i], b[s][i])
                    for s in a for i, z in enumerate(zhi) if a[s][i] != b[s][i]]
        dp = os.path.join(d, "紫微_亮度差异_iztro_vs_quanshu.csv")
        drows = None
        if os.path.isfile(dp):
            with open(dp, encoding="utf-8-sig", newline="") as f:
                drows = list(csv.reader(f))
        if drows:
            got = [(r[0], r[1], r[2], r[3]) for r in drows[1:]]
            diff_ok = (drows[0] == ["星", "宫", "iztro", "quanshu", "备注"]
                       and all(len(r) == 5 for r in drows)
                       and got == expected
                       and len({(r[0], r[1]) for r in drows[1:]}) == len(drows) - 1)
    checks["紫微亮度差异表逐格一致"] = diff_ok
    return checks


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
        checks.update(_validate_ziwei_brightness(tmp))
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
