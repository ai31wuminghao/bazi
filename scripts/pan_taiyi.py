# -*- coding: utf-8 -*-
"""
太乙神数（岁计）确定性排局。
算法依《景祐太乙福应经》卷一「推太乙积年／四计总法／岁计太乙行宫／天目／计神／八门」，
积年依《太乙统宗宝鉴》（乾隆九年甲子积 10155661）。两家积年差一筭，参数可选。
用法：python pan_taiyi.py 2026 [--ji 10153917]
"""
from __future__ import annotations

import argparse
import json

import core_calendar as C
import core_ganzhi as G

# 太乙九宫：乾1 离2 艮3 震4 中5 兑6 坤7 坎8 巽9
GONG_NAME = {1: "乾一", 2: "离二", 3: "艮三", 4: "震四", 5: "中五",
             6: "兑六", 7: "坤七", 8: "坎八", 9: "巽九"}
# 十六神顺行序
SHEN16 = ["子", "丑", "艮", "寅", "卯", "辰", "巽", "巳", "午", "未", "坤", "申", "酉", "戌", "乾", "亥"]
SHEN16_NAME = {"子": "地主", "丑": "阳德", "艮": "和德", "寅": "吕申", "卯": "高丛",
               "辰": "太阳", "巽": "大炅", "巳": "大神", "午": "大威", "未": "天道",
               "坤": "大武", "申": "武德", "酉": "太簇", "戌": "阴主", "乾": "阴德", "亥": "大义"}
# 八正宫（子午卯酉乾坤艮巽）→ 太乙宫数
ZHENGGONG = {"子": 8, "午": 2, "卯": 4, "酉": 6, "乾": 1, "坤": 7, "艮": 3, "巽": 9}
ZHENGGONG_ORDER = ["子", "艮", "卯", "巽", "午", "坤", "酉", "乾"]  # 十六神顺行序中的八正宫
JIANGONG = {"寅", "申", "巳", "亥", "辰", "戌", "丑", "未"}
# 八门（命起开门顺行）
BAMEN = ["开门", "休门", "生门", "伤门", "杜门", "景门", "死门", "惊门"]
BAMEN_GONG = {"开门": "乾一", "休门": "坎八", "生门": "艮三", "伤门": "震四",
              "杜门": "巽九", "景门": "离二", "死门": "坤七", "惊门": "兑六"}
BAMEN_JX = {"开门": "大吉", "休门": "大吉", "生门": "大吉", "景门": "小吉",
            "惊门": "小凶", "死门": "大凶", "伤门": "大凶", "杜门": "大凶"}
# 天目十八位（阳遁起武德申，乾、坤重留；阴遁起吕申寅，艮、巽重留）
TIANMU_YANG = ["申", "酉", "戌", "乾", "乾", "亥", "子", "丑", "艮",
               "寅", "卯", "辰", "巽", "巳", "午", "未", "坤", "坤"]
TIANMU_YIN = ["寅", "卯", "辰", "巽", "巽", "巳", "午", "未", "坤",
              "申", "酉", "戌", "乾", "亥", "子", "丑", "艮", "艮"]
YUAN_NAME = ["甲子元", "丙子元", "戊子元", "庚子元", "壬子元"]
JI_NAME = ["上元甲子第一纪", "中元甲子第二纪", "下元甲子第三纪",
           "上元甲子第四纪", "中元甲子第五纪", "下元甲子第六纪"]
GONG_SHEN = {1: "乾", 2: "午", 3: "艮", 4: "卯", 6: "酉", 7: "坤", 8: "子", 9: "巽"}
GONG_YANG = {8, 3, 4, 9}   # 太乙在八、三、四、九宫为阳
GONG12 = ["一宫", "二宫", "三宫", "四宫", "五宫", "六宫", "七宫", "八宫", "九宫",
          "绛宫", "明堂", "玉堂"]


def jinian(year: int, base: int = 10153917) -> int:
    """太乙积年（演纪上元甲子为第 1 筭）。base=10153917 依《太乙统宗宝鉴》。"""
    return year + base


def taiyi_palace(ruju: int, yang: bool = True) -> tuple[int, int]:
    """岁计太乙行宫：入局数 ÷ 小周 24，3 年一宫，起一宫顺行八宫（不入中五）。"""
    r = ((ruju - 1) % 24) + 1
    idx = (r - 1) // 3            # 0..7
    years_in = (r - 1) % 3 + 1
    seq = [1, 2, 3, 4, 6, 7, 8, 9] if yang else [9, 8, 7, 6, 4, 3, 2, 1]
    return seq[idx], years_in


def tianmu(ruju: int, yang: bool = True) -> str:
    seq = TIANMU_YANG if yang else TIANMU_YIN
    return seq[((ruju - 1) % 18)]


def jishen(ruju: int) -> str:
    """《景祐太乙福应经》法：命起寅，逆行十二辰。"""
    start = G.ZHI.index("寅")
    return G.ZHI[(start - (ruju - 1)) % 12]


