# -*- coding: utf-8 -*-
"""
技能回归自检：一次性跑完全部确定性模块的校验点。
用法：python selftest.py [--json]
退出码 0 表示全部通过。

设计要求（对应 SKILL.md「自检」强制条款）：
1. 每一项都必须可能为假——禁止恒真检查；
2. 必须覆盖：历算锚点、夏令时边界（含不存在／歧义时刻）、晚子时、时区、
   非法输入（必须报错而非静默降级）、CLI 退出码、统一「自检」字段；
3. 依赖版本由 requirements.txt 锁定，换机器应能复现。
"""
from __future__ import annotations

import inspect
import itertools
import json
import os
import re
import subprocess
import sys
from datetime import datetime

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import core_ganzhi as G
import core_calendar as C
import core_shuli
import pan_bazi
import pan_ziwei
import pan_liuyao
import pan_qimen
import pan_liuren
import pan_taiyi
import pan_fengshui
import pan_misc
import pan_astro
import pan_huangji

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append({"项": name, "通过": bool(cond), "明细": detail})


def expect_error(name, fn, *args, **kwargs):
    """期望调用抛 InputError；不抛或抛别的异常都算失败。"""
    try:
        fn(*args, **kwargs)
    except C.InputError as e:
        check(name, True, f"已报错：{e}")
    except Exception as e:
        check(name, False, f"抛出了非 InputError：{type(e).__name__}: {e}")
    else:
        check(name, False, "未报错（静默降级）")


def all_true(d: dict) -> bool:
    return bool(d) and all(v is True for v in d.values())


_PAIR_RE = re.compile(rf"^([{G.ZHI}]{{2}})(.+)$")


def _norm_rel(text: str) -> str:
    """把「申巳六合」规范成「巳申六合」，用于双向/乱序等价比较。"""
    m = _PAIR_RE.match(text)
    if not m:
        return text
    pair = "".join(sorted(m.group(1), key=G.ZHI.index))
    return pair + m.group(2)


def _norm_rels(items: list[str]) -> list[str]:
    return sorted(_norm_rel(x) for x in items)


def cli(name, argv, expect_exit=0, expect_json=True, env_extra=None):
    """跑一次 CLI：退出码与输出格式都要对。"""
    env = None
    if env_extra:
        env = dict(os.environ)
        env.update(env_extra)
    p = subprocess.run([sys.executable] + argv, cwd=SCRIPTS, env=env,
                       capture_output=True, text=True, encoding="utf-8")
    ok = p.returncode == expect_exit
    detail = f"exit={p.returncode}"
    if ok and expect_json and expect_exit == 0:
        try:
            json.loads(p.stdout)
        except Exception as e:
            ok = False
            detail += f"；输出非 JSON：{e}"
    if not ok:
        detail += f"；stderr={p.stderr.strip()[:200]}"
    check(name, ok, detail)


