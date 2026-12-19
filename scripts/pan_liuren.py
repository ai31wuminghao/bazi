# -*- coding: utf-8 -*-
"""
大六壬起课（确定性计算层）。
默认口径：《大六壬指南》《六壬大全》系；昼夜贵、涉害、昴星、返吟等均有派别差异，见 references/liuren.md。
用法：
  python pan_liuren.py 2026 12 17 10 [--lon 104.07] [--gui dadian|kaoyuan]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

import core_ganzhi as G
import core_calendar as C

# 月将：中气交节后太阳所在之宫
ZHONGQI_YUEJIANG = {"雨水": "亥", "春分": "戌", "谷雨": "酉", "小满": "申", "夏至": "未",
                   "大暑": "午", "处暑": "巳", "秋分": "辰", "霜降": "卯", "小雪": "寅",
                   "冬至": "丑", "大寒": "子"}
YUEJIANG_NAME = {"亥": "登明", "戌": "河魁", "酉": "从魁", "申": "传送", "未": "小吉",
                 "午": "胜光", "巳": "太乙", "辰": "天罡", "卯": "太冲", "寅": "功曹",
                 "丑": "大吉", "子": "神后"}
JIGONG = {"甲": "寅", "乙": "辰", "丙": "巳", "戊": "巳", "丁": "未", "己": "未",
          "庚": "申", "辛": "戌", "壬": "亥", "癸": "丑"}
GAN_HE = {"甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛", "辛": "丙",
          "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊"}
TIANJIANG = ["贵人", "腾蛇", "朱雀", "六合", "勾陈", "青龙", "天空", "白虎", "太常", "玄武", "太阴", "天后"]
# 昼贵/夜贵（大全系口诀：甲戊庚牛羊，乙己鼠猴乡，丙丁猪鸡位，壬癸蛇兔藏，六辛逢马虎）
GUI_DADIAN = {"甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
              "乙": ("子", "申"), "己": ("子", "申"), "丙": ("亥", "酉"), "丁": ("亥", "酉"),
              "壬": ("巳", "卯"), "癸": ("巳", "卯"), "辛": ("午", "寅")}
# 考原/指南系（壬癸作兔蛇藏）
GUI_KAOYUAN = dict(GUI_DADIAN)
GUI_KAOYUAN["壬"] = ("卯", "巳")
GUI_KAOYUAN["癸"] = ("卯", "巳")
XING = {"寅": "巳", "巳": "申", "申": "寅", "丑": "戌", "戌": "未", "未": "丑",
        "子": "卯", "卯": "子"}


def yuejiang(dt: datetime) -> tuple[str, str, datetime]:
    """返回 (月将地支, 中气名, 交节时刻)。"""
    s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    l = s.getLunar()
    qi = l.getPrevQi()
    return ZHONGQI_YUEJIANG[qi.getName()], qi.getName(), \
        datetime.strptime(qi.getSolar().toYmdHms(), "%Y-%m-%d %H:%M:%S")


def tianpan(yuejiang_zhi: str, shi_zhi: str) -> dict[str, str]:
    """月将加占时，顺布十二辰。返回 {地盘支: 天盘支}。"""
    shift = G.ZHI.index(yuejiang_zhi) - G.ZHI.index(shi_zhi)
    return {z: G.ZHI[(G.ZHI.index(z) + shift) % 12] for z in G.ZHI}


def sike(tp: dict[str, str], day_gan: str, day_zhi: str) -> list[dict]:
    jg = JIGONG[day_gan]
    k1_up = tp[jg]
    k2_up = tp[k1_up]
    k3_up = tp[day_zhi]
    k4_up = tp[k3_up]
    return [
        {"课": "第一课(干阳)", "下神": jg, "上神": k1_up},
        {"课": "第二课(干阴)", "下神": k1_up, "上神": k2_up},
        {"课": "第三课(支阳)", "下神": day_zhi, "上神": k3_up},
        {"课": "第四课(支阴)", "下神": k3_up, "上神": k4_up},
    ]


def _ke_relations(ke: dict) -> tuple[bool, bool]:
    """返回 (下克上, 上克下)。"""
    down, up = G.ZHI_WX[ke["下神"]], G.ZHI_WX[ke["上神"]]
    return (G.WX_KE[down] == up), (G.WX_KE[up] == down)


def _sanhai(shang: str, xia: str, yang_day: bool) -> int:
    """涉害深浅：自上神顺(阳日)/逆(阴日)行至下神，统计上神所受之克。"""
    i, j = G.ZHI.index(shang), G.ZHI.index(xia)
    step = 1 if yang_day else -1
    cnt, k = 0, i
    guard = 0
    while k != j and guard < 13:
        k = (k + step) % 12
        guard += 1
        if G.WX_KE[G.ZHI_WX[G.ZHI[k]]] == G.ZHI_WX[shang]:
            cnt += 1
    return cnt


def sandechuan(kes: list[dict], tp: dict[str, str], day_gan: str, day_zhi: str,
               yuejiang_zhi: str, shi_zhi: str) -> dict:
    yang_day = G.GAN_YY[day_gan] == "阳"
    fuyin = yuejiang_zhi == shi_zhi
    fanyin = G.LIUCHONG.get(yuejiang_zhi) == shi_zhi

    xia_ke = [k for k in kes if _ke_relations(k)[0]]
    shang_ke = [k for k in kes if _ke_relations(k)[1]]

    method = None
    chu = None
    if fuyin and not xia_ke and not shang_ke:
        method = "伏吟（无克：阳日自干上发传，阴日自支上发传，逶迤三刑）"
        chu = kes[0]["上神"] if yang_day else kes[2]["上神"]
    elif fanyin and not xia_ke and not shang_ke:
        method = "返吟（无克：以神冲为用，次辰上，末日上）"
        chu = G.LIUCHONG[kes[2]["上神"]]
    elif len(xia_ke) == 1:
        method = "元首（阳日下克上）" if yang_day else "重审（阴日下克上）"
        chu = xia_ke[0]["上神"]
    elif len(xia_ke) > 1:
        same = [k for k in xia_ke if (G.ZHI_YY[k["上神"]] == "阳") == yang_day]
        if len(same) == 1:
            method = "比用"
            chu = same[0]["上神"]
        else:
            cands = same if same else xia_ke
            scored = sorted(cands, key=lambda k: -_sanhai(k["上神"], k["下神"], yang_day))
            method = "涉害"
            chu = scored[0]["上神"]
    elif len(shang_ke) == 1:
        method = "始入（上克下）"
        chu = shang_ke[0]["上神"]
    elif len(shang_ke) > 1:
        same = [k for k in shang_ke if (G.ZHI_YY[k["上神"]] == "阳") == yang_day]
        if len(same) == 1:
            method = "比用（上克下）"
            chu = same[0]["上神"]
        else:
            cands = same if same else shang_ke
            scored = sorted(cands, key=lambda k: -_sanhai(k["上神"], k["下神"], yang_day))
            method = "涉害（上克下）"
            chu = scored[0]["上神"]
    else:
        # 遥克：先取日遥克神，无则取神遥克日；多课则比用，再涉害
        yao = [k for k in kes if G.WX_KE[G.GAN_WX[day_gan]] == G.ZHI_WX[k["上神"]]]
        yao_name = "日遥克神"
        if not yao:
            yao = [k for k in kes if G.WX_KE[G.ZHI_WX[k["上神"]]] == G.GAN_WX[day_gan]]
            yao_name = "神遥克日"
        if yao:
            same = [k for k in yao if (G.ZHI_YY[k["上神"]] == "阳") == yang_day]
            if len(yao) > 1 and len(same) == 1:
                method, chu = "遥克（" + yao_name + "·比用）", same[0]["上神"]
            elif len(yao) > 1:
                cands = same if same else yao
                scored = sorted(cands, key=lambda k: -_sanhai(k["上神"], k["下神"], yang_day))
                method, chu = "遥克（" + yao_name + "·涉害）", scored[0]["上神"]
            else:
                method, chu = "遥克（" + yao_name + "）", yao[0]["上神"]
        else:
            unique_up = {k["上神"] for k in kes}
            if len(unique_up) <= 2:
                method = "八专（干支同位）"
                base = kes[0]["上神"]
                step = 3 if yang_day else -3
                chu = G.ZHI[(G.ZHI.index(base) + step) % 12]
            elif len({(k["上神"], k["下神"]) for k in kes}) <= 3:
                method = "别责（四课不全）"
                if yang_day:
                    he_gan = GAN_HE[day_gan]
                    chu = tp[JIGONG[he_gan]]
                else:
                    for wx, grp in G.SANHE.items():
                        if day_zhi in grp:
                            chu = grp[(grp.index(day_zhi) + 1) % 3]
                            break
            else:
                method = "昴星"
                if yang_day:
                    chu = tp["酉"]
                else:
                    chu = [z for z, t in tp.items() if t == "酉"][0]

    # 中末传
    if method.startswith("昴星"):
        if yang_day:
            zhong, mo = kes[2]["上神"], kes[0]["上神"]
        else:
            zhong, mo = kes[0]["上神"], kes[2]["上神"]
    elif method.startswith("别责") or method.startswith("八专"):
        zhong = mo = kes[0]["上神"]
    elif method.startswith("伏吟"):
        zhong = XING.get(chu, G.LIUCHONG.get(chu, chu))
        mo = XING.get(zhong, G.LIUCHONG.get(zhong, zhong))
    elif method.startswith("返吟"):
        zhong, mo = kes[2]["上神"], kes[0]["上神"]
    else:
        zhong = tp[chu]
        mo = tp[zhong]

    return {"发用法": method, "初传": chu, "中传": zhong, "末传": mo}


def tianjiang(tp: dict[str, str], day_gan: str, shi_zhi: str, gui="dadian") -> dict[str, str]:
    table = GUI_DADIAN if gui == "dadian" else GUI_KAOYUAN
    day = shi_zhi in ("卯", "辰", "巳", "午", "未", "申")
    gui_zhi = table[day_gan][0 if day else 1]
    # 贵人在天盘上的位置
    gui_dipan = [z for z, t in tp.items() if t == gui_zhi][0]
    shun = gui_dipan in ("亥", "子", "丑", "寅", "卯", "辰")
    res = {}
    for i, name in enumerate(TIANJIANG):
        zhi = G.ZHI[(G.ZHI.index(gui_zhi) + (i if shun else -i)) % 12]
        res[zhi] = name
    return {"天将": res, "贵人": gui_zhi, "昼夜": "昼贵" if day else "夜贵",
            "顺逆": "顺布" if shun else "逆布", "贵人临地盘": gui_dipan}


def build(y, m, d, h, minute=0, lon=None, gui="dadian", use_tst=False, tz=8.0,
          lunar=False, leap=False, ambiguous=None, city=None):
    dt, detail = C.resolve_input_time(y, m, d, h, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst,
                                      ambiguous=ambiguous, city=city)

    s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    ec = s.getLunar().getEightChar()
    day_gz, shi_gz = ec.getDay(), ec.getTime()
    day_gan, day_zhi = day_gz[0], day_gz[1]
    shi_zhi = shi_gz[1]

    yj, qi_name, qi_dt = yuejiang(dt)
    tp = tianpan(yj, shi_zhi)
    kes = sike(tp, day_gan, day_zhi)
    san = sandechuan(kes, tp, day_gan, day_zhi, yj, shi_zhi)
    tj = tianjiang(tp, day_gan, shi_zhi, gui)

    return {
        "口径声明": {
            "月将": "太阳过宫，以中气交节为界（雨水后亥、春分后戌……大寒后子）",
            "天盘": "月将加占时，顺布十二辰",
            "四课": "干寄宫：甲寅、乙辰、丙戊巳、丁己未、庚申、辛戌、壬亥、癸丑",
            "三传": "九宗门：贼克（下克上/上克下）→比用→涉害→遥克→昴星→别责→八专；伏吟、返吟另有成法",
            "涉害": "自上神顺（阳日）/逆（阴日）行至下神，统计上神所受之克，多者发用",
            "天将": "贵人、腾蛇、朱雀、六合、勾陈、青龙、天空、白虎、太常、玄武、太阴、天后；贵人临地盘亥子丑寅卯辰顺布，巳午未申酉戌逆布",
            "昼夜贵": "卯至申时用昼贵，酉至寅时用夜贵；" + ("本次采用《六壬大全》系口诀" if gui == "dadian" else "本次采用《御定星历考原》《大六壬指南》系口诀"),
            "争议": "昼夜贵（壬癸蛇兔/兔蛇）、涉害深浅算法、昴星俯视取法、返吟无克三传，各派不同",
            "时间口径": "标准时（钟表时间，已还原 1986–1991 夏令时）；加 --tst 才改用真太阳时",
        },
        "输入与校正": detail,
        "日干支": day_gz, "占时": shi_gz,
        "月将": {"地支": yj, "名称": YUEJIANG_NAME[yj], "中气": qi_name,
                "交节时刻": qi_dt.strftime("%Y-%m-%d %H:%M:%S")},
        "天地盘": {"地盘→天盘": tp},
        "四课": kes,
        "三传": san,
        "天将": tj,
        "自检": {
            "四课上下神自洽": all(tp[k["下神"]] == k["上神"] for k in kes),
            "三传不重复(非伏吟)": len({san["初传"], san["中传"], san["末传"]}) == 3
                                 or san["发用法"].startswith("伏吟"),
            "天地盘十二辰齐备且不重复": len(tp) == 12 and len(set(tp.values())) == 12,
            "占时地支与钟点一致": shi_zhi == G.ZHI[C.shichen_index(dt)],
        },
    }


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("year", type=int)
    ap.add_argument("month", type=int)
    ap.add_argument("day", type=int)
    ap.add_argument("hour", type=int)
    ap.add_argument("--minute", type=int, default=0)
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--city", type=str, default=None)
    ap.add_argument("--tz", type=float, default=8.0)
    ap.add_argument("--tst", action="store_true", help="改用真太阳时（须给 --lon 或 --city）")
    ap.add_argument("--lunar", action="store_true", help="输入为农历日期")
    ap.add_argument("--leap", action="store_true", help="农历闰月（须配合 --lunar）")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None)
    ap.add_argument("--gui", choices=["dadian", "kaoyuan"], default="dadian")
    a = ap.parse_args()
    try:
        out = build(a.year, a.month, a.day, a.hour, a.minute, a.lon, a.gui,
                    use_tst=a.tst, tz=a.tz, lunar=a.lunar, leap=a.leap,
                    ambiguous=a.dst_ambiguous, city=a.city)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