def kemu(ji: str, tianmu_pos: str) -> str:
    """客目（始击将）：计神加和德（艮），看天目所临之地盘宫位。"""
    shift = SHEN16.index(ji) - SHEN16.index("艮")
    return SHEN16[(SHEN16.index(tianmu_pos) - shift) % 16]


def zhuke_suan(mu: str, taiyi_gong: int) -> dict:
    """主/客算：天目在正宫以宫数起算，在间神起一；顺行，间神不用，数至太乙前一宫止。
    《钦定古今图书集成》例：太乙在一宫、天目在申（间神）→ 1+6=7；辛丑年天目阳德→ 32。"""
    taiyi_shen = GONG_SHEN[taiyi_gong]
    taiyi_pos = SHEN16.index(taiyi_shen)
    target = ZHENGGONG_ORDER[(ZHENGGONG_ORDER.index(taiyi_shen) - 1) % 8]
    base = ZHENGGONG.get(mu, 1)
    total = base
    anomaly = False
    if mu == taiyi_shen:
        anomaly = True          # 二目临太乙宫，只算本宫便住
    else:
        k = SHEN16.index(mu)
        guard = 0
        while SHEN16[k] != target and guard < 20:
            k = (k + 1) % 16
            guard += 1
            if SHEN16[k] == taiyi_shen:
                anomaly = True   # 顺行途中越过太乙宫，不取
                break
            if SHEN16[k] in ZHENGGONG:
                total += ZHENGGONG[SHEN16[k]]
        if anomaly:
            total = base
    dajiang = total % 10 if total % 10 != 0 else total % 9
    canjiang = dajiang * 3
    canjiang = canjiang % 10 if canjiang % 10 != 0 else canjiang % 9
    return {"起算": base, "算": total,
            "大将宫": dajiang, "大将宫名": GONG_NAME.get(dajiang, "中五"),
            "参将宫": canjiang, "参将宫名": GONG_NAME.get(canjiang, "中五"),
            "是否杜塞(五算)": dajiang == 5,
            "算至": target, "二目临太乙宫": anomaly}


def bamen_zhishi(ji: int) -> dict:
    r = ji % 240
    idx = r // 30
    return {"直使门": BAMEN[idx], "所在宫": BAMEN_GONG[BAMEN[idx]],
            "吉凶": BAMEN_JX[BAMEN[idx]], "入直门年数": r % 30 + 1}


def _yinyang_he(gong: int, tm: str, zhu_suan: int, ke_suan: int) -> dict:
    """《武经总要》：太乙在八三四九宫为阳、二七六一宫为阴；天目在正宫为阳、间神为阴。
    俱阳则算得偶为和，俱阴则算得奇为和。"""
    ty_yang = gong in GONG_YANG
    tm_yang = tm in ZHENGGONG
    res = {"太乙": "阳" if ty_yang else "阴", "天目": "阳" if tm_yang else "阴"}
    if ty_yang and tm_yang:
        res["主算和"] = zhu_suan % 2 == 0
        res["客算和"] = ke_suan % 2 == 0
    elif (not ty_yang) and (not tm_yang):
        res["主算和"] = zhu_suan % 2 == 1
        res["客算和"] = ke_suan % 2 == 1
    else:
        res["主算和"] = None
        res["客算和"] = None
    return res