def run():
    # ================= A. 基础表 =================
    check("纳音 己巳=大林木", G.nayin("己", "巳") == "大林木")
    check("纳音 壬戌=大海水", G.nayin("壬", "戌") == "大海水")
    check("旬空 甲子=戌亥", "".join(G.xunkong("甲", "子")) == "戌亥")
    check("旬空 壬戌=子丑", "".join(G.xunkong("壬", "戌")) == "子丑")
    check("长生 甲亥=长生", G.changsheng("甲", "亥") == "长生")
    check("十神 甲见辛=正官", G.shishen("甲", "辛") == "正官")
    check("六十甲子首尾闭合", G.jiazi_at(0) == "甲子" and G.jiazi_at(59) == "癸亥"
          and G.jiazi_index("癸", "亥") == 59)

    # ================= A2. 地支关系：方向无关与全量回归 =================
    sym_bad = []
    for name, table in [("六合", G.LIUHE), ("六冲", G.LIUCHONG),
                        ("六害", G.LIUHAI), ("六破", G.LIUPO)]:
        for z in G.ZHI:
            if table.get(z) == z or table.get(table.get(z)) != z:
                sym_bad.append(f"{name}:{z}")
    check("地支关系表 六合/六冲/六害/六破 均为对称映射", not sym_bad, str(sym_bad))

    pair_errs = []
    for a in G.ZHI:
        for b in G.ZHI:
            try:
                G.relations([a, b])
            except Exception as e:
                pair_errs.append(f"{a}{b}:{type(e).__name__}")
    check("地支 relations 十二支144有序对不抛异常", not pair_errs, str(pair_errs))

    liuhe_bad = []
    for a, b, wx in [("子", "丑", "土"), ("寅", "亥", "木"), ("卯", "戌", "火"),
                     ("辰", "酉", "金"), ("巳", "申", "水"), ("午", "未", "火土")]:
        r1, r2 = G.relations([a, b]), G.relations([b, a])
        if _norm_rels(r1) != _norm_rels(r2) or not any(f"六合（化{wx}）" in x for x in r1):
            liuhe_bad.append(f"{a}{b}:{r1}/{r2}")
    check("地支 relations 六合6组双向等价且化五行正确", not liuhe_bad, str(liuhe_bad))

    for label, pairs, needle in [
        ("六冲", [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"),
                 ("辰", "戌"), ("巳", "亥")], "六冲"),
        ("六害", [("子", "未"), ("丑", "午"), ("寅", "巳"), ("卯", "辰"),
                 ("申", "亥"), ("酉", "戌")], "六害"),
        ("六破", [("子", "酉"), ("卯", "午"), ("辰", "丑"), ("未", "戌"),
                 ("寅", "亥"), ("巳", "申")], "六破"),
    ]:
        bad = []
        for a, b in pairs:
            r1, r2 = G.relations([a, b]), G.relations([b, a])
            if _norm_rels(r1) != _norm_rels(r2) or not any(needle in x for x in r1):
                bad.append(f"{a}{b}:{r1}/{r2}")
        check(f"地支 relations {label}6组双向等价", not bad, str(bad))

    z1, z2 = G.relations(["子", "卯"]), G.relations(["卯", "子"])
    check("地支 relations 子卯相刑双向均报出且等价",
          _norm_rels(z1) == _norm_rels(z2) == ["子卯相刑"], f"{z1} / {z2}")
    self_bad = [z for z in "辰午酉亥" if G.relations([z, z]) != [f"{z}自刑"]]
    check("地支 relations 辰午酉亥自刑均报出",
          not self_bad and G.relations(["寅", "寅"]) == [],
          f"自刑缺：{self_bad}；寅寅={G.relations(['寅', '寅'])}")

    sanhe_bad = []
    for wx, grp in G.SANHE.items():
        full = f"{''.join(grp)}三合{wx}局"
        for perm in itertools.permutations(grp):
            got = G.relations(list(perm))
            if got != [full]:
                sanhe_bad.append(f"{wx}三合{perm}:{got}")
        for pair in itertools.combinations(grp, 2):
            hit = [z for z in grp if z in pair]
            missing = next(z for z in grp if z not in hit)
            expect = f"{''.join(hit)}半合{wx}（缺{missing}）"
            for order in (pair, pair[::-1]):
                got = G.relations(list(order))
                if got != [expect]:
                    sanhe_bad.append(f"{wx}半合{order}:{got}≠{expect}")
    check("地支 relations 三合/半合乱序结果不变（含缺支正确）",
          not sanhe_bad, str(sanhe_bad[:6]))

    # ================= B. 历算 =================
    check("JDN 1900-01-01=2415021", C.jdn(1900, 1, 1) == 2415021)
    check("日干支 1949-10-01=甲子", C.day_ganzhi(1949, 10, 1) == "甲子")
    check("日干支 2000-01-01=戊午", C.day_ganzhi(2000, 1, 1) == "戊午")

    # ---- 中国夏令时：起止日必须逐年核对（国务院通知口径）
    DST_EXPECT = {
        1986: ("1986-05-04 02:00", "1986-09-14 01:00"),
        1987: ("1987-04-12 02:00", "1987-09-13 01:00"),
        1988: ("1988-04-17 02:00", "1988-09-11 01:00"),
        1989: ("1989-04-16 02:00", "1989-09-17 01:00"),
        1990: ("1990-04-15 02:00", "1990-09-16 01:00"),
        1991: ("1991-04-14 02:00", "1991-09-15 01:00"),
    }
    for y, (s, e) in DST_EXPECT.items():
        b = C.china_dst_bounds(y)
        got = (b[0].strftime("%Y-%m-%d %H:%M"), b[1].strftime("%Y-%m-%d %H:%M"))
        check(f"夏令时 {y} 起止（{s} → {e}）", got == (s, e), str(got))
    check("夏令时 1985 年无", C.china_dst_bounds(1985) is None)
    check("夏令时 1992 年无", C.china_dst_bounds(1992) is None)
    check("夏令时 1988-07-01 生效", C.china_dst(1988, 7, 1, 12) is True)
    check("夏令时 1992-07-01 不生效", C.china_dst(1992, 7, 1, 12) is False)

    # ---- 夏令时小时级边界：开始日 02:00–02:59 不存在；结束日 01:00–01:59 出现两次
    st, _ = C.dst_status(datetime(1988, 4, 17, 1, 59))
    check("夏令时 开始日 01:59=标准时", st == "standard", st)
    st, _ = C.dst_status(datetime(1988, 4, 17, 2, 0))
    check("夏令时 开始日 02:00=不存在", st == "nonexistent", st)
    st, _ = C.dst_status(datetime(1988, 4, 17, 2, 30))
    check("夏令时 开始日 02:30=不存在", st == "nonexistent", st)
    st, _ = C.dst_status(datetime(1988, 4, 17, 3, 0))
    check("夏令时 开始日 03:00=夏令时", st == "dst", st)
    st, _ = C.dst_status(datetime(1988, 9, 11, 0, 59))
    check("夏令时 结束日 00:59=夏令时", st == "dst", st)
    st, _ = C.dst_status(datetime(1988, 9, 11, 1, 0))
    check("夏令时 结束日 01:00=歧义", st == "ambiguous", st)
    st, _ = C.dst_status(datetime(1988, 9, 11, 1, 59))
    check("夏令时 结束日 01:59=歧义", st == "ambiguous", st)
    st, _ = C.dst_status(datetime(1988, 9, 11, 2, 0))
    check("夏令时 结束日 02:00=标准时", st == "standard", st)
    d1, _ = C.resolve_dst(datetime(1988, 9, 11, 1, 30), "dst")
    d2, _ = C.resolve_dst(datetime(1988, 9, 11, 1, 30), "standard")
    check("夏令时 歧义时刻两种取法相差 1 小时",
          (d2 - d1).total_seconds() == 3600, f"{d1} / {d2}")
    expect_error("夏令时 不存在时刻必须报错",
                 C.resolve_dst, datetime(1988, 4, 17, 2, 30))
    expect_error("夏令时 歧义时刻未指定必须报错",
                 C.resolve_dst, datetime(1988, 9, 11, 1, 30))
    expect_error("夏令时 china_dst 遇歧义必须报错",
                 C.china_dst, 1988, 9, 11, 1, 30)

    # ---- 真太阳时与时区
    t8, d8 = C.true_solar_time(datetime(1990, 1, 1, 12, 0), 104.07, 8.0)
    t9, d9 = C.true_solar_time(datetime(1990, 1, 1, 12, 0), 104.07, 9.0)
    check("真太阳时 成都 1990-01-01 12:00 → 10:53 前后",
          t8.strftime("%H:%M") in ("10:52", "10:53", "10:54"), t8.strftime("%H:%M"))
    check("真太阳时 时区参数生效（tz=9 的中央经线更东，校正更负，早 1 小时）",
          abs((t8 - t9).total_seconds() - 3600) < 1, f"{t8} / {t9}")
    check("真太阳时 经度 0° 可用（不被当成假值丢弃）",
          abs(C.true_solar_time(datetime(1990, 1, 1, 12, 0), 0.0, 8.0)[1]
              ["经度差校正(分钟)"] - (-480.0)) < 0.01)
    expect_error("真太阳时 经度越界报错", C.true_solar_time,
                 datetime(1990, 1, 1, 12, 0), 999.0)
    expect_error("真太阳时 缺经度报错", C.true_solar_time,
                 datetime(1990, 1, 1, 12, 0), None)
    expect_error("真太阳时 时区越界报错", C.true_solar_time,
                 datetime(1990, 1, 1, 12, 0), 104.07, 99.0)

    # ---- 农历输入
    check("农历 2023 闰二月十五 → 公历 2023-04-05",
          C.lunar_to_solar(2023, 2, 15, leap=True).strftime("%Y-%m-%d") == "2023-04-05")
    check("农历 2023 二月十五 → 公历 2023-03-06",
          C.lunar_to_solar(2023, 2, 15).strftime("%Y-%m-%d") == "2023-03-06")
    expect_error("农历 超出该月天数的日期报错", C.lunar_to_solar, 2023, 1, 30)
    expect_error("农历 不存在的闰月报错", C.lunar_to_solar, 2024, 2, 15, True)
    expect_error("公历 不存在的日期报错", C.validate_solar_date, 2026, 2, 30)
    expect_error("时辰 越界报错", C.validate_clock, 24, 0)
    expect_error("分钟 越界报错", C.validate_clock, 12, 60)
    expect_error("性别 非法报错", C.validate_gender, "男男")

    # ---- 冲突参数必须报错，不得静默忽略
    _cd = C.city_lon("成都")
    expect_error("历算 单独 leap 不给 lunar 报错",
                 C.resolve_input_time, 2023, 2, 15, 12, 0, leap=True)
    expect_error("历算 给了 lon 又给查不到的 city 报错（不得因已有 lon 放过）",
                 C.resolve_input_time, 1990, 1, 1, 12, 0, lon=104.07, city="不存在市")
    expect_error("历算 city 与 lon 经度不一致报错",
                 C.resolve_input_time, 1990, 1, 1, 12, 0, lon=_cd + 5.0, city="成都")
    expect_error("历算 给了 lon 却关真太阳时报错（参数会被静默忽略）",
                 C.resolve_input_time, 1990, 1, 1, 12, 0, lon=104.07, use_tst=False)
    check("历算 city 与 lon 一致时正常出盘",
          C.resolve_input_time(1990, 1, 1, 12, 0, lon=_cd, city="成都")[0].year == 1990)

    # ================= C. 八字 =================
    b = pan_bazi.build(1990, 1, 1, 12, 0, "男", lon=104.07, use_tst=True,
                       late_zi="next_day")
    check("八字 1990-01-01 12:00 四柱",
          [b["四柱"][k] for k in ("year", "month", "day", "time")] ==
          ["己巳", "丙子", "丙寅", "癸巳"], str(b["四柱"]))
    check("八字 自检全 true", all_true(b["自检"]), str(b["自检"]))
    b2 = pan_bazi.build(1990, 1, 1, 12, 0, "男", lon=None, use_tst=False,
                        late_zi="next_day")
    check("八字 不校正真太阳时 时柱=甲午", b2["四柱"]["time"] == "甲午", b2["四柱"]["time"])
    check("八字 起运 1998-05-01 逆排",
          b2["大运"]["起运时刻"].startswith("1998-05-01") and b2["大运"]["方向"] == "逆排",
          b2["大运"]["起运时刻"] + " " + b2["大运"]["方向"])
    b3 = pan_bazi.build(1990, 1, 1, 23, 30, "男", lon=None, use_tst=False,
                        late_zi="next_day")
    b4 = pan_bazi.build(1990, 1, 1, 23, 30, "男", lon=None, use_tst=False,
                        late_zi="same_day")
    check("八字 晚子时 next_day 日柱=丁卯（子初换日）", b3["四柱"]["day"] == "丁卯",
          b3["四柱"]["day"])
    check("八字 晚子时 same_day 日柱=丙寅（子正换日）", b4["四柱"]["day"] == "丙寅",
          b4["四柱"]["day"])
    check("八字 晚子时两种口径自检均通过",
          all_true(b3["自检"]) and all_true(b4["自检"]),
          f'{b3["自检"]} / {b4["自检"]}')
    bz = pan_bazi.build(1990, 1, 1, 12, 0, "男", lon=0.0, use_tst=True)
    check("八字 --lon 0 生效（不被假值丢弃）",
          bz["输入与校正"]["真太阳时校正"]["经度"] == 0.0
          and bz["四柱"]["time"] != b2["四柱"]["time"],
          f'{bz["输入与校正"]["真太阳时校正"]["经度"]} / {bz["四柱"]["time"]}')
    expect_error("八字 缺经度且未加 --no-tst 必须报错",
                 pan_bazi.build, 1990, 1, 1, 12, 0, "男")
    expect_error("八字 经度越界报错", pan_bazi.build,
                 1990, 1, 1, 12, 0, "男", lon=999.0)
    expect_error("八字 时辰越界报错", pan_bazi.build,
                 1990, 1, 1, 25, 0, "男", lon=104.07)
    expect_error("八字 性别非法报错", pan_bazi.build,
                 1990, 1, 1, 12, 0, "男男", lon=104.07)
    expect_error("八字 城市查不到报错", pan_bazi.build,
                 1990, 1, 1, 12, 0, "男", city="不存在市")
    check("八字 农历输入与公历输入一致",
          pan_bazi.build(2023, 2, 15, 12, 0, "男", lon=104.07, lunar=True)["四柱"]
          == pan_bazi.build(2023, 3, 6, 12, 0, "男", lon=104.07)["四柱"])

    # ================= D. 紫微 =================
    z = pan_ziwei.build(2000, 8, 16, 6, "男")
    check("紫微 2000-08-16 06:00 自检全 true", all_true(z["自检"]), str(z["自检"]))
    z2 = pan_ziwei.build(1990, 1, 1, 12, "男")
    check("紫微 1990-01-01 12:00 标准时 命宫未／土五局／命主武曲／身主天机",
          z2["命宫"]["地支"] == "未" and z2["五行局"] == "土五局"
          and z2["命主"] == "武曲" and z2["身主"] == "天机",
          f'{z2["命宫"]["地支"]} {z2["五行局"]} {z2["命主"]}/{z2["身主"]}')
    check("紫微 1990-01-01 自检全 true", all_true(z2["自检"]), str(z2["自检"]))
    z3 = pan_ziwei.build(1990, 1, 1, 12, "男", lon=104.07, use_tst=True)
    check("紫微 真太阳时口径与标准时不同（须显式选择）",
          z3["命宫"]["地支"] != z2["命宫"]["地支"],
          f'标准时{z2["命宫"]["地支"]} / 真太阳时{z3["命宫"]["地支"]}')
    expect_error("紫微 缺时辰报错", pan_ziwei.build, 1990, 1, 1, None, "男")
    expect_error("紫微 缺性别报错", pan_ziwei.build, 1990, 1, 1, 12, None)
    expect_error("紫微 性别非法报错", pan_ziwei.build, 1990, 1, 1, 12, "男男")
    # 农历闰月输入：月份已显式给定，不得再套闰月修正（否则二次处理）
    zl = pan_ziwei.build(2023, 2, 16, 6, "男", lunar=True, leap=True)
    zl0 = pan_ziwei.build(2023, 2, 16, 6, "男", lunar=True, leap=True, fix_leap=False)
    check("紫微 农历闰二月十六 不被闰月修正二次处理",
          zl["命宫"]["地支"] == zl0["命宫"]["地支"]
          and zl["五行局"] == zl0["五行局"] and all_true(zl["自检"]),
          f'{zl["命宫"]["地支"]}/{zl["五行局"]} vs {zl0["命宫"]["地支"]}/{zl0["五行局"]}')
    check("紫微 农历输入口径声明写明不再套用闰月修正",
          "不再套用闰月修正" in zl["口径声明"]["历法"], zl["口径声明"]["历法"])
    z_sf = pan_ziwei.build(2023, 4, 6, 6, "男", fix_leap=True)
    z_sr = pan_ziwei.build(2023, 4, 6, 6, "男", fix_leap=False)
    check("紫微 公历闰月后半月 fix_leap 确实改变结果（证明修正有实际影响）",
          z_sf["命宫"]["地支"] != z_sr["命宫"]["地支"],
          f'{z_sf["命宫"]["地支"]}/{z_sf["五行局"]} vs {z_sr["命宫"]["地支"]}/{z_sr["五行局"]}')
    # 晚子时两种口径：实际日期处理与声明文字必须一致
    z_nd = pan_ziwei.build(1990, 1, 1, 23, "男", late_zi="next_day")
    z_sd = pan_ziwei.build(1990, 1, 1, 23, "男", late_zi="same_day")
    check("紫微 晚子时 next_day 比 same_day 晚一日",
          z_nd["农历日"] == z_sd["农历日"] + 1,
          f'{z_nd["农历日"]} / {z_sd["农历日"]}')
    check("紫微 same_day 口径声明写「当日子时」且不提次日",
          "当日子时" in z_sd["口径声明"]["晚子时"]
          and "次日" not in z_sd["口径声明"]["晚子时"], z_sd["口径声明"]["晚子时"])
    check("紫微 next_day 口径声明写「晚子时」",
          "晚子时" in z_nd["口径声明"]["晚子时"], z_nd["口径声明"]["晚子时"])
    expect_error("紫微 late_zi 非法报错", pan_ziwei.build,
                 1990, 1, 1, 23, "男", late_zi="whatever")
    # 安星算法：只有 iztro 通用版本一套，不存在假 algorithm 选项
    check("紫微 build 签名不含假 algorithm 参数",
          "algorithm" not in inspect.signature(pan_ziwei.build).parameters,
          str(list(inspect.signature(pan_ziwei.build).parameters)))
    try:
        pan_ziwei.build(1990, 1, 1, 12, "男", algorithm="zhongzhou")
        _fake_algo_rejected = False
    except TypeError:
        _fake_algo_rejected = True
    except Exception:
        _fake_algo_rejected = False
    check("紫微 传 algorithm=非 default 报错（不静默按默认算法排却冒名）", _fake_algo_rejected)
    check("紫微 口径声明安星算法固定为 iztro 通用版本（algorithm=default，唯一实现）",
          "algorithm=default" in z2["口径声明"]["安星算法"]
          and "唯一实现" in z2["口径声明"]["安星算法"],
          z2["口径声明"]["安星算法"])
    # 起紫微算法 5 局 × 30 日全表回归
    ZIWEI_TAB = {
        2: "丑寅寅卯卯辰辰巳巳午午未未申申酉酉戌戌亥亥子子丑丑寅寅卯卯辰",
        3: "辰丑寅巳寅卯午卯辰未辰巳申巳午酉午未戌未申亥申酉子酉戌丑戌亥",
        4: "亥辰丑寅子巳寅卯丑午卯辰寅未辰巳卯申巳午辰酉午未巳戌未申午亥",
        5: "午亥辰丑寅未子巳寅卯申丑午卯辰酉寅未辰巳戌卯申巳午亥辰酉午未",
        6: "酉午亥辰丑寅戌未子巳寅卯亥申丑午卯辰子酉寅未辰巳丑戌卯申巳午",
    }
    ok_tab, bad = True, []
    for ju, row in ZIWEI_TAB.items():
        for day in range(1, 31):
            got = pan_ziwei.YIN0[pan_ziwei.ziwei_index(ju, day)]
            if got != row[day - 1]:
                ok_tab = False
                bad.append(f"{ju}局{day}日:算法{got}≠表{row[day-1]}")
    check("紫微 起紫微算法 5局×30日=150格全表一致", ok_tab, "; ".join(bad[:5]))
    ok_tf = all(pan_ziwei.MIRROR[pan_ziwei.YIN0[i]]
                == pan_ziwei.YIN0[pan_ziwei.tianfu_index(i)] for i in range(12))
    check("紫微 天府镜像公式全表一致", ok_tf)

    # ================= E. 六爻／梅花 =================
    _s = C.Solar.fromYmdHms(2026, 12, 17, 10, 0, 0)
    _ec = _s.getLunar().getEightChar()
    ly = pan_liuyao.zhuang_gua("111000", _ec.getDay()[0], _ec.getDay()[1],
                               _ec.getMonth()[1])
    check("六爻 地天泰=坤宫三世 世3应6",
          ly["卦名"] == "地天泰" and ly["八宫"] == "坤" and ly["世位"] == 3
          and ly["应位"] == 6,
          f'{ly["卦名"]} {ly["八宫"]}宫 世{ly["世位"]}应{ly["应位"]}')
    check("六爻 自检全 true", all_true(ly["自检"]), str(ly["自检"]))
    expect_error("六爻 月支非法报错", pan_liuyao.zhuang_gua, "111000", "乙", "丑", "戊")
    expect_error("六爻 爻象非法报错", pan_liuyao.zhuang_gua, "11100", "乙", "丑", "子")
    check("六爻 单动爻变卦仅该爻改变",
          pan_liuyao.bian_gua("111000", [3]) == "110000",
          pan_liuyao.bian_gua("111000", [3]))
    expect_error("六爻 重复动爻报错（同一爻翻两次＝没动）",
                 pan_liuyao.bian_gua, "111000", [3, 3])
    expect_error("六爻 动爻越界报错", pan_liuyao.bian_gua, "111000", [7])
    expect_error("六爻 动爻非整数报错", pan_liuyao.bian_gua, "111000", ["三"])
    expect_error("六爻 变卦爻象非法报错", pan_liuyao.bian_gua, "11100", [1])
    mh = pan_liuyao.meihua(2026, 12, 17, 10)
    check("梅花 2026-12-17 巳时 本卦火天大有", mh["本卦"]["卦名"] == "火天大有",
          mh["本卦"]["卦名"])
    check("梅花 互卦泽天夬", mh["互卦"]["卦名"] == "泽天夬", mh["互卦"]["卦名"])
    check("梅花 变卦火泽睽", mh["变卦"]["卦名"] == "火泽睽", mh["变卦"]["卦名"])
    check("梅花 自检全 true", all_true(mh["自检"]), str(mh["自检"]))
    mh_n = pan_liuyao.meihua(2026, 12, 17, 10, [3, 5, 2])
    check("梅花 报数起卦正常出盘且自检全 true",
          bool(mh_n["本卦"]["卦名"]) and all_true(mh_n["自检"]), str(mh_n["自检"]))
    expect_error("梅花 报数个数不是 3 报错", pan_liuyao.meihua, 2026, 12, 17, 10, [1, 2])
    expect_error("梅花 报数卦数越界报错", pan_liuyao.meihua, 2026, 12, 17, 10, [9, 1, 1])
    expect_error("梅花 报数动爻越界报错", pan_liuyao.meihua, 2026, 12, 17, 10, [1, 1, 7])

    # ================= F. 奇门 =================
    q = pan_qimen.build(2026, 12, 17, 10)
    check("奇门 2026-12-17 10:00 阴遁7局", q["局数"] == "阴遁7局", q["局数"])
    check("奇门 值符天心乾六", q["值符"]["星"] == "天心" and q["值符"]["原宫"] == "乾六")
    check("奇门 值使开门艮八", q["值使"]["门"] == "开门" and q["值使"]["落宫"] == "艮八")
    check("奇门 自检全 true", all_true(q["自检"]), str(q["自检"]))
    expect_error("奇门 置闰法未实现必须报错（不得输出拆补盘面）",
                 pan_qimen.build, 2026, 12, 17, 10, 0, None, "zhirun")

    # ================= G. 大六壬 =================
    lr = pan_liuren.build(2026, 12, 17, 10)
    check("六壬 日干支乙丑", lr["日干支"] == "乙丑", lr["日干支"])
    check("六壬 月将寅（功曹）", lr["月将"]["地支"] == "寅", lr["月将"])
    check("六壬 三传未→辰→丑",
          [lr["三传"][k] for k in ("初传", "中传", "末传")] == ["未", "辰", "丑"],
          str(lr["三传"]))
    check("六壬 贵人为子（乙日昼贵）", lr["天将"]["贵人"] == "子", lr["天将"]["贵人"])
    check("六壬 自检全 true", all_true(lr["自检"]), str(lr["自检"]))

    # ================= H. 太乙 =================
    ty = pan_taiyi.selftest()
    check("太乙 古例（丙子元辛丑年）与《古今图书集成》一致", ty["与古例一致"] is True, str(ty))
    t26 = pan_taiyi.build(2026)
    check("太乙 2026 太岁丙午／艮三／天目申／计神申／客目艮／主算16／客算3",
          t26["太岁"] == "丙午" and t26["太乙"]["宫"] == "艮三"
          and t26["天目"]["位置"] == "申" and t26["计神"]["位置"] == "申"
          and t26["客目(始击将)"]["位置"] == "艮"
          and t26["主算"]["算"] == 16 and t26["客算"]["算"] == 3,
          str({k: t26[k] for k in ("太岁", "太乙", "天目", "计神", "主算", "客算")}))
    check("太乙 自检全 true", all_true(t26["自检"]), str(t26["自检"]))
    check("太乙 古例自检项全 true", all_true(ty["自检"]), str(ty["自检"]))
    expect_error("太乙 年份非整数报错", pan_taiyi.build, "2026")
    expect_error("太乙 年份越界报错", pan_taiyi.build, 0)
    expect_error("太乙 积年基数非正报错", pan_taiyi.build, 2026, 0)

    # ================= I. 风水 =================
    fs = pan_fengshui.selftest()
    check("玄空 九运×二十四山 旺山旺向与沈氏列表一致", fs["全部一致"] is True)
    check("风水 内嵌表自检全 true", all_true(fs["自检"]), str(fs["自检"]))
    xk = pan_fengshui.xuankong(2026, "壬", "丙")
    check("玄空 九运壬山丙向=双星到向", "双星到向" in xk["格局"], str(xk["格局"]))
    check("玄空 自检全 true", all_true(xk["自检"]), str(xk["自检"]))
    mg = pan_fengshui.bazhai(1990, "男", "壬", "丙")
    check("八宅 1990 男命卦=坎", mg["命卦"]["命卦"] == "坎" and mg["命卦"]["一致"] is True,
          str(mg["命卦"]))
    check("八宅 自检全 true", all_true(mg["自检"]), str(mg["自检"]))
    expect_error("八宅 坐向不相对报错", pan_fengshui.bazhai, 1990, "男", "壬", "壬")
    expect_error("八宅 缺性别报错", pan_fengshui.bazhai, 1990, None, "壬", "丙")
    expect_error("八宅 非二十四山报错", pan_fengshui.bazhai, 1990, "男", "子子", "丙")
    expect_error("玄空 年份超出九运表报错", pan_fengshui.xuankong, 1800, "壬", "丙")

    # ================= J. 杂项 =================
    cg = pan_misc.chenggu(1971, 1, 27, 0)
    check("称骨 1971 正月初一子时=四两四钱", cg["总重"] == "四两四钱", cg["总重"])
    check("称骨 自检全 true", all_true(cg["自检"]), str(cg["自检"]))
    wy = pan_misc.wuyun(2026)
    check("五运六气 2026 丙午 中运水太过", wy["中运"]["五运"] == "水"
          and wy["中运"]["太过不及"] == "太过", str(wy["中运"]))
    check("五运六气 2026 司天少阴君火", wy["司天"] == "少阴君火")
    check("五运六气 自检全 true", all_true(wy["自检"]), str(wy["自检"]))
    zj = pan_misc.zeji(2026, 12, 17)
    check("择吉 2026-12-17 建除=除／黄道=天德／宿=斗",
          zj["建除"] == "除" and zj["黄道十二神"]["神"] == "天德"
          and zj["二十八宿"]["宿"] == "斗",
          f'{zj["建除"]} {zj["黄道十二神"]["神"]} {zj["二十八宿"]["宿"]}')
    check("择吉 自检全 true", all_true(zj["自检"]), str(zj["自检"]))
    wg = pan_misc.wuge("山田", [3, 3], "花子", [7, 3])
    check("五格 山田花子=6/10/10/6/16",
          [wg["五格"][k] for k in ("天格", "人格", "地格", "外格", "总格")] == [6, 10, 10, 6, 16],
          str(wg["五格"]))
    check("五格 山田花子 三才=土-水-水", wg["三才"]["配置"] == "土-水-水",
          wg["三才"]["配置"])
    wg2 = pan_misc.wuge("张", [11], "三", [3])
    check("五格 单姓单名 张三 外格=2（旧公式会得 0）",
          wg2["五格"]["外格"] == 2, str(wg2["五格"]))
    wg3 = pan_misc.wuge("张", [11], "三丰", [3, 4])
    check("五格 单姓双名 张三丰 外格=名末字+1=5",
          wg3["五格"]["外格"] == 5, str(wg3["五格"]))
    check("五格 自检全 true",
          all_true(wg["自检"]) and all_true(wg2["自检"]) and all_true(wg3["自检"]),
          f'{wg["自检"]} / {wg2["自检"]} / {wg3["自检"]}')
    expect_error("五格 笔画数与字数不符报错", pan_misc.wuge, "张", [11, 12], "三", [3])
    expect_error("五格 笔画非正整数报错", pan_misc.wuge, "张", [0], "三", [3])
    expect_error("数理 非正整数报错", pan_misc.shuli, 0)
    check("数理 自检全 true", all_true(pan_misc.shuli(61)["自检"]),
          str(pan_misc.shuli(61)["自检"]))
    check("姓名学 分歧表自检全 true", all_true(pan_misc.shuli_diff()["自检"]),
          str(pan_misc.shuli_diff()["自检"]))
    check("姓名学 内嵌表自检全 true", all_true(core_shuli.selftest()["自检"]),
          str([k for k, v in core_shuli.selftest()["自检"].items() if not v]))

    # ---- 姓名学 81 数理
    st = core_shuli.selftest()
    check("81数理 内嵌表自检全通过", st["全部通过"] is True,
          str([k for k, v in st["自检"].items() if not v]))
    check("81数理 熊崎原表 27/8/15/31",
          (len(core_shuli.KUMAZAKI_DAJI), len(core_shuli.KUMAZAKI_JI),
           len(core_shuli.KUMAZAKI_ZHONGJI), len(core_shuli.KUMAZAKI_XIONG)) == (27, 8, 15, 31))
    check("81数理 易卜版 26/8/17/28/2",
          (len(core_shuli.YIBYI_DAJI), len(core_shuli.YIBYI_JI), len(core_shuli.YIBYI_BANJI),
           len(core_shuli.YIBYI_XIONG), len(core_shuli.YIBYI_DAXIONG)) == (26, 8, 17, 28, 2))
    check("81数理 豆丁版 30/2/15/33/1",
          (len(core_shuli.DOUDING_DAJI), len(core_shuli.DOUDING_JI),
           len(core_shuli.DOUDING_BANJI), len(core_shuli.DOUDING_XIONG),
           len(core_shuli.DOUDING_DAXIONG)) == (30, 2, 15, 33, 1))
    check("81数理 判词表 1–81 齐备", sorted(core_shuli.SHULI_TEXT) == list(range(1, 82)))
    check("81数理 熊崎 vs 易卜 分歧 ≥12 数", st["分歧数"] >= 12, str(st["分歧数"]))
    r61 = core_shuli.lookup(61)
    check("81数理 61=熊崎大吉／易卜半吉（分歧）",
          r61["吉凶"]["熊崎原表（主）"] == "大吉" and r61["吉凶"]["易卜流通版"] == "半吉",
          str(r61["吉凶"]))
    check("81数理 82→减80=2（两仪之数）",
          core_shuli.lookup(82)["查表数"] == 2 and core_shuli.lookup(82)["数名"] == "两仪之数")
    check("81数理 数理五行 15→土 / 52→木",
          core_shuli.wuxing_of(15) == "土" and core_shuli.wuxing_of(52) == "木")

    # ================= K. 皇极经世 =================
    hj = pan_huangji.selftest()
    check("皇极经世 内嵌表自检全通过", hj["全部通过"] is True,
          str([k for k, v in hj["自检"].items() if not v]))
    check("皇极经世 1元=129600年／1会=10800年／1运=360年",
          (pan_huangji.NIAN_PER_YUAN, pan_huangji.NIAN_PER_HUI, pan_huangji.NIAN_PER_YUN)
          == (129600, 10800, 360))
    check("皇极经世 六十卦配十二会无重复", len(pan_huangji.GUA_NAME2POS) == 60)
    check("皇极经世 四正卦不入六十卦",
          all(z not in pan_huangji.GUA_NAME2POS for z in pan_huangji.ZHENG_GUA))
    check("皇极经世 辰会=睽兑履泰大畜（先天圆图序）",
          [g[0] for g in pan_huangji.HUI_GUA[4]["卦"]] == ["睽", "兑", "履", "泰", "大畜"])
    check("皇极经世 午会=姤大过鼎恒巽",
          [g[0] for g in pan_huangji.HUI_GUA[6]["卦"]] == ["姤", "大过", "鼎", "恒", "巽"])
    check("皇极经世 巳会起运151 起世1801",
          pan_huangji.hui_info(6)["起运"] == 151 and pan_huangji.hui_info(6)["起世"] == 1801)
    rt = pan_huangji.run_table()
    check("皇极经世 四正卦24爻变卦全部反算一致",
          all(r["爻变反算一致"] for z in pan_huangji.ZHENG_GUA for r in rt[z]["六爻"]))
    check("皇极经世 24节气齐备无重复",
          len({r["主节气"] for z in pan_huangji.ZHENG_GUA for r in rt[z]["六爻"]}) == 24)
    y186 = pan_huangji.yun_info(186)
    check("皇极经世 第186运=午会姤上九",
          (y186["会"], y186["卦"], y186["爻名"]) == (7, "姤", "上九"), str(y186))
    y196 = pan_huangji.yun_info(196)
    check("皇极经世 第196运=午会鼎九四",
          (y196["会"], y196["卦"], y196["爻名"]) == (7, "鼎", "九四"), str(y196))
    check("皇极经世 第15运=子会震九三（主冬至）／第16运主小寒",
          pan_huangji.yun_info(15)["节气"] == "冬至"
          and pan_huangji.yun_info(16)["节气"] == "小寒")
    check("皇极经世 开物=寅会丰九四／闭物=戌会谦九三",
          pan_huangji.yun_info(pan_huangji.KAIWU["运"])["卦"] == "丰"
          and pan_huangji.yun_info(pan_huangji.BIWU["运"])["卦"] == "谦")
    check("皇极经世 会／运／卦自检全 true",
          all_true(pan_huangji.hui_info(6)["自检"])
          and all_true(pan_huangji.yun_info(186)["自检"])
          and all_true(pan_huangji.gua_info("睽")["自检"]))
    check("皇极经世 info／run_table 自检全 true",
          all_true(pan_huangji.info()["自检"]) and all_true(rt["自检"]),
          str({**pan_huangji.info()["自检"], **rt["自检"]}))
    expect_error("皇极经世 会号越界报错", pan_huangji.hui_info, 13)
    expect_error("皇极经世 会号非整数报错", pan_huangji.hui_info, "六")
    expect_error("皇极经世 运号越界报错", pan_huangji.yun_info, 361)
    expect_error("皇极经世 卦名非法报错（四正卦不入六十卦）", pan_huangji.gua_info, "乾")

    # ================= L. 占星 =================
    as_ = pan_astro.build(1990, 1, 1, 12, 0, 8.0, 104.07, 30.67, "P")
    sun = as_["星体"]["太阳"]
    check("占星 1990-01-01 12:00 太阳摩羯约10.5°",
          sun["星座"] == "摩羯" and 9.5 < sun["度数"] < 11.5,
          f'{sun["星座"]}{sun["度数"]}')
    check("占星 上升双鱼22.122°／中天射手25.0626°",
          as_["四角"]["上升"]["星座"] == "双鱼"
          and abs(as_["四角"]["上升"]["度数"] - 22.122) < 0.01
          and as_["四角"]["中天"]["星座"] == "射手"
          and abs(as_["四角"]["中天"]["度数"] - 25.0626) < 0.01,
          str(as_["四角"]))
    check("占星 昼盘（太阳在十宫）", as_["昼夜"]["盘"] == "昼盘", str(as_["昼夜"]))
    check("占星 土星摩羯得庙", as_["星体"]["土星"]["尊贵"]["庙"] is True)
    check("占星 木星巨蟹得旺", as_["星体"]["木星"]["尊贵"]["旺"] is True)
    check("占星 福点=ASC+Moon−Sun（昼盘）",
          abs(as_["福点"]["黄经"]
              - ((as_["四角"]["上升"]["黄经"] + as_["星体"]["月亮"]["黄经"]
                  - as_["星体"]["太阳"]["黄经"]) % 360)) < 0.01)
    check("占星 自检全 true", all_true(as_["自检"]), str(as_["自检"]))
    ast = pan_astro.selftest()
    check("占星 界表自检全通过", ast["全部通过"] is True,
          str([k for k, v in ast["自检"].items() if not v]))
    check("占星 埃及界合计 土57木79火66金82水76",
          ast["自检"]["埃及界合计 土57木79火66金82水76"] is True)
    check("占星 托勒密界 白羊6.00°起金星", pan_astro.bounds("白羊", 6.0, "ptolemy") == "金星")
    check("占星 埃及界 白羊6.00°起金星", pan_astro.bounds("白羊", 6.0, "egyptian") == "金星")
    check("占星 界主只归五曜",
          all(p in ("木星", "金星", "水星", "火星", "土星")
              for s in pan_astro.SIGNS
              for p, _ in pan_astro.BOUNDS_PTOLEMY[s] + pan_astro.BOUNDS_EGYPTIAN[s]))
    jup = as_["星体"]["木星"]["尊贵"]
    check("占星 木星巨蟹5.19°界主=火星（托勒密界巨蟹0–6°）",
          jup["旺"] is True and jup["界主"] == "火星" and jup["界"] is False, str(jup))
    check("占星 木星巨蟹8°得旺＋界（托勒密界巨蟹6–13°）",
          pan_astro.dignity("木星", 98.0, False, "ptolemy")["界"] is True)
    check("占星 尊贵分含界（庙5旺4三分3界2面相1）",
          as_["星体"]["土星"]["尊贵"]["尊贵分"] == 5, str(as_["星体"]["土星"]["尊贵"]))
    check("占星 埃及界与托勒密界不可混用",
          pan_astro.BOUNDS_PTOLEMY != pan_astro.BOUNDS_EGYPTIAN
          and pan_astro.bounds("金牛", 24.0, "ptolemy") == "土星")
    expect_error("占星 缺经度报错", pan_astro.build, 1990, 1, 1, 12, 0, 8.0, None, 30.67)
    expect_error("占星 缺纬度报错", pan_astro.build, 1990, 1, 1, 12, 0, 8.0, 104.07, None)
    expect_error("占星 纬度越界报错", pan_astro.build, 1990, 1, 1, 12, 0, 8.0, 104.07, 99.0)
    expect_error("占星 时区越界报错", pan_astro.build, 1990, 1, 1, 12, 0, 99.0, 104.07, 30.67)
    expect_error("占星 宫位制非法报错", pan_astro.build,
                 1990, 1, 1, 12, 0, 8.0, 104.07, 30.67, "X")
    expect_error("占星 界表名非法报错（不得 KeyError）", pan_astro.bounds, "白羊", 6.0, "bogus")
    expect_error("占星 星座非法报错（不得 KeyError）", pan_astro.bounds, "蛇夫", 6.0, "ptolemy")
    expect_error("占星 界表导出界表名非法报错", pan_astro.bounds_output, "bogus")
    check("占星 界表导出含自检且全 true",
          all_true(pan_astro.bounds_output("ptolemy")["自检"])
          and all_true(pan_astro.bounds_output("egyptian")["自检"]),
          str(pan_astro.bounds_output("ptolemy")["自检"]))
    # 夏令时对占星的影响：1988-07-01 12:00 钟表 = 11:00 标准时 = 世界时 03:00
    a_dst = pan_astro.build(1988, 7, 1, 12, 0, 8.0, 104.07, 30.67, "P")
    a_win = pan_astro.build(1988, 1, 15, 12, 0, 8.0, 104.07, 30.67, "P")
    check("占星 夏令时还原：1988-07-01 12:00 钟表 → 世界时 03:00",
          a_dst["输入"]["世界时"].startswith("1988-07-01 03:00"), a_dst["输入"]["世界时"])
    check("占星 无夏令时：1988-01-15 12:00 钟表 → 世界时 04:00",
          a_win["输入"]["世界时"].startswith("1988-01-15 04:00"), a_win["输入"]["世界时"])

    # ================= M. 统一性 =================
    outputs = {
        "八字": b, "紫微": z2, "六爻": ly, "梅花": mh, "奇门": q, "六壬": lr,
        "太乙": t26, "玄空": xk, "八宅": mg, "称骨": cg, "五运六气": wy, "择吉": zj,
        "五格": wg, "数理": pan_misc.shuli(61), "占星": as_,
        "皇极经世(会)": pan_huangji.hui_info(6), "皇极经世(运)": y186,
        # 辅助模式也必须带「自检」
        "太乙(古例)": ty, "风水(内嵌表)": fs, "姓名学(内嵌表)": st,
        "姓名学(分歧表)": pan_misc.shuli_diff(), "占星(界表)": ast,
        "占星(界表导出)": pan_astro.bounds_output("ptolemy"),
        "皇极经世(内嵌表)": hj, "皇极经世(info)": pan_huangji.info(),
        "皇极经世(闰爻表)": rt,
    }
    missing = [k for k, v in outputs.items() if "自检" not in v]
    check("全部脚本输出（含辅助模式）均含「自检」字段", not missing, f"缺：{missing}")
    not_true = {k: v["自检"] for k, v in outputs.items()
                if "自检" in v and not all_true(v["自检"])}
    check("全部脚本自检项均为 true", not not_true, str(not_true))

    # 静态审计：禁止在「自检」字面量里硬编码 True
    hard = []
    for fn in sorted(os.listdir(SCRIPTS)):
        if not fn.startswith("pan_") or not fn.endswith(".py"):
            continue
        src = open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
        for m in re.finditer(r'"自检"\s*:\s*\{(.*?)\n\s{4,}\}', src, re.S):
            if re.search(r':\s*True\s*[,}]', m.group(1)):
                hard.append(fn)
    check("自检字段内无硬编码 True（恒真检查）", not hard, f"命中：{hard}")

    # 辅助模式：CLI 层同样必须输出「自检」且全 true（SKILL 承诺「辅助模式同样输出自检」）
    aux_cli = [
        ("shuli-diff", ["pan_misc.py", "shuli-diff"]),
        ("shuli-selftest", ["pan_misc.py", "shuli-selftest"]),
        ("占星 bounds ptolemy", ["pan_astro.py", "bounds", "ptolemy"]),
        ("占星 bounds egyptian", ["pan_astro.py", "bounds", "egyptian"]),
        ("占星 selftest", ["pan_astro.py", "selftest"]),
        ("风水 selftest", ["pan_fengshui.py", "selftest"]),
        ("皇极经世 info", ["pan_huangji.py", "info"]),
        ("皇极经世 run", ["pan_huangji.py", "run"]),
        ("皇极经世 gua", ["pan_huangji.py", "gua", "睽"]),
        ("皇极经世 selftest", ["pan_huangji.py", "selftest"]),
        ("太乙 --selftest", ["pan_taiyi.py", "--selftest"]),
    ]
    aux_bad = []
    for label, argv in aux_cli:
        p = subprocess.run([sys.executable] + argv, cwd=SCRIPTS, capture_output=True,
                           text=True, encoding="utf-8")
        try:
            d = json.loads(p.stdout) if p.returncode == 0 else None
        except Exception:
            d = None
        if not isinstance(d, dict) or "自检" not in d or not all_true(d["自检"]):
            aux_bad.append(f"{label}(exit={p.returncode})")
    check("辅助模式 CLI 输出均含「自检」字段且全 true", not aux_bad, f"缺／未通过：{aux_bad}")

    # ================= N. CLI 冒烟 =================
    cli("CLI 八字 正常出盘", ["pan_bazi.py", "1990", "1", "1", "12", "0", "男",
                              "--city", "成都"])
    cli("CLI 八字 缺经度退出码2", ["pan_bazi.py", "1990", "1", "1", "12", "0", "男"],
        expect_exit=2, expect_json=False)
    cli("CLI 八字 经度越界退出码2", ["pan_bazi.py", "1990", "1", "1", "12", "0", "男",
                                    "--lon", "999"], expect_exit=2, expect_json=False)
    cli("CLI 紫微 正常出盘", ["pan_ziwei.py", "--date", "1990-01-01", "--hour", "12",
                              "--gender", "男"])
    cli("CLI 紫微 缺时辰退出码2", ["pan_ziwei.py", "--date", "1990-01-01",
                                  "--gender", "男"], expect_exit=2, expect_json=False)
    cli("CLI 紫微 缺性别退出码2", ["pan_ziwei.py", "--date", "1990-01-01",
                                  "--hour", "12"], expect_exit=2, expect_json=False)
    cli("CLI 六爻 正常出盘", ["pan_liuyao.py", "liuyao", "--date", "2026-12-17",
                              "--hour", "10", "--lines", "111000"])
    cli("CLI 梅花 正常出盘", ["pan_liuyao.py", "meihua", "--date", "2026-12-17",
                              "--hour", "10"])
    cli("CLI 奇门 正常出盘", ["pan_qimen.py", "2026", "12", "17", "10"])
    cli("CLI 奇门 置闰法退出码2", ["pan_qimen.py", "2026", "12", "17", "10",
                                   "--method", "zhirun"], expect_exit=2, expect_json=False)
    cli("CLI 六壬 正常出盘", ["pan_liuren.py", "2026", "12", "17", "10"])
    cli("CLI 太乙 正常出盘", ["pan_taiyi.py", "2026"])
    cli("CLI 风水 八宅", ["pan_fengshui.py", "bazhai", "--year", "1990",
                          "--gender", "男", "--sit", "壬", "--face", "丙"])
    cli("CLI 风水 缺性别退出码2", ["pan_fengshui.py", "bazhai", "--year", "1990",
                                   "--sit", "壬", "--face", "丙"],
        expect_exit=2, expect_json=False)
    cli("CLI 风水 玄空", ["pan_fengshui.py", "xuankong", "--year", "2026",
                          "--sit", "壬", "--face", "丙"])
    cli("CLI 杂项 称骨", ["pan_misc.py", "chenggu", "1971", "1", "27", "0"])
    cli("CLI 杂项 五运六气", ["pan_misc.py", "wuyun", "2026"])
    cli("CLI 杂项 择吉", ["pan_misc.py", "zeji", "2026", "12", "17"])
    cli("CLI 杂项 五格（正确格式）", ["pan_misc.py", "wuge", "张", "11", "三丰", "3,4"])
    cli("CLI 杂项 五格（多余参数必须报错）",
        ["pan_misc.py", "wuge", "张", "11", "三", "3", "丰", "4"],
        expect_exit=2, expect_json=False)
    cli("CLI 杂项 数理", ["pan_misc.py", "shuli", "61"])
    cli("CLI 占星 正常出盘", ["pan_astro.py", "1990", "1", "1", "12",
                              "--tz", "8", "--lon", "104.07", "--lat", "30.67"])
    cli("CLI 占星 缺经纬度退出码2", ["pan_astro.py", "1990", "1", "1", "12"],
        expect_exit=2, expect_json=False)
    cli("CLI 皇极经世", ["pan_huangji.py", "info"])

    # ---- 冲突参数／多余参数／非法输入：必须友好报错（退出码 2），不得静默忽略或 traceback
    cli("CLI 八字 --lon 与查不到的 --city 冲突退出码2",
        ["pan_bazi.py", "1990", "1", "1", "12", "0", "男",
         "--lon", "104.07", "--city", "不存在市"], expect_exit=2, expect_json=False)
    cli("CLI 八字 单独 --leap 退出码2",
        ["pan_bazi.py", "2023", "2", "15", "12", "0", "男", "--city", "成都", "--leap"],
        expect_exit=2, expect_json=False)
    cli("CLI 八字 --lon 与 --no-tst 冲突退出码2",
        ["pan_bazi.py", "1990", "1", "1", "12", "0", "男", "--lon", "104.07", "--no-tst"],
        expect_exit=2, expect_json=False)
    cli("CLI 紫微 --date 与位置参数冲突退出码2",
        ["pan_ziwei.py", "--date", "1990-01-01", "--hour", "12", "--gender", "男",
         "1990", "1", "1", "12", "男"], expect_exit=2, expect_json=False)
    cli("CLI 紫微 位置参数个数不对退出码2",
        ["pan_ziwei.py", "1990", "1", "1", "12"], expect_exit=2, expect_json=False)
    cli("CLI 紫微 位置参数非整数退出码2",
        ["pan_ziwei.py", "1990", "1", "1", "十二", "男"], expect_exit=2, expect_json=False)
    cli("CLI 紫微 传不存在的 --algorithm 退出码2（假算法选项已删除）",
        ["pan_ziwei.py", "--date", "1990-01-01", "--hour", "12", "--gender", "男",
         "--algorithm", "zhongzhou"], expect_exit=2, expect_json=False)
    cli("CLI 六爻 重复动爻退出码2",
        ["pan_liuyao.py", "liuyao", "--date", "2026-12-17", "--hour", "10",
         "--lines", "111000", "--moving", "3,3"], expect_exit=2, expect_json=False)
    cli("CLI 六爻 梅花模式传 --lines 退出码2",
        ["pan_liuyao.py", "meihua", "--date", "2026-12-17", "--hour", "10",
         "--lines", "111000"], expect_exit=2, expect_json=False)
    cli("CLI 六爻 六爻模式传 --nums 退出码2",
        ["pan_liuyao.py", "liuyao", "--date", "2026-12-17", "--hour", "10",
         "--lines", "111000", "--nums", "3,5,2"], expect_exit=2, expect_json=False)
    cli("CLI 太乙 缺年份退出码2（不得静默跑自检）",
        ["pan_taiyi.py"], expect_exit=2, expect_json=False)
    cli("CLI 太乙 --selftest 与年份同时给退出码2",
        ["pan_taiyi.py", "2026", "--selftest"], expect_exit=2, expect_json=False)
    cli("CLI 太乙 --selftest 正常", ["pan_taiyi.py", "--selftest"])
    cli("CLI 皇极经世 会号越界退出码2", ["pan_huangji.py", "hui", "13"],
        expect_exit=2, expect_json=False)
    cli("CLI 皇极经世 info 多传参数退出码2", ["pan_huangji.py", "info", "多余"],
        expect_exit=2, expect_json=False)
    cli("CLI 皇极经世 selftest 正常", ["pan_huangji.py", "selftest"])
    cli("CLI 占星 bounds 非法界表名退出码2（不得 KeyError）",
        ["pan_astro.py", "bounds", "bogus"], expect_exit=2, expect_json=False)
    cli("CLI 占星 selftest 多传参数退出码2",
        ["pan_astro.py", "selftest", "多余"], expect_exit=2, expect_json=False)
    cli("CLI 占星 bounds 正常", ["pan_astro.py", "bounds", "egyptian"])
    cli("CLI 风水 selftest 正常", ["pan_fengshui.py", "selftest"])
    cli("CLI 风水 selftest 多传选项退出码2",
        ["pan_fengshui.py", "selftest", "--year", "2026"], expect_exit=2, expect_json=False)
    cli("CLI 风水 bazhai 缺坐山退出码2",
        ["pan_fengshui.py", "bazhai", "--year", "1990", "--gender", "男", "--face", "丙"],
        expect_exit=2, expect_json=False)
    cli("CLI 杂项 shuli-diff 正常", ["pan_misc.py", "shuli-diff"])
    cli("CLI 杂项 非称骨模式传时间参数退出码2",
        ["pan_misc.py", "wuyun", "2026", "--lunar"], expect_exit=2, expect_json=False)
    cli("CLI 数据表可复现性校验（导出后逐字节比对）", ["check_tables.py"])

    # 非 UTF-8 环境（英文 Windows 默认 cp1252）下不得因中文输出崩溃
    cli("CLI 非 UTF-8 环境下中文输出不崩溃",
        ["pan_bazi.py", "1990", "1", "1", "12", "0", "男", "--city", "成都"],
        env_extra={"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
    cli("CLI 数据表校验在非 UTF-8 环境下不崩溃",
        ["check_tables.py"],
        env_extra={"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})

    # ================= O. 文档与实现一致性 =================
    def _read_doc(name):
        p = os.path.join(SCRIPTS, "..", name)
        with open(p, encoding="utf-8") as f:
            return f.read()

    skill_md = _read_doc("SKILL.md")
    check("SKILL.md 输出规则：默认只给结论，口径与自检明细默认不展开",
          "默认只给结果" in skill_md and "默认不展开" in skill_md
          and "口径声明" in skill_md and "自检明细" in skill_md)
    check("SKILL.md 输出规则：仅口径影响结论时提醒一句；追问「怎么算的」才展示完整口径与自检",
          "只在口径会影响结论时提醒一句" in skill_md
          and "怎么算的" in skill_md
          and "再展示完整口径声明与自检信息" in skill_md)
    check("SKILL.md 输出规则：脚本 JSON 保留口径声明与自检，不因前台简洁删除；落盘仍原样抄入",
          "不得为了前台简洁而删改脚本输出" in skill_md
          and "必须原样抄入落盘文件" in skill_md
          and "口径声明原样转述" not in skill_md)
    ziwei_md = _read_doc(os.path.join("references", "ziwei.md"))
    check("references/ziwei.md 未宣称存在其他安星 algorithm 选项",
          "algorithm=default" in ziwei_md and "唯一实现" in ziwei_md)

    bazi_md = _read_doc(os.path.join("references", "bazi.md"))
    tpl02 = _read_doc(os.path.join("templates", "02_断语.md"))
    check("文档一致性：流年三层／神煞 C 层／替代假设／反馈校准／自审 9 项",
          all(k in bazi_md for k in ("发生层", "形态层", "结局层", "至少一个反向或替代解释",
                                    "神煞只作 C 层修饰", "匿名化回归"))
          and "自审（强制，9 项）" in skill_md and "自审：9/9 通过" in tpl02
          and "B 层流年断语" in skill_md,
          "SKILL.md／references/bazi.md／templates/02_断语.md 不一致")
    sources_md = _read_doc(os.path.join("classics", "SOURCES.md"))
    check("classics/SOURCES.md 子平核源表字段齐全且覆盖四书与红鸾",
          all(k in sources_md for k in ("卷次／篇名", "版本／整理者", "原文短引",
                                        "核对状态", "分歧说明", "子平真诠", "滴天髓阐微",
                                        "三命通会", "渊海子平", "红鸾")),
          "SOURCES.md 子平核源表缺失字段或书目")


if __name__ == "__main__":
    import core_io
    core_io.use_utf8_stdout()
    run()
    passed = sum(1 for r in RESULTS if r["通过"])
    total = len(RESULTS)
    out = {"通过": passed, "总数": total, "明细": RESULTS}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if passed == total else 1)
