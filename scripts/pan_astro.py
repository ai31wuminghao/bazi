# -*- coding: utf-8 -*-
"""
古典占星确定性排盘（Swiss Ephemeris 2.10，回归黄道）。
本命盘：行星、黄道位置、逆行、宫位（Placidus／Whole Sign／Equal／Porphyry）、
本质尊贵（庙／旺／三分／面相）与落陷、昼夜（sect）、福点、相位。
用法：
  python pan_astro.py 1990 1 1 12 --minute 0 --tz 8 --lon 104.07 --lat 30.67 --hsys P
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta

import swisseph as swe

import core_calendar as C

SIGNS = ["白羊", "金牛", "双子", "巨蟹", "狮子", "处女",
         "天秤", "天蝎", "射手", "摩羯", "水瓶", "双鱼"]
SIGN_ELEMENT = {"白羊": "火", "狮子": "火", "射手": "火",
                "金牛": "土", "处女": "土", "摩羯": "土",
                "双子": "风", "天秤": "风", "水瓶": "风",
                "巨蟹": "水", "天蝎": "水", "双鱼": "水"}
PLANETS = [("太阳", swe.SUN), ("月亮", swe.MOON), ("水星", swe.MERCURY),
           ("金星", swe.VENUS), ("火星", swe.MARS), ("木星", swe.JUPITER),
           ("土星", swe.SATURN), ("北交点", swe.MEAN_NODE), ("南交点", -1),
           ("凯龙", swe.CHIRON), ("天王", swe.URANUS), ("海王", swe.NEPTUNE),
           ("冥王", swe.PLUTO)]
# 本质尊贵（庙/旺/陷/落），度数依 Firmicus Maternus；托勒密《四书》仅给星座不给度数
DOMICILE = {"太阳": ["狮子"], "月亮": ["巨蟹"], "水星": ["双子", "处女"],
            "金星": ["金牛", "天秤"], "火星": ["白羊", "天蝎"],
            "木星": ["射手", "双鱼"], "土星": ["摩羯", "水瓶"]}
EXALT = {"太阳": ("白羊", 19), "月亮": ("金牛", 3), "水星": ("处女", 15),
         "金星": ("双鱼", 27), "火星": ("摩羯", 28), "木星": ("巨蟹", 15),
         "土星": ("天秤", 21)}
DETRIMENT = {"太阳": ["水瓶"], "月亮": ["摩羯"], "水星": ["射手", "双鱼"],
             "金星": ["天蝎", "白羊"], "火星": ["天秤", "金牛"],
             "木星": ["双子", "处女"], "土星": ["巨蟹", "狮子"]}
FALL = {"太阳": "天秤", "月亮": "天蝎", "水星": "双鱼", "金星": "处女",
        "火星": "巨蟹", "木星": "摩羯", "土星": "白羊"}
# 托勒密《四书》卷一·18 三分主星（昼主／夜主／共用主）
TRIPLICITY = {
    "火": {"昼": "太阳", "夜": "木星", "共": "土星"},
    "土": {"昼": "金星", "夜": "月亮", "共": "火星"},
    "风": {"昼": "水星", "夜": "金星", "共": "木星"},
    "水": {"昼": "月亮", "夜": "火星", "共": "木星"},
}
# 界（bounds / terms）：每宫五段，度数不等，只归五曜（日月不与）
# 主表＝托勒密界「Lilly / Solar Fire 版」—— 现代主流占星软件默认，可复现。
#   Lilly《Christian Astrology》(1647) p.57；Solar Fire 9 User Guide「Ptolemaic Terms」
#   https://www.esotech.com.au/SFHelp/terms.htm
# 副表＝埃及界（托勒密《四书》I.23 所录，最古传统；托勒密自述「更值得信赖」）。
#   Ashmand 译本（Project Gutenberg 70850）、Solar Fire 9「Egyptian terms」、德文维基 Termini
#   https://www.gutenberg.org/files/70850/70850-0.txt
# 【分歧】Robbins/Loeb 译本（Skyscript 所录）在金牛、双子、天秤、天蝎、双鱼五宫度数与 Lilly 表有出入，
#   抄本传统有损。本技能以 Lilly/Solar Fire 为主表，须声明；埃及界与托勒密界不可混用。
# 格式：星座 → [(星, 该段止度), ...] 五段，止度含该度（如白羊木星 0°00′–5°59′，金星 6°00′–13°59′）
BOUNDS_PTOLEMY = {
    "白羊": [("木星", 6), ("金星", 14), ("水星", 21), ("火星", 26), ("土星", 30)],
    "金牛": [("金星", 8), ("水星", 15), ("木星", 22), ("土星", 26), ("火星", 30)],
    "双子": [("水星", 7), ("木星", 14), ("金星", 21), ("土星", 25), ("火星", 30)],
    "巨蟹": [("火星", 6), ("木星", 13), ("水星", 20), ("金星", 27), ("土星", 30)],
    "狮子": [("土星", 6), ("水星", 13), ("金星", 19), ("木星", 25), ("火星", 30)],
    "处女": [("水星", 7), ("金星", 13), ("木星", 18), ("土星", 24), ("火星", 30)],
    "天秤": [("土星", 6), ("金星", 11), ("木星", 19), ("水星", 24), ("火星", 30)],
    "天蝎": [("火星", 6), ("木星", 14), ("金星", 21), ("水星", 27), ("土星", 30)],
    "射手": [("木星", 8), ("金星", 14), ("水星", 19), ("土星", 25), ("火星", 30)],
    "摩羯": [("金星", 6), ("水星", 12), ("木星", 19), ("火星", 25), ("土星", 30)],
    "水瓶": [("土星", 6), ("水星", 12), ("金星", 20), ("木星", 25), ("火星", 30)],
    "双鱼": [("金星", 8), ("木星", 14), ("水星", 20), ("火星", 26), ("土星", 30)],
}
BOUNDS_EGYPTIAN = {
    "白羊": [("木星", 6), ("金星", 12), ("水星", 20), ("火星", 25), ("土星", 30)],
    "金牛": [("金星", 8), ("水星", 14), ("木星", 22), ("土星", 27), ("火星", 30)],
    "双子": [("水星", 6), ("木星", 12), ("金星", 17), ("火星", 24), ("土星", 30)],
    "巨蟹": [("火星", 7), ("金星", 13), ("水星", 19), ("木星", 26), ("土星", 30)],
    "狮子": [("木星", 6), ("金星", 11), ("土星", 18), ("水星", 24), ("火星", 30)],
    "处女": [("水星", 7), ("金星", 17), ("木星", 21), ("火星", 28), ("土星", 30)],
    "天秤": [("土星", 6), ("水星", 14), ("木星", 21), ("金星", 28), ("火星", 30)],
    "天蝎": [("火星", 7), ("金星", 11), ("水星", 19), ("木星", 24), ("土星", 30)],
    "射手": [("木星", 12), ("金星", 17), ("水星", 21), ("土星", 26), ("火星", 30)],
    "摩羯": [("水星", 7), ("木星", 14), ("金星", 22), ("土星", 26), ("火星", 30)],
    "水瓶": [("水星", 7), ("金星", 13), ("木星", 20), ("火星", 25), ("土星", 30)],
    "双鱼": [("金星", 12), ("木星", 16), ("水星", 19), ("火星", 28), ("土星", 30)],
}
BOUNDS = {"ptolemy": BOUNDS_PTOLEMY, "egyptian": BOUNDS_EGYPTIAN}
BOUNDS_NAME = {"ptolemy": "托勒密界（Lilly / Solar Fire 版）",
               "egyptian": "埃及界（托勒密《四书》I.23 所录）"}
# 面相（Chaldean order，七曜循环，10° 一格；白羊 0–10° 起火星）
CHALDEAN7 = ["土星", "木星", "火星", "太阳", "金星", "水星", "月亮"]
DIGNITY_SCORE = {"庙": 5, "旺": 4, "三分": 3, "界": 2, "面相": 1}
ASPECTS = [("合", 0, 8), ("冲", 180, 8), ("刑", 90, 7), ("拱", 120, 7),
           ("六合", 60, 5), ("梅花", 150, 3), ("半刑", 45, 2),
           ("补八分", 135, 2), ("半六合", 30, 2)]
HSYS_NAME = {"P": "Placidus", "W": "Whole Sign", "A": "Equal", "O": "Porphyry",
             "R": "Regiomontanus", "C": "Campanus"}


def _sign(lon: float) -> tuple[str, float]:
    lon %= 360
    i = int(lon // 30)
    return SIGNS[i], lon - i * 30


def _face(sign: str, deg: float) -> str:
    idx = (2 + SIGNS.index(sign) * 3 + int(deg // 10)) % 7
    return CHALDEAN7[idx]


def _validate_bounds_kind(kind: str) -> str:
    if kind not in BOUNDS:
        raise C.InputError(f"界表必须是 {' 或 '.join(sorted(BOUNDS))}，收到 {kind!r}；"
                           f"两套界表不可混用")
    return kind


def bounds(sign: str, deg: float, kind: str = "ptolemy") -> str:
    """界主：某宫某度所属之界主星。kind ∈ ptolemy / egyptian。"""
    tab = BOUNDS[_validate_bounds_kind(kind)]
    if sign not in tab:
        raise C.InputError(f"星座必须是十二星座之一，收到 {sign!r}")
    for planet, end in tab[sign]:
        if deg < end:
            return planet
    return tab[sign][-1][0]


def bounds_table(kind: str = "ptolemy") -> list[dict]:
    """导出某套界表为可读行。"""
    _validate_bounds_kind(kind)
    rows = []
    for s in SIGNS:
        prev = 0
        for planet, end in BOUNDS[kind][s]:
            rows.append({"星座": s, "界主": planet,
                         "起度": prev, "止度": end, "宽": end - prev})
            prev = end
    return rows


def bounds_output(kind: str = "ptolemy") -> dict:
    """界表导出（含统一「自检」字段）。"""
    _validate_bounds_kind(kind)
    rows = bounds_table(kind)
    by_sign = {s: [r for r in rows if r["星座"] == s] for s in SIGNS}
    return {
        "界表": BOUNDS_NAME[kind],
        "行": rows,
        "自检": {
            "十二宫齐备": sorted(by_sign) == sorted(SIGNS),
            "每宫五段": all(len(v) == 5 for v in by_sign.values()),
            "每宫首段起0°末段止30°": all(v[0]["起度"] == 0 and v[-1]["止度"] == 30
                                   for v in by_sign.values()),
            "每宫总宽=30": all(sum(r["宽"] for r in v) == 30 for v in by_sign.values()),
            "界主只归五曜": all(r["界主"] in ("木星", "金星", "水星", "火星", "土星")
                           for r in rows),
        },
    }


def dignity(name: str, lon: float, day: bool, bounds_kind: str = "ptolemy") -> dict:
    _validate_bounds_kind(bounds_kind)
    sign, deg = _sign(lon)
    res = {"庙": sign in DOMICILE.get(name, []),
           "旺": EXALT.get(name, ("", -1))[0] == sign,
           "陷": sign in DETRIMENT.get(name, []),
           "落": FALL.get(name) == sign}
    tri = TRIPLICITY[SIGN_ELEMENT[sign]]
    res["三分"] = (tri["昼"] == name and day) or (tri["夜"] == name and not day) \
        or tri["共"] == name
    res["界主"] = bounds(sign, deg, bounds_kind)
    res["界"] = res["界主"] == name
    res["面相"] = _face(sign, deg) == name
    score = 0
    for k in ("庙", "旺", "三分", "界", "面相"):
        if res[k]:
            score += DIGNITY_SCORE[k]
    return {"星座": sign, "度数": round(deg, 4),
            "庙": res["庙"], "旺": res["旺"], "三分": res["三分"],
            "界": res["界"], "界主": res["界主"], "面相": res["面相"],
            "陷": res["陷"], "落": res["落"],
            "旺宫参考度数": EXALT.get(name, ("", None))[1],
            "尊贵分": score,
            "尊贵分说明": f"庙+5、旺+4、三分+3、界+2、面相+1；界表＝{BOUNDS_NAME[bounds_kind]}"}


def selftest() -> dict:
    ok = {}
    for kind in ("ptolemy", "egyptian"):
        ok[f"{kind} 十二宫五段齐备"] = all(len(BOUNDS[kind][s]) == 5 for s in SIGNS)
        ok[f"{kind} 每宫止度=30"] = all(BOUNDS[kind][s][-1][1] == 30 for s in SIGNS)
        ok[f"{kind} 每宫总宽=30"] = all(
            sum(b - a for a, b in zip([0] + [x[1] for x in BOUNDS[kind][s][:-1]],
                                      [x[1] for x in BOUNDS[kind][s]])) == 30
            for s in SIGNS)
        ok[f"{kind} 界主只归五曜"] = all(
            p in ("木星", "金星", "水星", "火星", "土星")
            for s in SIGNS for p, _ in BOUNDS[kind][s])
    # 埃及界各星度数合计（Ashmand 译本：土57 木79 火66 金82 水76）
    tot = {}
    for s in SIGNS:
        prev = 0
        for p, end in BOUNDS_EGYPTIAN[s]:
            tot[p] = tot.get(p, 0) + (end - prev)
            prev = end
    ok["埃及界合计 土57木79火66金82水76"] = (
        tot.get("土星"), tot.get("木星"), tot.get("火星"),
        tot.get("金星"), tot.get("水星")) == (57, 79, 66, 82, 76)
    ok["埃及界合计=360"] = sum(tot.values()) == 360
    ok["界主 白羊5.99°=木星（托勒密界）"] = bounds("白羊", 5.99, "ptolemy") == "木星"
    ok["界主 白羊6.00°=金星（托勒密界）"] = bounds("白羊", 6.0, "ptolemy") == "金星"
    ok["界主 白羊29.99°=土星（托勒密界）"] = bounds("白羊", 29.99, "ptolemy") == "土星"
    ok["界主 金牛24°=土星（托勒密界，Lilly）"] = bounds("金牛", 24.0, "ptolemy") == "土星"
    ok["界主 金牛24°=土星（埃及界）"] = bounds("金牛", 24.0, "egyptian") == "土星"
    ok["两套界表不相等（不可混用）"] = BOUNDS_PTOLEMY != BOUNDS_EGYPTIAN
    d = dignity("木星", 98.0, False, "ptolemy")
    ok["木星巨蟹8°（夜盘）得旺＋界"] = d["旺"] is True and d["界"] is True
    d2 = dignity("木星", 95.1936, True, "ptolemy")
    ok["木星巨蟹5.19°界主=火星（托勒密界 0–6°）"] = d2["界主"] == "火星" and d2["界"] is False
    ok["木星巨蟹5.19°界主=火星（埃及界 0–7°）"] = \
        dignity("木星", 95.1936, True, "egyptian")["界主"] == "火星"
    return {"自检": ok, "全部通过": all(ok.values())}


def build(y, m, d, h, minute=0, tz=8.0, lon=None, lat=None, hsys="P",
          true_node=False, bounds_kind="ptolemy", ambiguous=None) -> dict:
    """返回完整星盘 dict。经纬度、时区必填，缺一律抛 InputError（禁止默认成都）。"""
    C.validate_solar_date(y, m, d)
    C.validate_clock(h, minute)
    lon = C.validate_lon(lon)
    lat = C.validate_lat(lat)
    tz = C.validate_tz(tz)
    if hsys not in HSYS_NAME:
        raise C.InputError(f"宫位制必须是 {'/'.join(sorted(HSYS_NAME))} 之一，收到 {hsys!r}")
    _validate_bounds_kind(bounds_kind)
    raw = datetime(y, m, d, h, minute)
    # 夏令时还原：占星一律用标准时，不做真太阳时（黄经由 UT 直接计算）
    dt_local, dst_detail = C.resolve_dst(raw, ambiguous)
    ut = dt_local - timedelta(hours=tz)
    jd = swe.julday(ut.year, ut.month, ut.day,
                    ut.hour + ut.minute / 60 + ut.second / 3600)
    flag = swe.FLG_SWIEPH | swe.FLG_SPEED
    eph_name = "Swiss Ephemeris 数据文件（seas_18.se1 等）"
    try:
        swe.calc_ut(jd, swe.SUN, flag)
    except Exception:
        flag = swe.FLG_MOSEPH | swe.FLG_SPEED
        eph_name = "Moshier 内置星历（未找到外部星历文件时自动回退，行星精度约 1 角秒）"

    cusps, ascmc = swe.houses(jd, lat, lon, hsys.encode("ascii"))
    cusps = list(cusps)[:12]
    asc, mc = ascmc[0], ascmc[1]

    bodies = {}
    raw_pos = {}
    unavailable = []
    for name, code in PLANETS:
        if name == "南交点":
            continue
        c = swe.TRUE_NODE if (name == "北交点" and true_node) else code
        try:
            pos = swe.calc_ut(jd, c, flag)[0]
        except Exception:
            unavailable.append(name)
            continue
        raw_pos[name] = (pos[0], pos[1], pos[2], pos[3])
    nn = raw_pos["北交点"]
    raw_pos["南交点"] = ((nn[0] + 180) % 360, 0.0, nn[2], -nn[3])

    # 昼夜（sect）：太阳在七至十二宫（地平线上）为昼盘
    sun_lon = raw_pos["太阳"][0] % 360

    def _house(lon_: float) -> int:
        for i in range(12):
            a, b = cusps[i], cusps[(i + 1) % 12]
            inside = (a <= lon_ < b) if a <= b else (lon_ >= a or lon_ < b)
            if inside:
                return i + 1
        return 1

    sun_house = _house(sun_lon)
    day = sun_house in (7, 8, 9, 10, 11, 12)

    CLASSICAL = ("太阳", "月亮", "水星", "金星", "火星", "木星", "土星")
    for name, _ in PLANETS:
        if name not in raw_pos:
            continue
        lon_, lat_, dist_, spd = raw_pos[name]
        lon_ %= 360
        sign, deg = _sign(lon_)
        bodies[name] = {
            "黄经": round(lon_, 4), "黄纬": round(lat_, 4),
            "速度": round(spd, 4), "逆行": spd < 0,
            "星座": sign, "度数": round(deg, 4), "宫位": _house(lon_),
            "尊贵": dignity(name, lon_, day, bounds_kind) if name in CLASSICAL else None,
        }

    # 福点（Lot of Fortune）：昼 ASC+Moon−Sun，夜 ASC+Sun−Moon
    moon_lon = bodies["月亮"]["黄经"]
    fortune = (asc + moon_lon - sun_lon) % 360 if day else (asc + sun_lon - moon_lon) % 360
    f_sign, f_deg = _sign(fortune)

    # 相位
    aspects = []
    names = [n for n, _ in PLANETS if n in bodies and n != "南交点"]
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            n1, n2 = names[i], names[j]
            d_ = abs(bodies[n1]["黄经"] - bodies[n2]["黄经"]) % 360
            if d_ > 180:
                d_ = 360 - d_
            for an, exact, orb in ASPECTS:
                if abs(d_ - exact) <= orb:
                    aspects.append({"星1": n1, "星2": n2, "相位": an,
                                    "实际度数": round(d_, 3), "容许度": orb,
                                    "误差": round(abs(d_ - exact), 3),
                                    "入相": None})
                    break
    aspects.sort(key=lambda x: x["误差"])

    return {
        "口径声明": {
            "星历": eph_name + "，回归黄道",
            "宫位制": HSYS_NAME.get(hsys, hsys),
            "本质尊贵": "庙／旺／三分／界／面相计分（+5／+4／+3／+2／+1）",
            "界": BOUNDS_NAME[bounds_kind] +
                  "；托勒密《四书》I.23–24 录埃及界与托勒密界两套，Robbins/Loeb 译本与 Lilly 表在"
                  "金牛、双子、天秤、天蝎、双鱼五宫度数有出入（抄本传统有损），须声明所用版本",
            "三分": "托勒密《四书》卷一·18：火象日木土、土象金月火、风象水金木、水象月火木（昼主／夜主／共用主）",
            "面相": "Chaldean order，10° 一格",
            "昼夜": "太阳在七至十二宫（地平线上）为昼盘；三分主星依昼夜取用",
            "福点": "昼盘 ASC+Moon−Sun；夜盘 ASC+Sun−Moon",
            "相位": "合8°、冲8°、刑7°、拱7°、六合5°、梅花3°、半刑2°、补八分2°、半六合2°（古典容许度，各家不同）",
            "时区": f"UTC+{tz}；夏令时还原：{dst_detail.get('夏令时', '无')}",
            "未实现": "行星时、希腊点全表（仅福点）、推运与行运、恒星黄道、阿拉伯占星（仅部分 Lots）、印度占星",
        },
        "输入": {"原始": raw.strftime("%Y-%m-%d %H:%M"), "经度": lon, "纬度": lat,
                "夏令时还原": dst_detail,
                "世界时": ut.strftime("%Y-%m-%d %H:%M:%S"), "儒略日": round(jd, 6)},
        "宫位": [{"宫": i + 1, "宫头": round(cusps[i], 4),
                 "星座": _sign(cusps[i])[0], "度数": round(_sign(cusps[i])[1], 4)}
                for i in range(12)],
        "四角": {"上升": {"黄经": round(asc, 4), "星座": _sign(asc)[0],
                        "度数": round(_sign(asc)[1], 4)},
                "中天": {"黄经": round(mc, 4), "星座": _sign(mc)[0],
                        "度数": round(_sign(mc)[1], 4)}},
        "昼夜": {"盘": "昼盘" if day else "夜盘", "太阳宫位": sun_house,
                "说明": "太阳在七至十二宫（地平线上）为昼盘"},
        "星体": bodies,
        "福点": {"黄经": round(fortune, 4), "星座": f_sign, "度数": round(f_deg, 4)},
        "相位": aspects,
        "自检": {
            "十二宫头齐备": len(cusps) == 12,
            "宫头星座度数自洽": all(abs(c - (SIGNS.index(_sign(c)[0]) * 30 + _sign(c)[1])) < 1e-6
                                for c in cusps),
            "上升=第一宫头": abs(cusps[0] - asc) < 1e-6,
            "中天=第十宫头": abs(cusps[9] - mc) < 1e-6,
            "星体黄经在0–360内": all(0 <= v[0] < 360 for v in raw_pos.values()),
            "昼夜判定与太阳宫位一致": day == (sun_house >= 7),
            "界主只归五曜": all(p in ("木星", "金星", "水星", "火星", "土星")
                            for s in SIGNS for p, _ in BOUNDS_PTOLEMY[s] + BOUNDS_EGYPTIAN[s]),
        },
    }


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    if len(sys.argv) > 1 and sys.argv[1] in ("selftest", "bounds"):
        try:
            if sys.argv[1] == "selftest":
                if len(sys.argv) > 2:
                    raise C.InputError(f"selftest 不接受额外参数，收到 {sys.argv[2:]}")
                out = selftest()
            else:
                if len(sys.argv) > 3:
                    raise C.InputError(f"bounds 只接受 1 个参数（界表名），收到 {sys.argv[2:]}")
                kind = sys.argv[2] if len(sys.argv) > 2 else "ptolemy"
                out = bounds_output(kind)
        except C.InputError as e:
            print(f"输入错误：{e}", file=sys.stderr)
            sys.exit(2)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("year", type=int)
    ap.add_argument("month", type=int)
    ap.add_argument("day", type=int)
    ap.add_argument("hour", type=int)
    ap.add_argument("--minute", type=int, default=0)
    ap.add_argument("--tz", type=float, required=True, help="时区偏移（东八区为 8），必填")
    ap.add_argument("--lon", type=float, required=True, help="出生地经度（东经为正），必填")
    ap.add_argument("--lat", type=float, required=True, help="出生地纬度（北纬为正），必填")
    ap.add_argument("--hsys", default="P", choices=list(HSYS_NAME))
    ap.add_argument("--bounds", default="ptolemy", choices=list(BOUNDS))
    ap.add_argument("--true-node", action="store_true")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None)
    a = ap.parse_args()
    try:
        out = build(a.year, a.month, a.day, a.hour, a.minute, a.tz,
                    a.lon, a.lat, a.hsys, a.true_node, a.bounds, a.dst_ambiguous)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
