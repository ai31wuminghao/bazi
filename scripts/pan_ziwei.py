# -*- coding: utf-8 -*-
"""
紫微斗数排盘（确定性计算层）。
底层：iztro-py（纯 Python 实现，对齐 iztro 通用安星算法）。
本脚本额外内置一套**独立**的起紫微算法，与 iztro 结果交叉校验。

用法：
  python pan_ziwei.py 2000 8 16 6 男 [--late-zi next_day|same_day] [--fix-leap]
  python pan_ziwei.py --date 1990-01-01 --hour 12 --gender 男

输出 JSON 盘面 + 自检（紫微定位交叉校验、紫府镜像、星系间隔、命身对称、亮度表一致性）。
"""
from __future__ import annotations

import argparse
import json

from iztro_py import astro
from iztro_py.i18n.locales.zh_CN import translations as _ZH
from lunar_python import Solar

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


def build(y, m, d, hour, gender, late_zi="next_day", fix_leap=True, algorithm="default"):
    ti = hour_to_time_index(hour, late_zi)
    a = astro.by_solar(f"{y}-{m}-{d}", ti, gender, fix_leap, "zh-CN")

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

    soul = a.get_soul_palace()
    body = a.get_body_palace()

    ju_map = {"水二局": 2, "木三局": 3, "金四局": 4, "土五局": 5, "火六局": 6}
    ju_name = a.five_elements_class
    ju = ju_map.get(ju_name)
    lday, lyear_gz, lmonth_gz, lday_gz = lunar_day_of(y, m, d, ti)

    out = {
        "口径声明": {
            "安星算法": "iztro 通用版本（algorithm=default）" if algorithm == "default" else algorithm,
            "历法": "公历输入，内部换算农历；闰月处理：fix_leap=%s（闰月前十五日归本月、后十五日归下月）" % fix_leap,
            "晚子时": "23:00-24:00 记为晚子时（时序 12，按次日农历日安紫微）" if late_zi == "next_day"
                      else "23:00-24:00 记为次日子时（时序 0）",
            "四化": "生年四化采用通行的十干四化表（庚干四化存在流派争议，见 references/ziwei.md）",
            "亮度": "庙旺得利平不陷，来自 iztro 内置亮度表；本脚本另内置副本做一致性自检",
            "起紫微": "本脚本独立实现《全书》借数算法，与 iztro 结果交叉校验",
        },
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
    if ju and "紫微" in star_pos:
        exp = YIN0[ziwei_index(ju, lday)]
        checks["紫微定位(独立算法)"] = exp
        checks["紫微定位(iztro)"] = star_pos["紫微"]
        checks["紫微定位一致"] = (exp == star_pos["紫微"])
    else:
        checks["紫微定位一致"] = None

    # 2) 紫府镜像
    if "紫微" in star_pos and "天府" in star_pos:
        checks["紫府镜像"] = MIRROR[star_pos["紫微"]] == star_pos["天府"]
    else:
        checks["紫府镜像"] = None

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

    # 4) 命身对称（以生月宫为轴：命宫与身宫地支之和恒为 寅+卯 起点对称）
    #    命宫 = 生月宫逆数至生时；身宫 = 生月宫顺数至生时 → 二者相对生月宫对称
    s_b = BRANCHES.index(soul.translate_earthly_branch())
    b_b = BRANCHES.index(body.translate_earthly_branch())
    checks["命身同宫或对称"] = ((s_b + b_b) % 2 == 0)  # 地支序号奇偶互补即为对称
    checks["命身同宫"] = (s_b == b_b)

    # 5) 亮度表一致性
    ok_bright = True
    for p in a.palaces:
        zhi = p.translate_earthly_branch()
        col = YIN0.index(zhi)
        for s in p.major_stars:
            nm = s.translate_name()
            if nm in BRIGHTNESS:
                if BRIGHTNESS[nm][col] != getattr(s, "brightness", None):
                    ok_bright = False
    checks["亮度表一致"] = ok_bright

    out["自检"] = checks
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="公历日期 YYYY-MM-DD")
    ap.add_argument("--hour", type=int, help="出生钟点（0-23）")
    ap.add_argument("--gender", choices=["男", "女"], help="性别")
    ap.add_argument("pos", nargs="*", help="可选位置参数：年 月 日 时 性别")
    ap.add_argument("--late-zi", choices=["next_day", "same_day"], default="next_day")
    ap.add_argument("--fix-leap", action="store_true", default=True)
    a = ap.parse_args()

    if a.date:
        y, m, d = [int(x) for x in a.date.replace("/", "-").split("-")]
        hour = a.hour if a.hour is not None else 12
        gender = a.gender or "男"
    else:
        if len(a.pos) < 5:
            ap.error("需提供 --date/--hour/--gender，或位置参数：年 月 日 时 性别")
        y, m, d, hour = int(a.pos[0]), int(a.pos[1]), int(a.pos[2]), int(a.pos[3])
        gender = a.pos[4]

    print(json.dumps(build(y, m, d, hour, gender, a.late_zi, a.fix_leap),
                     ensure_ascii=False, indent=2, default=str))
