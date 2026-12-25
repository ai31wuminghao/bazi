# -*- coding: utf-8 -*-
"""
紫微斗数排盘（确定性计算层）。
底层：iztro-py（纯 Python 实现，对齐 iztro 通用安星算法）。
本脚本额外内置一套**独立**的起紫微算法，与 iztro 结果交叉校验。

用法：
  python pan_ziwei.py 2000 8 16 6 男 [--late-zi next_day|same_day] [--fix-leap]
  python pan_ziwei.py --date 1990-01-01 --hour 12 --gender 男
  python pan_ziwei.py --date 1990-01-01 --hour 12 --gender 男 --liunian 2026
  python pan_ziwei.py --date 1990-01-01 --hour 12 --gender 男 --brightness quanshu --geju

v1.6 草案（仅紫微模块）：
  默认不传 --liunian/--brightness/--geju 时，输出结构与字段值与 v1.5 逐字段一致。
  --liunian 采用立春交节换年；--brightness 默认 iztro，可切 quanshu（L2 重构表）；
  --geju 输出首批核心格局（必须/加分/破格三层，带证据层级与破格警示）。

参考项目（仅借鉴结构与判定思路，用 Python 重写；未搬入命盘数据集、程序生成解读、
lib/classics 改写段落、课堂笔记正文或受限文本）：
  https://github.com/Renhuai123/ziwei-doushu （main）
  lib/ziwei/sihua.ts、patterns*.ts、school-config.ts、school-data.ts、scripts/regression/

MIT License
Copyright (c) 2026 紫微研究

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from __future__ import annotations

import argparse
import json

try:
    from iztro_py import astro
    from iztro_py.i18n.locales.zh_CN import translations as _ZH
except ImportError as _e:  # pragma: no cover
    raise ImportError(
        "iztro-py 内部接口不可用：i18n.locales.zh_CN 属 iztro-py 的内部模块路径，"
        "升级后可能变更。本技能锁定 iztro-py==0.5.1，"
        "请执行：python -m pip install -r requirements.txt。"
        f"原始错误：{_e}"
    ) from _e

if not all(k in _ZH for k in ("stars", "heavenlyStem", "earthlyBranch")):
    raise ImportError(
        "iztro-py 的 zh_CN 翻译表结构与预期不符（缺 stars / heavenlyStem / earthlyBranch）。"
        "本技能锁定 iztro-py==0.5.1，请勿升级后直接运行。"
    )

from lunar_python import Lunar, LunarMonth, Solar

_STAR_ZH = {}
_STAR_ZH.update(_ZH["stars"].get("major", {}))
_STAR_ZH.update(_ZH["stars"].get("minor", {}))


def zh_star(name):
    """iztro 内部星名（如 wuquMaj）→ 中文星名。"""
    return _STAR_ZH.get(name, name)


# 紫府镜像（以寅申为轴）：紫微在 X -> 天府在 Y
MIRROR = {"子": "辰", "丑": "卯", "寅": "寅", "卯": "丑", "辰": "子", "巳": "亥",
          "午": "戌", "未": "酉", "申": "申", "酉": "未", "戌": "午", "亥": "巳"}
ZIWEI_SERIES = {"天机": -1, "太阳": -3, "武曲": -4, "天同": -5, "廉贞": -8}  # 相对紫微逆布
TIANFU_SERIES = {"太阴": 1, "贪狼": 2, "巨门": 3, "天相": 4, "天梁": 5, "七杀": 6, "破军": 10}
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
YIN0 = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]  # 寅=0 索引

# 主星亮度表（列序：寅卯辰巳午未申酉戌亥子丑）——与 iztro 内置表逐格对齐
BRIGHTNESS = {
    "紫微": "旺旺得旺庙庙旺旺得旺平庙",
    "天机": "得旺利平庙陷得旺利平庙陷",
    "太阳": "旺庙旺旺旺得得陷不陷陷不",
    "武曲": "得利庙平旺庙得利庙平旺庙",
    "天同": "利平平庙陷不旺平平庙旺不",
    "廉贞": "庙平利陷平利庙平利陷平利",
    "天府": "庙得庙得旺庙得旺庙得庙庙",
    "太阴": "旺陷陷陷不不利不旺庙庙庙",
    "贪狼": "平利庙陷旺庙平利庙陷旺庙",
    "巨门": "庙庙陷旺旺不庙庙陷旺旺不",
    "天相": "庙陷得得庙得庙陷得得庙庙",
    "天梁": "庙庙庙陷庙旺陷得庙陷庙旺",
    "七杀": "庙旺庙平旺庙庙庙庙平旺庙",
    "破军": "得陷旺平庙旺得陷旺平庙旺",
}

# ---------------------------------------------------------------------------
# v1.6 草案：紫微运限、亮度双版本、首批格局
# ---------------------------------------------------------------------------
STEMS = "甲乙丙丁戊己庚辛壬癸"
# 十干四化表（与 references/ziwei.md A7 一致；庚干默认 太阴科/天同忌）
SIHUA_TABLE = {
    "甲": {"禄": "廉贞", "权": "破军", "科": "武曲", "忌": "太阳"},
    "乙": {"禄": "天机", "权": "天梁", "科": "紫微", "忌": "太阴"},
    "丙": {"禄": "天同", "权": "天机", "科": "文昌", "忌": "廉贞"},
    "丁": {"禄": "太阴", "权": "天同", "科": "天机", "忌": "巨门"},
    "戊": {"禄": "贪狼", "权": "太阴", "科": "右弼", "忌": "天机"},
    "己": {"禄": "武曲", "权": "贪狼", "科": "天梁", "忌": "文曲"},
    "庚": {"禄": "太阳", "权": "武曲", "科": "太阴", "忌": "天同"},
    "辛": {"禄": "巨门", "权": "太阳", "科": "文曲", "忌": "文昌"},
    "壬": {"禄": "天梁", "权": "紫微", "科": "左辅", "忌": "武曲"},
    "癸": {"禄": "破军", "权": "巨门", "科": "太阴", "忌": "贪狼"},
}

# 《紫微斗数全书》卷三详文重构的 quanshu 亮度表（L2 转录，非影印 L1）。
# 列序同 BRIGHTNESS（寅卯辰巳午未申酉戌亥子丑）。
# 记法：庙=庙、旺=旺、得=得地、利=利益、平=和平、不=不得地、陷=落陷。
# 说明：卷三各星详文与同卷〈论诸星同垣各司所宜分别富贵贫贱夭寿〉总表、以及
# 万卷国学等转录本在少数格有异文（见 BRIGHTNESS_TEXT_NOTES 与 registry.md）。
BRIGHTNESS_QUANSHU = {
    "紫微": "旺旺得旺庙庙旺旺得旺平庙",
    "天机": "得旺利平庙陷得旺利平庙陷",
    "太阳": "旺庙旺旺旺得得平陷陷陷陷",
    "武曲": "得利庙平旺庙得利庙平旺庙",
    "天同": "利平平庙陷不旺平平庙旺不",
    "廉贞": "平平利陷平利庙平利陷平利",
    "天府": "庙庙庙得旺庙得旺庙得旺庙",
    "太阴": "庙陷陷陷陷利利庙庙庙庙庙",
    "贪狼": "平利庙陷旺庙平利庙陷旺庙",
    "巨门": "庙庙平旺旺不庙庙平旺旺不",
    "天相": "庙陷得得庙得庙陷得得庙庙",
    "天梁": "庙庙庙陷庙庙陷得庙陷庙庙",
    "七杀": "庙旺庙平旺庙庙旺庙平旺庙",
    "破军": "得陷旺平庙旺得陷旺平庙旺",
}

BRIGHTNESS_TEXT_NOTES = {
    ("太阳", "酉"): "卷三详文「卯宫庙、酉宫和平」；同卷总表未列酉",
    ("太阳", "戌"): "卷三详文「辰旺、戌陷」；同卷总表未列戌",
    ("太阳", "丑"): "卷三详文「丑宫陷、未宫得地」；同卷总表未列丑",
    ("廉贞", "寅"): "卷三详文「寅宫和平、申宫入庙」；同卷总表作「庙寅申」，L2 异文",
    ("天府", "卯"): "卷三详文「卯宫入庙、酉宫旺地」；同卷总表作「地卯」，L2 异文",
    ("天府", "子"): "卷三详文「子午旺地」；同卷总表作「庙子」，L2 异文",
    ("太阴", "寅"): "卷三详文「子丑寅入庙」；同卷总表作「旺寅」，L2 异文",
    ("太阴", "午"): "卷三详文「午宫陷」；同卷总表未列午",
    ("太阴", "未"): "卷三详文「未申利益」；同卷总表未列未",
    ("太阴", "酉"): "卷三详文「酉戌亥入庙」；同卷总表作「旺酉」，L2 异文",
    ("太阴", "戌"): "卷三详文「酉戌亥入庙」；同卷总表作「旺戌」，L2 异文",
    ("巨门", "辰"): "卷三详文「辰戌和平」；同卷总表作「陷辰戌」，L2 异文",
    ("巨门", "戌"): "卷三详文「辰戌和平」；同卷总表作「陷辰戌」，L2 异文",
    ("天梁", "未"): "卷三详文「丑未入庙」；同卷总表作「旺丑未」，L2 异文",
    ("天梁", "丑"): "卷三详文「丑未入庙」；同卷总表作「旺丑未」，L2 异文",
    ("七杀", "酉"): "卷三详文「卯酉旺地」；同卷总表作「旺卯酉」，iztro 作庙",
}

# 禄存（流禄同）按年干（与 references/ziwei.md A6 同）
LUCUN_BY_STEM = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
                 "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}


def brightness_diff(version_a="iztro", version_b="quanshu"):
    """两版主星亮度表逐格差异（星 × 宫），返回 list[dict]。"""
    ta = BRIGHTNESS if version_a == "iztro" else BRIGHTNESS_QUANSHU
    tb = BRIGHTNESS_QUANSHU if version_b == "quanshu" else BRIGHTNESS
    rows = []
    for star in BRIGHTNESS:
        for col, zhi in enumerate(YIN0):
            a, b = ta[star][col], tb[star][col]
            if a != b:
                rows.append({"星": star, "宫": zhi, "iztro": a, "quanshu": b,
                             "备注": BRIGHTNESS_TEXT_NOTES.get((star, zhi), "")})
    return rows


def liunian_ganzhi_at(y, m, d, hour=12, minute=0):
    """指定日期时刻的流年干支（立春交节精确换年，lunar_python 精确节气）。"""
    gz = Solar.fromYmdHms(int(y), int(m), int(d), int(hour), int(minute), 0).getLunar().getYearInGanZhiExact()
    return gz[0], gz[1]


def liunian_ganzhi(year):
    """--liunian 年份的流年干支：取该公历年立春之后的年干支。"""
    return liunian_ganzhi_at(year, 7, 1, 12, 0)


def month_ganzhi(liunian_stem, month):
    """流月干支（紫微通行五虎遁：流年干起寅月，按农历月序 1–12；非节气月）。"""
    if liunian_stem not in SIHUA_TABLE:
        raise ValueError(f"未知天干：{liunian_stem!r}")
    start = {"甲": 2, "己": 2, "乙": 4, "庚": 4, "丙": 6, "辛": 6,
             "丁": 8, "壬": 8, "戊": 0, "癸": 0}[liunian_stem]
    stem = STEMS[(start + int(month) - 1) % 10]
    branch = BRANCHES[(2 + int(month) - 1) % 12]
    return stem, branch


def day_ganzhi_lunar(year, month, day):
    """农历日期的日干支；返回 (日干, 日支, 对应公历 YYYY-M-D)。"""
    import core_calendar as C
    try:
        lm = LunarMonth.fromYm(int(year), int(month))
        if lm is None:
            raise C.InputError(f"流日农历月份无效：{year}年{month}月")
        cnt = lm.getDayCount()
        if not (1 <= int(day) <= cnt):
            raise C.InputError(f"流日农历日期无效：{year}年{month}月只有 {cnt} 天，收到 {day} 日")
        lu = Lunar.fromYmd(int(year), int(month), int(day))
    except C.InputError:
        raise
    except Exception as e:
        raise C.InputError(f"流日农历日期无效：{year}年{month}月{day}日（{e}）")
    gz = lu.getDayInGanZhi()
    return gz[0], gz[1], lu.getSolar().toYmd()


def hour_ganzhi(day_stem, hour_arg):
    """流时干支（五鼠遁）。hour_arg 为 0–23 整数或十二地支字。返回 (干, 支, 标签)。"""
    if isinstance(hour_arg, str) and hour_arg in BRANCHES:
        bidx = BRANCHES.index(hour_arg)
        label = hour_arg + "时"
    else:
        h = int(hour_arg)
        bidx = ((h + 1) // 2) % 12
        label = f"{h:02d}时"
    start = {"甲": 0, "己": 0, "乙": 2, "庚": 2, "丙": 4, "辛": 4,
             "丁": 6, "壬": 6, "戊": 8, "癸": 8}[day_stem]
    return STEMS[(start + bidx) % 10], BRANCHES[bidx], label


def _normalize_flow_args(liunian, liuyue, liuri, liushi):
    import core_calendar as C
    if liunian is None:
        if any(x is not None for x in (liuyue, liuri, liushi)):
            raise C.InputError("--liuyue/--liuri/--liushi 必须配合 --liunian 使用")
        return None
    if isinstance(liunian, bool):
        raise C.InputError("--liunian 须为整数年份")
    try:
        year = int(liunian)
    except (TypeError, ValueError):
        raise C.InputError(f"--liunian 须为整数年份，收到 {liunian!r}")
    if not (1900 <= year <= 2100):
        raise C.InputError(f"--liunian 年份须在 1900–2100 之间（lunar_python 支持范围），收到 {year}")
    month = day = None
    if liuyue is not None:
        if isinstance(liuyue, bool):
            raise C.InputError("--liuyue 须为 1–12 整数")
        try:
            month = int(liuyue)
        except (TypeError, ValueError):
            raise C.InputError(f"--liuyue 须为 1–12 整数，收到 {liuyue!r}")
        if not (1 <= month <= 12):
            raise C.InputError(f"--liuyue 须为 1–12，收到 {month}")
    if liuri is not None:
        if month is None:
            raise C.InputError("--liuri 必须配合 --liuyue 使用")
        if isinstance(liuri, bool):
            raise C.InputError("--liuri 须为 1–30 整数")
        try:
            day = int(liuri)
        except (TypeError, ValueError):
            raise C.InputError(f"--liuri 须为 1–30 整数，收到 {liuri!r}")
        if not (1 <= day <= 30):
            raise C.InputError(f"--liuri 须为 1–30，收到 {day}")
    hour_arg = None
    if liushi is not None:
        if day is None:
            raise C.InputError("--liushi 必须配合 --liuri 使用")
        if isinstance(liushi, str):
            s = liushi.strip()
            if s in BRANCHES:
                hour_arg = s
            else:
                try:
                    h = int(s)
                except ValueError:
                    raise C.InputError(f"--liushi 须为 0–23 整数或十二地支字，收到 {liushi!r}")
                if not (0 <= h <= 23):
                    raise C.InputError(f"--liushi 须为 0–23，收到 {h}")
                hour_arg = h
        elif isinstance(liushi, bool) or not isinstance(liushi, int):
            raise C.InputError(f"--liushi 须为 0–23 整数或十二地支字，收到 {liushi!r}")
        else:
            if not (0 <= liushi <= 23):
                raise C.InputError(f"--liushi 须为 0–23，收到 {liushi}")
            hour_arg = liushi
    return {"year": year, "month": month, "day": day, "hour": hour_arg}


def _star_positions(chart):
    pos = {}
    for p in chart["十二宫"]:
        for key in ("主星", "辅星", "杂曜"):
            for s in p.get(key, []):
                nm = s.get("星")
                if nm and nm not in pos:
                    pos[nm] = p
    return pos


def _palace_by_branch(chart, zhi):
    for p in chart["十二宫"]:
        if p["地支"] == zhi:
            return p
    return None


def _palace_by_name(chart, name):
    for p in chart["十二宫"]:
        if p["宫名"] == name:
            return p
    return None


def _palace_brief(p):
    if not p:
        return None
    return {"宫名": p["宫名"], "地支": p["地支"], "天干": p["天干"]}


def _layer_events(layer, stem, star_pos):
    events = []
    if stem not in SIHUA_TABLE:
        return events
    for typ, star in SIHUA_TABLE[stem].items():
        q = star_pos.get(star)
        events.append({"来源层级": layer, "天干": stem, "四化": typ, "星": star,
                       "落宫": q["宫名"] if q else None,
                       "宫位地支": q["地支"] if q else None})
    return events


def _overlay_events(chart, layers):
    """合并多层四化：标出星曜叠化、宫位双化同宫/跨层叠化。"""
    star_pos = _star_positions(chart)
    events = []
    for layer_name, stem in layers:
        events.extend(_layer_events(layer_name, stem, star_pos))

    by_star = {}
    for e in events:
        by_star.setdefault(e["星"], []).append(e)
    star_overlay = []
    for star, es in by_star.items():
        by_typ = {}
        for e in es:
            by_typ.setdefault(e["四化"], []).append(e["来源层级"])
        for typ, lys in by_typ.items():
            if len(lys) >= 2:
                star_overlay.append({"星": star, "四化": typ, "来源层": lys,
                                     "类型": "叠化", "说明": "叠" + typ})

    order = {p["宫名"]: i for i, p in enumerate(chart["十二宫"])}
    by_palace = {}
    for e in events:
        if e["落宫"]:
            by_palace.setdefault(e["落宫"], []).append(e)
    palace_overlay, dual_same, stacked = [], [], []
    for pname in sorted(by_palace, key=lambda n: order.get(n, 99)):
        es = by_palace[pname]
        if len(es) < 2:
            continue
        layer_counts = {}
        for e in es:
            layer_counts[e["来源层级"]] = layer_counts.get(e["来源层级"], 0) + 1
        same_layer_multi = any(v >= 2 for v in layer_counts.values())
        by_typ = {}
        for e in es:
            by_typ.setdefault(e["四化"], []).append(e["来源层级"])
        stack_types = [t for t, lys in by_typ.items() if len(set(lys)) >= 2]
        flags = []
        if same_layer_multi:
            flags.append("双化同宫")
        if stack_types:
            flags.append("叠化")
        item = {
            "宫位": pname,
            "地支": es[0]["宫位地支"],
            "事件": [{"来源层级": e["来源层级"], "四化": e["四化"], "星": e["星"]} for e in es],
            "双化同宫": same_layer_multi,
            "叠化": bool(stack_types),
            "标记": flags,
        }
        palace_overlay.append(item)
        if same_layer_multi:
            dual_same.append({"宫位": pname, "地支": es[0]["宫位地支"],
                              "事件": item["事件"]})
        if stack_types:
            for typ in stack_types:
                stacked.append({"宫位": pname, "四化": typ,
                                "来源层": [e["来源层级"] for e in es if e["四化"] == typ]})
    return {"事件": events, "星曜叠化": star_overlay, "宫位叠加": palace_overlay,
            "双四化同宫": dual_same, "叠化": stacked}


def _self_hua(chart):
    """宫干自化：离心=宫干化星落本宫；向心=宫干化星落对宫（飞星派通行结构口径）。"""
    star_pos = _star_positions(chart)
    out = {"口径": "离心自化＝宫干化星落本宫；向心自化＝宫干化星落对宫（飞星派通行口径之一，L3 现代说/流派工具；仅结构标记，不单独断吉凶）",
           "离心自化": [], "向心自化": []}
    for p in chart["十二宫"]:
        stem = p["天干"]
        if stem not in SIHUA_TABLE:
            continue
        bidx = BRANCHES.index(p["地支"])
        for typ, star in SIHUA_TABLE[stem].items():
            q = star_pos.get(star)
            if not q:
                continue
            if q["地支"] == p["地支"]:
                out["离心自化"].append({"宫位": p["宫名"], "宫位地支": p["地支"],
                                        "宫干": stem, "四化": typ, "星": star})
            elif BRANCHES.index(q["地支"]) == (bidx + 6) % 12:
                out["向心自化"].append({"宫位": p["宫名"], "宫位地支": p["地支"],
                                        "宫干": stem, "四化": typ, "星": star,
                                        "对宫": q["宫名"]})
    return out


def _laiyin(chart):
    """来因宫：生年干与宫干相同之宫；化忌路径优先，并列多宫。"""
    birth_stem = chart["年干支"][0]
    sihua = SIHUA_TABLE[birth_stem]
    same = [p for p in chart["十二宫"] if p["天干"] == birth_stem]
    names = [p["宫名"] for p in same]
    pos = _star_positions(chart)
    ji_star = sihua["忌"]
    ji_pal = pos.get(ji_star)
    incoming_ji = [p["宫名"] for p in chart["十二宫"]
                   if SIHUA_TABLE.get(p["天干"], {}).get("忌") == ji_star]
    checks = {}
    for typ, star in sihua.items():
        checks[typ] = [p["宫名"] for p in chart["十二宫"]
                       if SIHUA_TABLE.get(p["天干"], {}).get(typ) == star]
    path = (f"{birth_stem}干 → 化忌{ji_star} → 落{ji_pal['宫名'] if ji_pal else '（未在盘）'}"
            f" → 宫干同{birth_stem}者：{'、'.join(names) if names else '无'}")
    return {
        "生年干": birth_stem,
        "来因宫": names,
        "来因宫地支": [p["地支"] for p in same],
        "化忌优先路径": path,
        "生年化忌星": ji_star,
        "化忌所在宫": ji_pal["宫名"] if ji_pal else None,
        "宫干化忌同星之宫": incoming_ji,
        "四化来因核验": checks,
        "边界": "生年干在十二宫天干可出现两次（12 宫配 10 干必有重干），多宫并列、不取单一；来因宫仅为飞星派结构标记，不是单独断语。",
    }


def _decadal_for_age(chart, age):
    for p in chart["十二宫"]:
        d = p.get("大限")
        if not d:
            continue
        r = d.get("起止")
        if r and len(r) == 2 and r[0] <= age <= r[1]:
            return p
    return None


def liunian_analysis(chart, liunian, liuyue=None, liuri=None, liushi=None,
                     birth_lunar_year=None):
    """运限四化 / 自化 / 来因宫 / 流年诸曜（v1.6 草案）。"""
    args = _normalize_flow_args(liunian, liuyue, liuri, liushi)
    year = args["year"]
    stem, branch = liunian_ganzhi(year)
    pos = _star_positions(chart)
    if birth_lunar_year is None:
        try:
            birth_lunar_year = Solar.fromYmd(1990, 1, 1).getLunar().getYear()
        except Exception:
            birth_lunar_year = year
    age = year - int(birth_lunar_year) + 1

    dec_p = _decadal_for_age(chart, age)
    if dec_p:
        d = dec_p.get("大限") or {}
        dec = {"宫位": dec_p["宫名"], "地支": dec_p["地支"], "天干": dec_p["天干"],
               "起止": d.get("起止"), "四化": SIHUA_TABLE[dec_p["天干"]],
               "虚岁": age}
    else:
        dec = {"状态": "未起大限或超出本命大限表（不输出大限四化）", "虚岁": age}

    yn_ming_p = _palace_by_branch(chart, branch)
    liunian_block = {"年份": year, "干支": stem + branch, "天干": stem, "地支": branch,
                     "流年命宫": _palace_brief(yn_ming_p), "四化": SIHUA_TABLE[stem]}
    layers = [("生年", chart["年干支"][0])]
    if dec_p:
        layers.append(("大限", dec_p["天干"]))
    layers.append(("流年", stem))

    layer_info = {
        "生年": {"天干": chart["年干支"][0], "四化": SIHUA_TABLE[chart["年干支"][0]]},
    }
    if dec_p:
        layer_info["大限"] = {"天干": dec_p["天干"], "四化": SIHUA_TABLE[dec_p["天干"]]}
    layer_info["流年"] = {"天干": stem, "四化": SIHUA_TABLE[stem]}

    out = {
        "目标": {"流年": year, "虚岁": age},
        "口径声明": {
            "流年干支": "以立春交节时刻为界（lunar_python getYearInGanZhiExact）；--liunian 年份指该公历年立春之后的流年（如 2024→甲辰）；与 iztro 默认农历正月初一换年不同，边界日须按交节时刻核验",
            "大限": "按本命盘大限表查虚岁（虚岁＝流年－出生农历年＋1），大限四化取大限宫宫干；未起大限或超出表列则不输出大限四化",
            "流年命宫": "取流年地支所在宫（通行简法；未处理流年斗君起法，属本脚本局限，不据此单独断事）",
            "流月": "五虎遁：以流年干起寅月、按农历月序（非节气月）；只输出流月干支与四化，不输出流月命宫",
            "流日": "按农历年月日换公历取日柱（以农历日为单位，不按 23 时换日）",
            "流时": "五鼠遁：日干起子时、按时辰地支取时干；23 时子时归本日流日",
            "四化表": "十干四化表（庚干默认 太阳禄/武曲权/太阴科/天同忌；流派争议见 references/ziwei.md）",
            "自化": "离心＝宫干化星落本宫；向心＝宫干化星落对宫；飞星派通行结构口径之一（L3 现代说/流派工具），仅作结构标记，不单独断吉凶",
            "来因宫": "生年干与宫干相同之宫；12 宫配 10 干可能重干，多宫并列；化忌路径优先；仅作飞星派结构标记",
        },
        "大限": dec,
        "流年": liunian_block,
        "四化层": layer_info,
        "宫干自化": _self_hua(chart),
        "来因宫": _laiyin(chart),
    }

    month_stem = None
    if args["month"] is not None:
        m_stem, m_branch = month_ganzhi(stem, args["month"])
        month_stem = m_stem
        out["流月"] = {"农历月": args["month"], "干支": m_stem + m_branch,
                       "天干": m_stem, "地支": m_branch, "四化": SIHUA_TABLE[m_stem],
                       "局限": "农历月序五虎遁、不按节气月；未起流月命宫"}
        layers.append(("流月", m_stem))
        layer_info["流月"] = {"天干": m_stem, "四化": SIHUA_TABLE[m_stem]}
    day_stem = None
    if args["day"] is not None:
        d_stem, d_branch, solar_ymd = day_ganzhi_lunar(year, args["month"], args["day"])
        day_stem = d_stem
        out["流日"] = {"农历": f"{year}年{args['month']}月{args['day']}日",
                       "对应公历（示意）": solar_ymd, "干支": d_stem + d_branch,
                       "天干": d_stem, "地支": d_branch, "四化": SIHUA_TABLE[d_stem],
                       "局限": "以农历日为单位取日柱，不按 23 时换日"}
        layers.append(("流日", d_stem))
        layer_info["流日"] = {"天干": d_stem, "四化": SIHUA_TABLE[d_stem]}
    if args["hour"] is not None:
        h_stem, h_branch, h_label = hour_ganzhi(day_stem, args["hour"])
        out["流时"] = {"时辰": h_label, "干支": h_stem + h_branch,
                       "天干": h_stem, "地支": h_branch, "四化": SIHUA_TABLE[h_stem],
                       "局限": "五鼠遁；晚子时不另改流日日柱"}
        layers.append(("流时", h_stem))
        layer_info["流时"] = {"天干": h_stem, "四化": SIHUA_TABLE[h_stem]}

    overlay = _overlay_events(chart, layers)
    out["四化事件"] = overlay["事件"]
    out["四化叠加"] = {k: v for k, v in overlay.items() if k != "事件"}

    # 流年诸曜：仅实现《全书》卷二明载的流禄/流羊/流陀；其余列入未核对，不冒充核源
    lu = LUCUN_BY_STEM[stem]
    lu_idx = BRANCHES.index(lu)
    yang = BRANCHES[(lu_idx + 1) % 12]
    tuo = BRANCHES[(lu_idx - 1) % 12]
    out["流年诸曜"] = {
        "已核对": {
            "流禄": {"地支": lu, "宫位": (_palace_by_branch(chart, lu) or {}).get("宫名")},
            "流羊": {"地支": yang, "宫位": (_palace_by_branch(chart, yang) or {}).get("宫名")},
            "流陀": {"地支": tuo, "宫位": (_palace_by_branch(chart, tuo) or {}).get("宫名")},
        },
        "来源": "《紫微斗数全书》〈安流禄流羊流陀诀〉（识典古籍七卷本卷三；中华典藏本卷二；L2 转录）",
        "未核对未实现": ["流昌", "流曲", "流魁", "流钺", "流马"],
        "说明": "仅实现《全书》〈安流禄流羊流陀诀〉明载之流禄/流羊/流陀；流昌、流曲、流魁、流钺、流马未见《全书》原文明文（现代通行说仅 L3），列入未核对清单，不输出断定。",
    }
    return out


# ---------------------------------------------------------------------------
# 首批核心格局（仅命宫三方四正可判定；三合派，不混飞星断语）
# ---------------------------------------------------------------------------
def _sanfang_branches(branch):
    i = BRANCHES.index(branch)
    return {branch, BRANCHES[(i + 4) % 12], BRANCHES[(i + 8) % 12], BRANCHES[(i + 6) % 12]}


def _palace_stars(p, keys=("主星", "辅星", "杂曜")):
    out = []
    for k in keys:
        for s in p.get(k, []):
            if s.get("星"):
                out.append(s["星"])
    return out


def _palace_has_mutagen(p, typ="忌", keys=("主星", "辅星", "杂曜")):
    for k in keys:
        for s in p.get(k, []):
            if s.get("mutagen") == typ:
                return True
    return False


def _adjacent_branches(branch):
    i = BRANCHES.index(branch)
    return BRANCHES[(i - 1) % 12], BRANCHES[(i + 1) % 12]


def judge_patterns(chart):
    """首批九格局判定（命宫三方四正）；返回带口径、自检与分批清单的 dict。"""
    palaces = chart["十二宫"]
    by_branch = {p["地支"]: p for p in palaces}
    ming = _palace_by_name(chart, "命宫") or by_branch[chart["命宫"]["地支"]]
    ming_branch = ming["地支"]
    sf_branches = _sanfang_branches(ming_branch)
    sf_palaces = [by_branch[b] for b in BRANCHES if b in sf_branches]
    sf_names = [p["宫名"] for p in sf_palaces]
    ming_main = [s["星"] for s in ming.get("主星", [])]
    ming_all = _palace_stars(ming)
    sf_all = []
    for p in sf_palaces:
        sf_all.extend(_palace_stars(p))
    sf_all_set = set(sf_all)
    sf_mains = set()
    for p in sf_palaces:
        sf_mains.update(s["星"] for s in p.get("主星", []))
    ji_xing = {"左辅", "右弼", "文昌", "文曲", "天魁", "天钺", "禄存"}
    sha_xing = {"擎羊", "陀罗", "火星", "铃星"}
    kong_jie = {"地空", "地劫"}
    sf_has_ji = sorted(sf_all_set & ji_xing)
    sf_has_sha = sorted(sf_all_set & sha_xing)
    sf_has_kj = sorted(sf_all_set & kong_jie)
    sf_has_ji_mut = [p["宫名"] for p in sf_palaces if _palace_has_mutagen(p, "忌")]
    year_stem = chart["年干支"][0]

    def mk(name, evidence, source, must, bonus, break_rule, status, formed,
           satisfied, unmet, bonus_hit, warnings, involved, note=""):
        return {"格局名": name, "成立": bool(formed), "判定": status,
                "成立条件": {"必须": must, "加分": bonus, "破格": break_rule},
                "已满足": satisfied, "未满足": unmet, "加分项": bonus_hit,
                "破格警示": warnings, "涉及宫位": involved,
                "证据层级": evidence, "来源": source, "备注": note}

    patterns = []

    # 1) 君臣庆会：定贵局「紫微左右同守命是也，更会相武阴妙上」
    must = ["命宫主星含紫微", "左辅与右弼同守命宫"]
    sat = [c for c, ok in zip(must, ["紫微" in ming_main,
                                     "左辅" in ming_all and "右弼" in ming_all]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正会天相", "三方四正会武曲", "三方四正会太阴"]
    bhit = [c for c, ok in zip(bonus, ["天相" in sf_all_set, "武曲" in sf_all_set,
                                        "太阴" in sf_all_set]) if ok]
    core = not unmet
    relaxed = ("紫微" in ming_main and "左辅" in sf_all_set and "右弼" in sf_all_set)
    if core:
        status, evidence, formed = "成格（本格）", "B", True
    elif relaxed:
        status, evidence, formed = "成格（现代放宽：左辅右弼仅会照三方四正；非经典本格）", "L3 现代说", True
    else:
        status, evidence, formed = "未成格", "B（本格）", False
    warn = []
    if core and (sf_has_sha or sf_has_kj or sf_has_ji_mut):
        warn.append("本格成立但三方四正见煞/空劫/化忌，格局减色；须同报制化，不作纯吉断")
    if not core and relaxed:
        warn.append("仅符合现代放宽的三方会照说（L3 现代说），不得当作《全书》本格")
    patterns.append(mk("君臣庆会", evidence,
                       "《紫微斗数全书》卷二〈定贵局〉「君臣庆会，紫微左右同守命是也，更会相武阴妙上」（L2 转录）；放宽说为 L3 现代说",
                       must, bonus, ["本格：紫微与左右同守命；若仅三方会左右，只算现代放宽说"],
                       status, formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "本格以《全书》原文为准；参考项目三方会照说降为 L3"))

    # 2) 紫府同宫
    must = ["命宫主星同时含紫微、天府（紫府同守命宫）"]
    sat = must if ("紫微" in ming_main and "天府" in ming_main) else []
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正会左辅", "三方四正会右弼", "三方四正会天魁", "三方四正会天钺",
             "三方四正会文昌", "三方四正会文曲", "甲年生人（古注甲人享福）"]
    bhit = [c for c, ok in zip(bonus, ["左辅" in sf_all_set, "右弼" in sf_all_set,
                                        "天魁" in sf_all_set, "天钺" in sf_all_set,
                                        "文昌" in sf_all_set, "文曲" in sf_all_set,
                                        year_stem == "甲"]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut):
        warn.append("三方四正见煞/空劫/化忌，古称「无杀凑」方纯；须同报减格警示，不作纯吉断")
    patterns.append(mk("紫府同宫", "B",
                       "《紫微斗数全书》卷二〈斗数骨髓赋〉「紫府同宫终身福厚」及批注（L2 转录）",
                       must, bonus, ["三方四正见四煞、空劫、化忌冲破（减格警示）"],
                       "成格" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "紫府同宫只可能落寅、申二宫"))

    # 3) 府相朝垣
    must = ["天府、天相均在三方四正会照命宫", "天府、天相不同守命宫（朝垣）"]
    ok1 = "天府" in sf_all_set and "天相" in sf_all_set
    ok2 = "天府" not in ming_main and "天相" not in ming_main
    sat = [c for c, ok in zip(must, [ok1, ok2]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正会吉星（辅弼/昌曲/魁钺/禄存）", "甲年生人（古注甲生人无杀依此断）"]
    bhit = [c for c, ok in zip(bonus, [bool(sf_has_ji), year_stem == "甲"]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut):
        warn.append("三方四正见四煞/空劫/化忌冲破；古以无四煞诸恶冲破为准，须同报减格")
    patterns.append(mk("府相朝垣", "B",
                       "《紫微斗数全书》卷二〈斗数骨髓赋〉「府相同来会命宫全家食禄」「府相朝垣千锺食禄」及批注（L2 转录）",
                       must, bonus, ["三方四正见四煞、空劫、化忌冲破（减格警示）"],
                       "成格" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "以命宫三方四正会齐府相且不同守命宫为条件"))

    # 4) 杀破狼（后世通行名；古籍只合咏，无命名格局成立条款 → L3）
    must = ["命宫主星含七杀/破军/贪狼之一", "三方四正会齐七杀、破军、贪狼"]
    s12 = {"七杀", "破军", "贪狼"}
    ok1 = bool(set(ming_main) & s12)
    ok2 = s12 <= sf_mains
    sat = [c for c, ok in zip(must, [ok1, ok2]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["杀破狼三主星不落陷/不", "三方四正会吉星（辅弼/昌曲/魁钺/禄存）"]
    trio_ok = True
    for p in sf_palaces:
        for s in p.get("主星", []):
            if s["星"] in s12 and s.get("brightness") in ("陷", "不"):
                trio_ok = False
    bhit = [c for c, ok in zip(bonus, [trio_ok, bool(sf_has_ji)]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut or not trio_ok):
        warn.append("三方四正见煞/空劫/化忌或主星落陷，格局减色；古句仅言「入庙英雄不可当」，不作必成断")
    patterns.append(mk("杀破狼", "L3 现代说",
                       "《紫微斗数全书》卷二〈斗数骨髓赋〉「七杀破军宜出外」、卷三〈破军入男命吉凶诀〉「破军七杀与贪狼，入庙英雄不可当」（L2 转录，仅合咏）；杀破狼格局成立/破格条件为后世通行说（L3）",
                       must, bonus, ["三方四正见四煞、空劫、化忌或杀破狼落陷（减格警示）"],
                       "成格（L3 现代说）" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "只作结构标记，不冒充 B 层经典格局条款"))

    # 5) 机月同梁
    must = ["三方四正会齐天机、太阴、天同、天梁四星"]
    s4 = {"天机", "太阴", "天同", "天梁"}
    sat = must if s4 <= sf_mains else []
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正会文昌或文曲", "三方四正会吉星（辅弼/魁钺/禄存）"]
    bhit = [c for c, ok in zip(bonus, ["文昌" in sf_all_set or "文曲" in sf_all_set,
                                        bool(sf_has_ji)]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut):
        warn.append("三方四正见煞/空劫/化忌：古注「加杀化忌下格」，须同报减格，不作绝对断")
    if formed and not bhit:
        warn.append("未见文昌/文曲及吉星会照：古注无吉无杀亦是平常人，格局平平")
    patterns.append(mk("机月同梁", "B",
                       "《紫微斗数全书》卷二〈斗数骨髓赋〉「机月同梁作吏人」及批注「此四星必身命三合会全方准」「务必三合遇文曲或文昌，方主刀笔功名」（L2 转录）",
                       must, bonus, ["三方四正见四煞、空劫、化忌（减格）；无吉无杀平常"],
                       "成格" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "本脚本只判命宫三方四正会全；身宫会齐说未纳入"))

    # 6) 石中隐玉
    must = ["命宫在子或午", "巨门守命（命宫主星仅巨门）"]
    ok1 = ming_branch in ("子", "午")
    ok2 = ming_main == ["巨门"]
    sat = [c for c, ok in zip(must, [ok1, ok2]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正见化科", "三方四正见化禄", "三方四正会吉星（辅弼/昌曲/魁钺/禄存）"]
    has_ke = any(s.get("mutagen") == "科" for p in sf_palaces for k in ("主星", "辅星") for s in p.get(k, []))
    has_lu = any(s.get("mutagen") == "禄" for p in sf_palaces for k in ("主星", "辅星") for s in p.get(k, []))
    bhit = [c for c, ok in zip(bonus, [has_ke, has_lu, bool(sf_has_ji)]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut):
        warn.append("三方四正见羊陀火铃/空劫/化忌，古诀列为破格；断语须去宿命化，只提示阻力与风险")
    patterns.append(mk("石中隐玉", "B",
                       "《紫微斗数全书》卷三〈论石中隐玉格〉「命在子午逢巨门是也」「巨门子午二宫逢，身命逢之必贵荣，更得三方科禄照」（L2 转录）；〈斗数骨髓赋〉「子午巨门石中隐玉」",
                       must, bonus, ["三方四正见羊陀火铃、空劫、化忌（古称破格；去宿命化只作风险警示）"],
                       "成格" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫"] + sf_names, "须子午巨门守命；三方科禄为加分，非成立必须"))

    # 7) 明珠出海（按《全书》：未宫安命、太阳在卯、太阴在亥，三合来朝）
    mao_p, hai_p = by_branch.get("卯"), by_branch.get("亥")
    mao_has_sun = bool(mao_p and "太阳" in [s["星"] for s in mao_p.get("主星", [])])
    hai_has_moon = bool(hai_p and "太阴" in [s["星"] for s in hai_p.get("主星", [])])
    must = ["命宫在未", "命宫无主星（空宫）", "太阳在卯", "太阴在亥（卯亥三合来朝）"]
    sat = [c for c, ok in zip(must, [ming_branch == "未", len(ming_main) == 0,
                                      mao_has_sun, hai_has_moon]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正会吉星（辅弼/昌曲/魁钺/禄存）", "三方四正见化科/化禄"]
    bhit = [c for c, ok in zip(bonus, [bool(sf_has_ji), has_ke or has_lu]) if ok]
    formed = not unmet
    warn = []
    if formed and (sf_has_sha or sf_has_kj or sf_has_ji_mut or "天刑" in sf_all_set):
        warn.append("三方四正见空劫/化忌/天刑/煞曜冲破；古称须无空劫忌刑诸恶煞方纯，须同报减格")
    patterns.append(mk("明珠出海", "B",
                       "《紫微斗数全书》卷三〈明珠出海格〉批注「未宫安命，日卯月亥来朝，为明珠出海」（L2 转录）；〈斗数骨髓赋〉「三合明珠生旺地，稳步蟾宫」",
                       must, bonus, ["三方四正见空劫、化忌、天刑、煞曜冲破（减格警示）"],
                       "成格" if formed else "未成格", formed, sat, unmet, bhit, warn,
                       ["命宫", "卯宫", "亥宫"] + sf_names,
                       "按《全书》太阳卯、太阴亥；参考项目作对宫丑日月，属差异项，未采用"))

    # 8) 羊陀夹忌
    left, right = _adjacent_branches(ming_branch)
    adj1, adj2 = by_branch.get(left), by_branch.get(right)
    adj_names = set(_palace_stars(adj1)) | set(_palace_stars(adj2))
    has_ji_ming = _palace_has_mutagen(ming, "忌")
    must = ["生年化忌落命宫", "擎羊、陀罗分居命宫前后邻宫（夹命）", "命宫坐禄存"]
    sat = [c for c, ok in zip(must, [has_ji_ming,
                                      "擎羊" in adj_names and "陀罗" in adj_names,
                                      "禄存" in ming_all]) if ok]
    unmet = [c for c in must if c not in sat]
    bonus = ["命宫三方四正会吉星（辅弼/昌曲/魁钺）", "有吉星同垣制化"]
    bhit = [c for c, ok in zip(bonus, [bool(sf_has_ji), bool(sf_has_ji)]) if ok]
    formed = not unmet
    warn = []
    if formed:
        warn.append("古称「羊陀夹忌为败局」，本脚本只作结构警示，不得单独断凶、断贫或定终局；须同报三方吉曜、生年禄权科与制化")
    elif has_ji_ming and "擎羊" in adj_names and "陀罗" in adj_names:
        warn.append("化忌在命且羊陀夹命，但命宫非禄存；是否构成变格待核对，不按本格断")
    patterns.append(mk("羊陀夹忌", "B",
                       "《紫微斗数全书》卷三〈论擎羊〉「羊陀夹忌为败局：假如安命在申宫，又逢忌星，羊在酉陀在未夹之」（L2 转录）",
                       must, bonus, ["此格本身为古书败局：不得单独断凶；须同报吉曜与制化（去宿命化）"],
                       "成格（古称败局，仅结构警示）" if formed else "未成格",
                       formed, sat, unmet, bhit, warn,
                       ["命宫", f"{left}宫（{adj1['宫名'] if adj1 else ''}）",
                        f"{right}宫（{adj2['宫名'] if adj2 else ''}）", "命宫三方四正"],
                       "核心三条件：命宫化忌＋羊陀邻夹＋命宫坐禄存；对宫忌冲不纳入本格"))

    # 9) 火铃夹命
    must = ["火星、铃星分居命宫前后邻宫（夹命）"]
    sat = must if ("火星" in adj_names and "铃星" in adj_names) else []
    unmet = [c for c in must if c not in sat]
    bonus = ["三方四正吉星多（辅弼/昌曲/魁钺/禄存）", "命宫不见生年化忌"]
    bhit = [c for c, ok in zip(bonus, [bool(sf_has_ji), not _palace_has_mutagen(ming, "忌")]) if ok]
    formed = not unmet
    warn = []
    if formed:
        warn.append("古称「火铃夹命为败局」「吉多尚可，惟夹忌」；须同报三方吉星与是否夹忌，不可仅凭此断凶")
        if _palace_has_mutagen(ming, "忌") or not sf_has_ji:
            warn.append("命宫夹忌或三方吉星少：按古注提示阻力加重，仍只作结构警示")
    patterns.append(mk("火铃夹命", "B",
                       "《紫微斗数全书》卷三〈论火星〉「火铃夹命为败局：如命安寅申，火星在丑，铃星在卯，吉多尚可，惟夹忌」（L2 转录）",
                       must, bonus, ["命宫坐化忌或三方少吉多煞（古注吉多尚可，惟夹忌）"],
                       "成格（古称败局，仅结构警示）" if formed else "未成格",
                       formed, sat, unmet, bhit, warn,
                       ["命宫", f"{left}宫（{adj1['宫名'] if adj1 else ''}）",
                        f"{right}宫（{adj2['宫名'] if adj2 else ''}）"],
                       "若贪狼守命见火铃夹，后世另有反吉说（L3 现代说），本脚本不据此改判"))

    checks = {
        "命宫三方四正宫位数=4": len(sf_branches) == 4,
        "九格局输出齐全": len(patterns) == 9,
        "每格均带证据层级与破格警示字段": all("证据层级" in p and "破格警示" in p for p in patterns),
        "L3格局不冒充B层": all(p["证据层级"] != "B" for p in patterns if p["格局名"] == "杀破狼"),
    }
    return {
        "口径声明": "三合派命宫三方四正格局；三方四正会齐才言格局，破格条件必须同报；飞星派四化不并入格局判定。L2 古籍原文条目记 B 层，现代通行条件记 L3 现代说；不作终局断言。",
        "判定": patterns,
        "未纳入首批（后续分批；不得据未实现项断语）": [
            "三奇嘉会", "双禄交流", "禄马交驰", "日照雷门", "月朗天门", "雄宿朝元",
            "财荫夹印", "刑囚夹印", "铃昌陀武", "阳梁昌禄", "贪火相逢", "巨日同宫",
            "文星暗拱", "紫府朝垣",
        ],
        "自检": checks,
    }


def ziwei_index(ju: int, day: int) -> int:
    """独立实现《紫微斗数全书》起紫微算法（含借数）。返回寅=0 的宫位索引。"""
    j = 0
    while (day + j) % ju != 0:
        j += 1
    q = (day + j) // ju
    idx = q - 1
    idx = idx + j if j % 2 == 0 else idx - j
    return idx % 12


def tianfu_index(zi: int) -> int:
    """天府宫位 ＝ (12 − 紫微索引) % 12（寅申轴对称）。"""
    return (12 - zi) % 12


def hour_to_time_index(hour: int, late_zi: str = "next_day") -> int:
    """时辰序号。iztro 约定：0=早子时(00:00-01:00) … 11=亥时(21:00-23:00)，12=晚子时(23:00-24:00)。"""
    if hour == 23:
        return 12 if late_zi == "next_day" else 0
    if hour == 0:
        return 0
    return (hour + 1) // 2


def star_dict(s):
    d = {"星": s.translate_name()}
    for attr in ("brightness", "mutagen", "type", "scope"):
        v = getattr(s, attr, None)
        if v:
            d[attr] = v
    return d


def lunar_day_of(y, m, d, ti):
    """用 lunar_python 独立取农历日（晚子时按次日）。"""
    from datetime import date, timedelta
    base = date(y, m, d)
    if ti == 12:
        base = base + timedelta(days=1)
    lu = Solar.fromYmd(base.year, base.month, base.day).getLunar()
    return lu.getDay(), lu.getYearInGanZhi(), lu.getMonthInGanZhi(), lu.getDayInGanZhi()


def build(y, m, d, hour, gender, late_zi="next_day", fix_leap=True,
          minute=0, lon=None, tz=8.0, use_tst=False, lunar=False, leap=False,
          ambiguous=None, city=None, liunian=None, liuyue=None, liuri=None,
          liushi=None, brightness="iztro", patterns=False):
    """返回完整紫微盘面 dict。缺时辰／性别一律抛 InputError，不取默认值。

    时间口径：默认标准时（钟表时间，仅还原 1986–1991 夏令时）；
    use_tst=True 时才改用真太阳时（须给经度）。紫微主流用标准时，八字主流用真太阳时。

    安星算法只有 iztro 通用版本（algorithm=default）一套；没有其他 algorithm 实现，
    因此不提供 algorithm 选项（传了会 TypeError，不会静默按默认算法排却声称用了别的算法）。

    v1.6 可选参数（默认值保持 v1.5 输出完全不变）：
      liunian/liuyue/liuri/liushi：运限四化、自化、来因宫、流年诸曜；传 liunian 才新增「运限」键。
      brightness：'iztro'（默认）或 'quanshu'；切 quanshu 时替换主星亮度并更新口径声明。
      patterns=True：新增「格局」键（首批九格局判定）。默认 False，不新增任何键。
    """
    import core_calendar as C
    C.validate_gender(gender)
    if late_zi not in ("next_day", "same_day"):
        raise C.InputError(f"late_zi 必须是 next_day 或 same_day，收到 {late_zi!r}")
    if brightness not in ("iztro", "quanshu"):
        raise C.InputError(f"brightness 必须是 iztro 或 quanshu，收到 {brightness!r}")
    flow_args = _normalize_flow_args(liunian, liuyue, liuri, liushi)
    lunar_in = (y, m, d) if lunar else None
    dt, detail = C.resolve_input_time(y, m, d, hour, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst, ambiguous=ambiguous,
                                      city=city)
    detail["性别"] = gender
    y, m, d, hour = dt.year, dt.month, dt.day, dt.hour
    ti = hour_to_time_index(hour, late_zi)
    # 农历输入时月份（含闰月）已由用户显式给定，不得再套闰月修正，否则会被二次处理：
    # 例：农历 2023 闰二月十六，套修正后会被当成三月十六（命宫酉→戌、五行局木三→水二）。
    iz_fix_leap = False if lunar else fix_leap
    a = astro.by_solar(f"{y}-{m}-{d}", ti, gender, iz_fix_leap, "zh-CN")

    palaces = []
    for p in a.palaces:
        palaces.append({
            "宫名": p.translate_name(),
            "天干": p.translate_heavenly_stem(),
            "地支": p.translate_earthly_branch(),
            "主星": [star_dict(s) for s in p.major_stars],
            "辅星": [star_dict(s) for s in p.minor_stars],
            "杂曜": [star_dict(s) for s in p.adjective_stars],
            "是否空宫": len(p.major_stars) == 0,
            "长生十二神": p.changsheng12,
            "博士十二神": p.boshi12,
            "将前十二神": p.jiangqian12,
            "岁前十二神": p.suiqian12,
            "大限": ({"起止": list(p.decadal.range),
                      "干支": _ZH["heavenlyStem"].get(p.decadal.heavenly_stem, p.decadal.heavenly_stem)
                            + _ZH["earthlyBranch"].get(p.decadal.earthly_branch, p.decadal.earthly_branch)}
                     if p.decadal else None),
            "小限": list(p.ages) if p.ages else [],
        })

    # v1.6：切 quanshu 亮度表时替换主星亮度（默认 iztro 不做任何改动）
    if brightness == "quanshu":
        for p in palaces:
            col = YIN0.index(p["地支"])
            for s in p["主星"]:
                nm = s.get("星")
                if nm in BRIGHTNESS_QUANSHU and BRIGHTNESS_QUANSHU[nm][col]:
                    s["brightness"] = BRIGHTNESS_QUANSHU[nm][col]

    # 出生农历年（用于大限虚岁；晚子时 next_day 与 lunar_day_of 一致按次日）
    from datetime import date, timedelta
    _bb = date(y, m, d) + (timedelta(days=1) if ti == 12 else timedelta(0))
    birth_lunar_year = Solar.fromYmd(_bb.year, _bb.month, _bb.day).getLunar().getYear()

    soul = a.get_soul_palace()
    body = a.get_body_palace()

    ju_map = {"水二局": 2, "木三局": 3, "金四局": 4, "土五局": 5, "火六局": 6}
    ju_name = a.five_elements_class
    ju = ju_map.get(ju_name)
    lday, lyear_gz, lmonth_gz, lday_gz = lunar_day_of(y, m, d, ti)

    out = {
        "口径声明": {
            "安星算法": "iztro 通用版本（algorithm=default，唯一实现；本脚本不提供其他 algorithm 选项）",
            "历法": ("农历输入（月份已显式给定%s），内部不再套用闰月修正，避免二次处理"
                    % ("，含闰月" if leap else "")) if lunar else
                    ("公历输入，内部换算农历；闰月处理：fix_leap=%s"
                     "（闰月前十五日归本月、后十五日归下月）" % fix_leap),
            "晚子时": "23:00-24:00 记为晚子时（时序 12，按次日农历日安紫微）" if late_zi == "next_day"
                      else "23:00-24:00 记为当日子时（时序 0，按当日农历日安紫微）",
            "时间校正": ("真太阳时＋夏令时还原（--tst）" if use_tst
                        else "标准时（钟表时间），仅还原 1986–1991 夏令时；紫微主流用标准时，"
                             "需真太阳时请加 --tst 并给 --lon/--city"),
            "四化": "生年四化采用通行的十干四化表（庚干四化存在流派争议，见 references/ziwei.md）",
            "亮度": ("庙旺得利平不陷，来自 iztro 内置亮度表；本脚本另内置副本做一致性自检"
                    if brightness == "iztro" else
                    "庙旺得利平不陷，来自《紫微斗数全书》卷三详文重构的 quanshu 表"
                    "（L2 转录，少数格有异文；默认仍为 iztro）"),
            "起紫微": "本脚本独立实现《全书》借数算法，与 iztro 结果交叉校验",
        },
        "输入与校正": detail,
        "输入": {"公历": f"{y}-{m}-{d}", "时辰序号": ti, "性别": gender},
        "农历": a.lunar_date,
        "农历日": lday,
        "年干支": lyear_gz,
        "五行局": ju_name,
        "命宫": {"地支": soul.translate_earthly_branch(), "宫名": soul.translate_name()},
        "身宫": {"地支": body.translate_earthly_branch(), "宫名": body.translate_name()},
        "命主": zh_star(a.soul),
        "身主": zh_star(a.body),
        "生肖": a.zodiac,
        "十二宫": palaces,
        "自检": {},
    }

    # ---------------- 自检
    checks = {}
    star_pos = {}
    for p in a.palaces:
        for s in p.major_stars:
            star_pos[s.translate_name()] = p.translate_earthly_branch()

    # 1) 紫微定位交叉校验（独立算法 vs iztro）
    zw_detail = {"局": ju_name, "农历日": lday}
    if ju and "紫微" in star_pos:
        exp = YIN0[ziwei_index(ju, lday)]
        zw_detail["独立算法"] = exp
        zw_detail["iztro"] = star_pos["紫微"]
        checks["紫微定位一致"] = (exp == star_pos["紫微"])
    else:
        checks["紫微定位一致"] = False

    # 2) 紫府镜像
    if "紫微" in star_pos and "天府" in star_pos:
        checks["紫府镜像"] = MIRROR[star_pos["紫微"]] == star_pos["天府"]
    else:
        checks["紫府镜像"] = False

    # 3) 星系间隔
    zi = star_pos.get("紫微")
    tf = star_pos.get("天府")
    ok_series = True
    if zi:
        for name, off in ZIWEI_SERIES.items():
            if name in star_pos:
                exp = BRANCHES[(BRANCHES.index(zi) + off) % 12]
                if star_pos[name] != exp:
                    ok_series = False
    if tf:
        for name, off in TIANFU_SERIES.items():
            if name in star_pos:
                exp = BRANCHES[(BRANCHES.index(tf) + off) % 12]
                if star_pos[name] != exp:
                    ok_series = False
    checks["星系间隔"] = ok_series

    # 4) 命宫／身宫公式校验（命宫＝生月宫逆数至生时，身宫＝顺数至生时）
    #    ⇒ 身宫 − 命宫 ≡ 2 × 时辰序 (mod 12)；子时与晚子时命身同宫
    s_b = BRANCHES.index(soul.translate_earthly_branch())
    b_b = BRANCHES.index(body.translate_earthly_branch())
    checks["命身间隔=2×时辰序"] = ((b_b - s_b) % 12) == ((2 * ti) % 12)
    ming_shen = {"命宫地支": soul.translate_earthly_branch(),
                 "身宫地支": body.translate_earthly_branch(),
                 "是否同宫": s_b == b_b}

    # 5) 亮度表一致性（默认 iztro；切 quanshu 时校验输出与 quanshu 表一致）
    ok_bright = True
    btable = BRIGHTNESS if brightness == "iztro" else BRIGHTNESS_QUANSHU
    for p in palaces:
        col = YIN0.index(p["地支"])
        for s in p["主星"]:
            nm = s["星"]
            if nm in btable:
                if btable[nm][col] != s.get("brightness"):
                    ok_bright = False
    checks["亮度表一致"] = ok_bright

    # 6) 农历输入不得被闰月修正二次处理（与 fix_leap=False 的盘面逐项比对）
    if lunar_in is not None:
        a_no_fix = astro.by_solar(f"{y}-{m}-{d}", ti, gender, False, "zh-CN")
        checks["农历输入未套用闰月修正"] = (
            a.five_elements_class == a_no_fix.five_elements_class
            and a.get_soul_palace().translate_earthly_branch()
            == a_no_fix.get_soul_palace().translate_earthly_branch())

    out["紫微定位"] = zw_detail
    out["命身关系"] = ming_shen
    out["自检"] = checks
    if brightness == "quanshu":
        out["亮度版本"] = "quanshu"
    if flow_args is not None:
        out["运限"] = liunian_analysis(out, liunian, liuyue, liuri, liushi,
                                       birth_lunar_year=birth_lunar_year)
    if patterns:
        out["格局"] = judge_patterns(out)
    return out


if __name__ == "__main__":
    import sys
    import core_calendar as C
    import core_io

    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="公历日期 YYYY-MM-DD（用 --lunar 时为农历）")
    ap.add_argument("--hour", type=int, help="出生钟点（0-23，必填）")
    ap.add_argument("--minute", type=int, default=0)
    ap.add_argument("--gender", choices=["男", "女"], help="性别（必填）")
    ap.add_argument("pos", nargs="*", help="可选位置参数：年 月 日 时 性别")
    ap.add_argument("--late-zi", choices=["next_day", "same_day"], default="next_day")
    ap.add_argument("--no-fix-leap", action="store_true",
                    help="关闭闰月修正（默认开启：闰月前十五日归本月、后十五日归下月）")
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--city", type=str, default=None)
    ap.add_argument("--tz", type=float, default=8.0)
    ap.add_argument("--tst", action="store_true",
                    help="改用真太阳时（须同时给 --lon 或 --city）；默认用标准时")
    ap.add_argument("--lunar", action="store_true", help="输入为农历日期")
    ap.add_argument("--leap", action="store_true", help="农历闰月（须配合 --lunar）")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None)
    ap.add_argument("--liunian", type=int, default=None,
                    help="流年年份（公历，立春换年）；不传则输出与 v1.5 完全一致")
    ap.add_argument("--liuyue", type=int, default=None, help="流月（1–12 农历月；须配合 --liunian）")
    ap.add_argument("--liuri", type=int, default=None, help="流日（1–30 农历日；须配合 --liuyue）")
    ap.add_argument("--liushi", type=str, default=None,
                    help="流时（0–23 整数或十二地支字；须配合 --liuri）")
    ap.add_argument("--brightness", choices=["iztro", "quanshu"], default="iztro",
                    help="主星亮度表版本：iztro（默认）或 quanshu（L2 重构表）")
    ap.add_argument("--geju", "--patterns", dest="patterns", action="store_true",
                    help="输出首批核心格局判定（默认不输出，保持旧输出不变）")
    a = ap.parse_args()

    if a.date and a.pos:
        ap.error(f"--date 与位置参数不能同时给（收到位置参数 {a.pos}）")
    if a.date:
        try:
            parts = a.date.replace("/", "-").split("-")
            if len(parts) != 3:
                raise ValueError
            y, m, d = (int(x) for x in parts)
        except ValueError:
            ap.error("--date 格式应为 YYYY-MM-DD（三个整数，用 - 或 / 分隔）")
        hour = a.hour
        gender = a.gender
    else:
        if len(a.pos) != 5:
            ap.error(f"位置参数恰好需要 5 个：年 月 日 时 性别；收到 {len(a.pos)} 个：{a.pos}。"
                     f"或改用 --date / --hour / --gender")
        try:
            y, m, d, hour = (int(x) for x in a.pos[:4])
        except ValueError:
            ap.error(f"位置参数前 4 项必须是整数（年 月 日 时），收到 {a.pos[:4]}")
        gender = a.pos[4]
    if hour is None:
        ap.error("缺出生时辰：命宫／身宫依赖时辰，必须提供 --hour（或位置参数第 4 项）")
    if gender is None:
        ap.error("缺性别：大限／小限依赖性别，必须提供 --gender（或位置参数第 5 项）")

    try:
        out = build(y, m, d, hour, gender, a.late_zi, not a.no_fix_leap,
                    minute=a.minute, lon=a.lon, tz=a.tz, use_tst=a.tst,
                    lunar=a.lunar, leap=a.leap, ambiguous=a.dst_ambiguous, city=a.city,
                    liunian=a.liunian, liuyue=a.liuyue, liuri=a.liuri, liushi=a.liushi,
                    brightness=a.brightness, patterns=a.patterns)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