def build(year: int, base: int = 10153917, yang: bool = True) -> dict:
    if isinstance(year, bool) or not isinstance(year, int) or not 1 <= year <= 9999:
        raise C.InputError(f"年份须为 1–9999 的整数，收到 {year!r}")
    if isinstance(base, bool) or not isinstance(base, int) or base <= 0:
        raise C.InputError(f"积年基数须为正整数，收到 {base!r}")
    ji = jinian(year, base)
    zhouji_yu = ji % 360
    if zhouji_yu == 0:
        zhouji_yu = 360
    ji_num_1 = (zhouji_yu - 1) // 60 + 1
    ru_ji_years = (zhouji_yu - 1) % 60 + 1
    yuan_num_1 = (zhouji_yu - 1) // 72 + 1
    ruju_1 = (zhouji_yu - 1) % 72 + 1

    gong, years_in = taiyi_palace(ruju_1, yang)
    tm = tianmu(ruju_1, yang)
    js = jishen(ruju_1)
    km = kemu(js, tm)
    zhu = zhuke_suan(tm, gong)
    ke = zhuke_suan(km, gong)
    tai_sui = G.jiazi_at(ji - 1)

    return {
        "口径声明": {
            "积年": f"演纪上元甲子为第 1 筭；本例 base={base}，即公元年+{base}（《太乙统宗宝鉴》乾隆九年甲子积 10155661）",
            "积年分歧": "《景祐太乙福应经》系较《统宗》少一筭；改用 base=10153916 可切换",
            "阴阳遁": "岁计（月计、日计同）用阳遁，起一宫顺行八宫，不入中五；时计冬至后阳遁、夏至后阴遁",
            "太乙行宫": "入局数 ÷ 小周法 24，3 年一宫",
            "天目": "入局数 ÷ 周法 18；阳遁起武德（申）顺行十六神，乾、坤重留；阴遁起吕申（寅），艮、巽重留",
            "计神": "入局数 ÷ 计周法 12，命起寅逆行十二辰（《景祐太乙福应经》）；另有阳遁起寅顺行、阴遁起申顺行说",
            "客目": "计神加和德（艮），看天目所临之辰",
            "主客算": "天目在八正宫以宫数起算，在八间神起一；顺行，间神不用，数至太乙前一宫止；弃十取个位，整十以 9 除取余",
            "参将": "大将宫数 ×3，弃十取个位，整十以 9 除取余",
            "八门值使": "积年 ÷ 240，余 ÷ 30 得直门数，命起开门顺行",
            "未实现": "月计、日计、时计需积月／积日（含冬至日盈差校正），各家起法不一，本脚本不出",
        },
        "年份": year,
        "太乙积年": ji,
        "太岁": tai_sui,
        "五元六纪": {
            "周纪余": zhouji_yu,
            "元": YUAN_NAME[(yuan_num_1 - 1) % 5], "入元年数": ruju_1,
            "纪": JI_NAME[(ji_num_1 - 1) % 6], "入纪年数": ru_ji_years,
        },
        "太乙": {"宫": GONG_NAME[gong], "宫数": gong, "入宫年数": years_in,
                "阴阳遁": "阳遁" if yang else "阴遁"},
        "天目": {"位置": tm, "名称": SHEN16_NAME[tm],
                "类型": "八正宫" if tm in ZHENGGONG else "八间神"},
        "计神": {"位置": js},
        "客目(始击将)": {"位置": km, "名称": SHEN16_NAME[km]},
        "主算": zhu,
        "客算": ke,
        "八门值使": bamen_zhishi(ji),
        "格局": {
            "关(主客大将同宫)": zhu["大将宫"] == ke["大将宫"],
            "囚(大将与太乙同宫)": zhu["大将宫"] == gong or ke["大将宫"] == gong,
            "掩(客目与太乙同宫)": km == GONG_SHEN[gong],
            "格(主大将与太乙对宫)": GONG_SHEN.get(zhu["大将宫"]) is not None and
                (SHEN16.index(GONG_SHEN[zhu["大将宫"]]) - SHEN16.index(GONG_SHEN[gong])) % 16 == 8,
            "对(天目冲太乙宫)": (SHEN16.index(tm) - SHEN16.index(GONG_SHEN[gong])) % 16 == 8,
            "杜塞(算得五)": zhu["是否杜塞(五算)"] or ke["是否杜塞(五算)"],
            "阴阳和": _yinyang_he(gong, tm, zhu["算"], ke["算"]),
        },
        "自检": {
            "太岁干支与公元年干支一致": tai_sui == G.jiazi_at((year - 4) % 60),
            "入局数在1–72内": 1 <= ruju_1 <= 72,
            "入纪年数在1–60内": 1 <= ru_ji_years <= 60,
            "太乙宫数在1–8内（不入中五）": 1 <= gong <= 8 and gong != 5,
            "主客算为正整数": isinstance(zhu["算"], int) and zhu["算"] > 0
                          and isinstance(ke["算"], int) and ke["算"] > 0,
        },
    }


def selftest() -> dict:
    """《钦定古今图书集成》实例：第二丙子元辛丑年（入局数 26）
    太乙在一宫、天目阳德（丑）、计神丑、客目和德（艮）、主算 32→主大将二宫、客算 31→客大将一宫。"""
    ruju = 26
    gong, _ = taiyi_palace(ruju, True)
    tm = tianmu(ruju, True)
    js = jishen(ruju)
    km = kemu(js, tm)
    zhu = zhuke_suan(tm, gong)
    ke = zhuke_suan(km, gong)
    checks = {
        "太乙在一宫": gong == 1,
        "天目阳德（丑）": tm == "丑",
        "计神丑": js == "丑",
        "客目和德（艮）": km == "艮",
        "主算32→主大将二宫": zhu["算"] == 32 and zhu["大将宫"] == 2,
        "客算31→客大将一宫": ke["算"] == 31 and ke["大将宫"] == 1,
    }
    ok = all(checks.values())
    return {"古例": "丙子元辛丑年（入局 26）", "太乙宫": GONG_NAME[gong], "天目": tm,
            "计神": js, "客目": km, "主算": zhu["算"], "主大将宫": zhu["大将宫"],
            "客算": ke["算"], "客大将宫": ke["大将宫"], "与古例一致": ok,
            "自检": checks}


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("year", type=int, nargs="?")
    ap.add_argument("--base", type=int, default=10153917)
    ap.add_argument("--yin", action="store_true", help="按阴遁排（岁计一般用阳遁）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest and a.year is not None:
        ap.error("--selftest 与年份不能同时给：自检只跑古例，不排该年")
    if not a.selftest and a.year is None:
        ap.error("缺年份：须给公元年份（如 2026），或用 --selftest 跑古例自检")
    if a.selftest and (a.yin or a.base != 10153917):
        ap.error("--selftest 不接受 --yin／--base（古例固定为阳遁、默认积年基数）")

    try:
        out = selftest() if a.selftest else build(a.year, a.base, not a.yin)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
