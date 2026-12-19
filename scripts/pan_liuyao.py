# -*- coding: utf-8 -*-
"""
六爻纳甲装卦 ＋ 梅花易数起卦（确定性计算层）。
六爻用法：
  python pan_liuyao.py liuyao --lines 111000 --date 2026-12-17 --hour 10
    --lines: 自初爻起六位，1=阳 0=阴（摇卦结果）；或用 --coins "正正反,..."
梅花用法：
  python pan_liuyao.py meihua --date 2026-12-17 --hour 10
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

import core_ganzhi as G
import core_calendar as C

BAGUA = "乾兑离震巽坎艮坤"
BAGUA_WX = {"乾": "金", "兑": "金", "离": "火", "震": "木", "巽": "木",
            "坎": "水", "艮": "土", "坤": "土"}
# 爻自下而上：乾111 兑110(上缺) 离101 震100(仰盂) 巽011(下断) 坎010 艮001(覆碗) 坤000
TRIGRAM_LINES = {"乾": "111", "兑": "110", "离": "101", "震": "100",
                 "巽": "011", "坎": "010", "艮": "001", "坤": "000"}
LINES_TO_TRIGRAM = {v: k for k, v in TRIGRAM_LINES.items()}

# 纳甲天干（内卦/外卦）
NAJIA_GAN = {"乾": ("甲", "壬"), "坤": ("乙", "癸"), "震": ("庚", "庚"),
             "巽": ("辛", "辛"), "坎": ("戊", "戊"), "离": ("己", "己"),
             "艮": ("丙", "丙"), "兑": ("丁", "丁")}
# 纳甲地支（内卦初二三爻 / 外卦四五上爻）
NAJIA_ZHI = {"乾": (("子", "寅", "辰"), ("午", "申", "戌")),
             "坎": (("寅", "辰", "午"), ("申", "戌", "子")),
             "艮": (("辰", "午", "申"), ("戌", "子", "寅")),
             "震": (("子", "寅", "辰"), ("午", "申", "戌")),
             "巽": (("丑", "亥", "酉"), ("未", "巳", "卯")),
             "离": (("卯", "丑", "亥"), ("酉", "未", "巳")),
             "坤": (("未", "巳", "卯"), ("丑", "亥", "酉")),
             "兑": (("巳", "卯", "丑"), ("亥", "酉", "未"))}

GUA_NAME = {
    ("乾", "乾"): "乾为天", ("乾", "兑"): "天泽履", ("乾", "离"): "天火同人",
    ("乾", "震"): "天雷无妄", ("乾", "巽"): "天风姤", ("乾", "坎"): "天水讼",
    ("乾", "艮"): "天山遁", ("乾", "坤"): "天地否",
    ("兑", "乾"): "泽天夬", ("兑", "兑"): "兑为泽", ("兑", "离"): "泽火革",
    ("兑", "震"): "泽雷随", ("兑", "巽"): "泽风大过", ("兑", "坎"): "泽水困",
    ("兑", "艮"): "泽山咸", ("兑", "坤"): "泽地萃",
    ("离", "乾"): "火天大有", ("离", "兑"): "火泽睽", ("离", "离"): "离为火",
    ("离", "震"): "火雷噬嗑", ("离", "巽"): "火风鼎", ("离", "坎"): "火水未济",
    ("离", "艮"): "火山旅", ("离", "坤"): "火地晋",
    ("震", "乾"): "雷天大壮", ("震", "兑"): "雷泽归妹", ("震", "离"): "雷火丰",
    ("震", "震"): "震为雷", ("震", "巽"): "雷风恒", ("震", "坎"): "雷水解",
    ("震", "艮"): "雷山小过", ("震", "坤"): "雷地豫",
    ("巽", "乾"): "风天小畜", ("巽", "兑"): "风泽中孚", ("巽", "离"): "风火家人",
    ("巽", "震"): "风雷益", ("巽", "巽"): "巽为风", ("巽", "坎"): "风水涣",
    ("巽", "艮"): "风山渐", ("巽", "坤"): "风地观",
    ("坎", "乾"): "水天需", ("坎", "兑"): "水泽节", ("坎", "离"): "水火既济",
    ("坎", "震"): "水雷屯", ("坎", "巽"): "水风井", ("坎", "坎"): "坎为水",
    ("坎", "艮"): "水山蹇", ("坎", "坤"): "水地比",
    ("艮", "乾"): "山天大畜", ("艮", "兑"): "山泽损", ("艮", "离"): "山火贲",
    ("艮", "震"): "山雷颐", ("艮", "巽"): "山风蛊", ("艮", "坎"): "山水蒙",
    ("艮", "艮"): "艮为山", ("艮", "坤"): "山地剥",
    ("坤", "乾"): "地天泰", ("坤", "兑"): "地泽临", ("坤", "离"): "地火明夷",
    ("坤", "震"): "地雷复", ("坤", "巽"): "地风升", ("坤", "坎"): "地水师",
    ("坤", "艮"): "地山谦", ("坤", "坤"): "坤为地",
}
PALACE_ORDER = ["乾", "坎", "艮", "震", "巽", "离", "坤", "兑"]
SHI_YING = {0: (6, 3), 1: (1, 4), 2: (2, 5), 3: (3, 6), 4: (4, 1), 5: (5, 2),
            6: (4, 1), 7: (3, 6)}   # 序位：0本宫 1一世 … 5五世 6游魂 7归魂
LIUSHEN = {"甲": "青龙", "乙": "青龙", "丙": "朱雀", "丁": "朱雀", "戊": "勾陈",
           "己": "腾蛇", "庚": "白虎", "辛": "白虎", "壬": "玄武", "癸": "玄武"}
XIANTIAN_NUM = {"乾": 1, "兑": 2, "离": 3, "震": 4, "巽": 5, "坎": 6, "艮": 7, "坤": 8}
NUM_XIANTIAN = {v: k for k, v in XIANTIAN_NUM.items()}
ZHI_NUM = {z: i + 1 for i, z in enumerate(G.ZHI)}


def build_gua(lines: str) -> dict:
    """lines: 自初爻起 6 位，'1'阳 '0'阴。返回上/下卦、卦名、八宫、世应。"""
    assert len(lines) == 6 and set(lines) <= {"0", "1"}
    lower, upper = LINES_TO_TRIGRAM[lines[0:3]], LINES_TO_TRIGRAM[lines[3:6]]
    name = GUA_NAME[(upper, lower)]
    palace, seq, palace_gua = find_palace(lines)
    shi, ying = SHI_YING[seq]
    return {"lines": lines, "下卦": lower, "上卦": upper, "卦名": name,
            "八宫": palace, "宫五行": BAGUA_WX[palace], "世位": shi, "应位": ying,
            "本宫首卦": palace_gua}


def find_palace(lines: str):
    """京房八宫归属：本宫→一世→二世→三世→四世→五世→游魂→归魂。"""
    for palace in PALACE_ORDER:
        base = TRIGRAM_LINES[palace] * 2
        cur = list(base)
        seqs = [(0, "".join(cur))]
        for i in range(5):
            cur[i] = "0" if cur[i] == "1" else "1"
            seqs.append((i + 1, "".join(cur)))
        # 游魂：五世卦第四爻变
        cur4 = list(seqs[5][1])
        cur4[3] = "0" if cur4[3] == "1" else "1"
        seqs.append((6, "".join(cur4)))
        # 归魂：游魂卦内卦还原为本宫内卦
        cur5 = list(seqs[6][1])
        cur5[0:3] = list(base[0:3])
        seqs.append((7, "".join(cur5)))
        for seq, ls in seqs:
            if ls == lines:
                return palace, seq, GUA_NAME[(palace, palace)]
    raise ValueError("未找到八宫归属")


def liuqin(palace_wx: str, zhi: str) -> str:
    wx = G.ZHI_WX[zhi]
    if wx == palace_wx:
        return "兄弟"
    if G.WX_SHENG[palace_wx] == wx:
        return "子孙"
    if G.WX_KE[palace_wx] == wx:
        return "妻财"
    if G.WX_KE[wx] == palace_wx:
        return "官鬼"
    return "父母"


def zhuang_gua(lines: str, day_gan: str, day_zhi: str, month_zhi: str) -> dict:
    if len(lines) != 6 or set(lines) - {"0", "1"}:
        raise C.InputError(f"爻象必须是 6 位 0/1 字符串（1=阳），收到 {lines!r}")
    if day_gan not in G.GAN:
        raise C.InputError(f"日干必须是天干，收到 {day_gan!r}")
    if day_zhi not in G.ZHI:
        raise C.InputError(f"日支必须是地支，收到 {day_zhi!r}")
    if month_zhi not in G.ZHI:
        raise C.InputError(f"月支必须是地支，收到 {month_zhi!r}")
    g = build_gua(lines)
    lower, upper = g["下卦"], g["上卦"]
    zhis = list(NAJIA_ZHI[lower][0]) + list(NAJIA_ZHI[upper][1])
    gans = [NAJIA_GAN[lower][0]] * 3 + [NAJIA_GAN[upper][1]] * 3
    palace_wx = g["宫五行"]
    kong = G.xunkong(day_gan, day_zhi)
    yuepo = G.LIUCHONG.get(month_zhi)

    yaos = []
    for i in range(6):
        z = zhis[i]
        yaos.append({
            "爻位": i + 1, "地支": z, "天干": gans[i], "五行": G.ZHI_WX[z],
            "六亲": liuqin(palace_wx, z),
            "世应": "世" if i + 1 == g["世位"] else ("应" if i + 1 == g["应位"] else ""),
            "六神": LIUSHEN[day_gan] if i == 0 else None,
            "旬空": z in kong, "月破": z == yuepo,
            "日破": G.LIUCHONG.get(day_zhi) == z,
            # 暗动：静爻被日辰冲（旺相者论暗动，休囚者论日破）——L2，各家权重不同
            "暗动": (G.LIUCHONG.get(day_zhi) == z) and (G.ZHI_WX[z] == G.ZHI_WX[month_zhi]
                                                    or G.WX_SHENG[G.ZHI_WX[month_zhi]] == G.ZHI_WX[z]),
        })
    # 六神自初爻顺排
    order = ["青龙", "朱雀", "勾陈", "腾蛇", "白虎", "玄武"]
    start = order.index(LIUSHEN[day_gan])
    for i, y in enumerate(yaos):
        y["六神"] = order[(start + i) % 6]

    # 伏神：某六亲不上卦时，从本宫首卦同爻位取
    base_lines = TRIGRAM_LINES[g["八宫"]] * 2
    base_lower, base_upper = g["八宫"], g["八宫"]
    base_zhis = list(NAJIA_ZHI[base_lower][0]) + list(NAJIA_ZHI[base_upper][1])
    present = {y["六亲"] for y in yaos}
    fushen = []
    for qin in ["父母", "兄弟", "子孙", "妻财", "官鬼"]:
        if qin in present:
            continue
        for i in range(6):
            if liuqin(palace_wx, base_zhis[i]) == qin:
                fushen.append({"六亲": qin, "爻位": i + 1, "地支": base_zhis[i],
                               "五行": G.ZHI_WX[base_zhis[i]],
                               "飞神": zhis[i], "飞神六亲": liuqin(palace_wx, zhis[i])})
                break

    # 月卦身：以月支起初爻，数至世爻
    guashen = G.ZHI[(G.ZHI.index(month_zhi) + g["世位"] - 1) % 12]

    checks = {
        "六爻齐备": len(yaos) == 6,
        "世应各一且不相邻": sum(1 for y in yaos if y["世应"] == "世") == 1
                          and sum(1 for y in yaos if y["世应"] == "应") == 1
                          and abs(g["世位"] - g["应位"]) == 3,
        "六神自初爻顺排": all(yaos[i]["六神"] == order[(start + i) % 6] for i in range(6)),
        "六亲不外乎五类": all(y["六亲"] in ("父母", "兄弟", "子孙", "妻财", "官鬼")
                          for y in yaos),
        "纳甲地支六位齐备": len(zhis) == 6,
        "世应爻位在1–6内": 1 <= g["世位"] <= 6 and 1 <= g["应位"] <= 6,
    }

    return {**g, "六爻": yaos, "伏神": fushen, "月卦身": guashen,
            "占日": day_gan + day_zhi, "占月": month_zhi,
            "旬空": "".join(kong), "月破": yuepo or "",
            "自检": checks}


def bian_gua(lines: str, moving: list[int]) -> str:
    """动爻取反。moving 为 1-6 的爻位列表；越界或重复一律抛 InputError。

    重复爻位必须报错：同一爻翻两次等于没动，变卦会等于本卦，
    但输出仍会显示两个动爻——这是典型的静默错盘。
    """
    if len(lines) != 6 or set(lines) - {"0", "1"}:
        raise C.InputError(f"爻象必须是 6 位 0/1 字符串（1=阳），收到 {lines!r}")
    seen = set()
    for m in moving:
        if isinstance(m, bool) or not isinstance(m, int) or not 1 <= m <= 6:
            raise C.InputError(f"动爻爻位必须是 1–6 的整数，收到 {m!r}")
        if m in seen:
            raise C.InputError(f"动爻爻位重复：{m} 出现多次（收到 {moving}）。"
                               f"同一爻翻两次等于没动，请只写一次")
        seen.add(m)
    ls = list(lines)
    for m in moving:
        i = m - 1
        ls[i] = "0" if ls[i] == "1" else "1"
    return "".join(ls)


def meihua(y: int, m: int, d: int, hour: int, nums: list[int] | None = None,
           minute: int = 0, lon=None, use_tst: bool = False, tz: float = 8.0,
           lunar: bool = False, leap: bool = False, ambiguous=None, city=None) -> dict:
    """梅花易数：年月日时起卦（或报数起卦）。nums=[上卦数, 下卦数, 动爻数]。"""
    dt, detail = C.resolve_input_time(y, m, d, hour, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst,
                                      ambiguous=ambiguous, city=city)
    s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    lu = s.getLunar()
    if nums:
        if len(nums) != 3:
            raise C.InputError(f"报数起卦需 3 个数字（上卦数、下卦数、动爻数），收到 {nums!r}")
        for v, hi, label in ((nums[0], 8, "上卦数"), (nums[1], 8, "下卦数"),
                             (nums[2], 6, "动爻数")):
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= hi:
                raise C.InputError(f"{label}须在 0–{hi}（0 按满数 {hi} 计），收到 {v!r}；"
                                   f"报数起卦请先自行取余（卦数 ÷8、动爻 ÷6）")
        up_n, low_n, dong = nums[0], nums[1], nums[2]
        src = {"方式": "报数起卦", "原始数字": nums}
    else:
        year_n = ZHI_NUM[lu.getYearZhi()]
        month_n = abs(lu.getMonth())
        day_n = lu.getDay()
        hour_n = ZHI_NUM[lu.getTimeZhi()]
        up_n = (year_n + month_n + day_n) % 8
        low_n = (year_n + month_n + day_n + hour_n) % 8
        dong = (year_n + month_n + day_n + hour_n) % 6
        src = {"方式": "年月日时起卦", "年支数": year_n, "月": month_n, "日": day_n,
               "时支数": hour_n}
    up_n = up_n or 8
    low_n = low_n or 8
    dong = dong or 6
    upper, lower = NUM_XIANTIAN[up_n], NUM_XIANTIAN[low_n]
    lines = TRIGRAM_LINES[lower] + TRIGRAM_LINES[upper]
    main = build_gua(lines)
    hu_lines = lines[1:4] + lines[2:5]
    hu = build_gua(hu_lines)
    bian_lines = bian_gua(lines, [dong])
    bian = build_gua(bian_lines)
    yong = lower if dong <= 3 else upper
    ti = upper if dong <= 3 else lower
    diff = [i + 1 for i in range(6) if lines[i] != bian_lines[i]]
    return {
        "口径声明": {
            "起卦法": "邵康节《梅花易数》年月日时起卦：上卦＝(年支数+月+日)÷8 余数，"
                      "下卦＝(年支数+月+日+时支数)÷8 余数，动爻＝同数÷6 余数；余 0 取满数",
            "先天数": "乾1兑2离3震4巽5坎6艮7坤8（先天八卦序）",
            "时间口径": "标准时（钟表时间，已还原 1986–1991 夏令时）；加 --tst 才改用真太阳时",
        },
        "输入与校正": detail,
        "起卦": src,
        "本卦": {"卦名": main["卦名"], "上卦": upper, "下卦": lower, "爻": lines},
        "互卦": {"卦名": hu["卦名"], "上卦": hu["上卦"], "下卦": hu["下卦"]},
        "变卦": {"卦名": bian["卦名"], "上卦": bian["上卦"], "下卦": bian["下卦"]},
        "动爻": dong,
        "体卦": {"卦": ti, "五行": BAGUA_WX[ti]},
        "用卦": {"卦": yong, "五行": BAGUA_WX[yong]},
        "体用生克": _tiyong(BAGUA_WX[ti], BAGUA_WX[yong]),
        "先天数": XIANTIAN_NUM,
        "自检": {"本卦六爻齐备": len(lines) == 6,
                "动爻在1–6内": 1 <= dong <= 6,
                "变卦仅动爻改变": diff == [dong],
                "体用卦取自上下卦": ti in (upper, lower) and yong in (upper, lower)},
    }


def _tiyong(ti_wx: str, yong_wx: str) -> str:
    if G.WX_SHENG[yong_wx] == ti_wx:
        return "用生体（吉）"
    if G.WX_KE[ti_wx] == yong_wx:
        return "体克用（小吉，迟）"
    if G.WX_SHENG[ti_wx] == yong_wx:
        return "体生用（耗）"
    if G.WX_KE[yong_wx] == ti_wx:
        return "用克体（凶）"
    return "体用比和（吉）"


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["liuyao", "meihua"])
    ap.add_argument("--lines", type=str, default=None)
    ap.add_argument("--moving", type=str, default="")
    ap.add_argument("--date", type=str, required=True)
    ap.add_argument("--hour", type=int, required=True, help="起卦钟点（0-23），必填")
    ap.add_argument("--minute", type=int, default=0)
    ap.add_argument("--nums", type=str, default=None)
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--city", type=str, default=None)
    ap.add_argument("--tz", type=float, default=8.0)
    ap.add_argument("--tst", action="store_true", help="改用真太阳时（须给 --lon 或 --city）")
    ap.add_argument("--lunar", action="store_true", help="输入为农历日期")
    ap.add_argument("--leap", action="store_true", help="农历闰月（须配合 --lunar）")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None)
    a = ap.parse_args()
    try:
        try:
            parts = a.date.replace("/", "-").split("-")
            if len(parts) != 3:
                raise ValueError
            y, m, d = (int(x) for x in parts)
        except ValueError:
            ap.error("--date 格式应为 YYYY-MM-DD（三个整数，用 - 或 / 分隔）")
        dt, detail = C.resolve_input_time(y, m, d, a.hour, a.minute, lunar=a.lunar, leap=a.leap,
                                          lon=a.lon, tz=a.tz, use_tst=a.tst,
                                          ambiguous=a.dst_ambiguous, city=a.city)
        if a.mode == "liuyao":
            if a.nums is not None:
                ap.error("--nums 只用于梅花报数起卦；六爻请用 --lines 与 --moving")
            if not a.lines or len(a.lines) != 6 or set(a.lines) - {"0", "1"}:
                ap.error("--lines 必须是 6 位 0/1 字符串（自初爻到上爻，1=阳）")
            moving = []
            for x in a.moving.split(","):
                if not x.strip():
                    continue
                try:
                    moving.append(int(x))
                except ValueError:
                    ap.error(f"--moving 必须是 1–6 的整数，收到 {x!r}")
            if len(set(moving)) != len(moving):
                ap.error(f"--moving 的爻位重复（收到 {moving}）：同一爻翻两次等于没动，"
                         f"变卦会等于本卦，请只写一次")
            if any(x < 1 or x > 6 for x in moving):
                ap.error("--moving 的爻位必须在 1–6 之间")
            s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
            ec = s.getLunar().getEightChar()
            dg, dz = ec.getDay()[0], ec.getDay()[1]
            mz = ec.getMonth()[1]
            res = zhuang_gua(a.lines, dg, dz, mz)
            res["输入与校正"] = detail
            if moving:
                bl = bian_gua(a.lines, moving)
                res["变卦"] = zhuang_gua(bl, dg, dz, mz)
                res["动爻"] = moving
                res["自检"]["变卦仅动爻改变"] = (
                    [i + 1 for i in range(6) if a.lines[i] != bl[i]] == sorted(moving))
            out = res
        else:
            if a.lines is not None or a.moving:
                ap.error("--lines／--moving 只用于六爻；梅花请用 --nums 或年月日时起卦")
            nums = None
            if a.nums is not None:
                try:
                    nums = [int(x) for x in a.nums.split(",")]
                except ValueError:
                    ap.error("--nums 必须是三个整数：上卦数,下卦数,动爻数")
                if len(nums) != 3:
                    ap.error("--nums 需 3 个数字：上卦数 下卦数 动爻数")
                for v, hi, label in ((nums[0], 8, "上卦数"), (nums[1], 8, "下卦数"),
                                     (nums[2], 6, "动爻数")):
                    if not 0 <= v <= hi:
                        ap.error(f"--nums 的{label}须在 0–{hi}（0 按满数 {hi} 计），收到 {v}；"
                                 f"若为报数起卦，请先自行取余（卦数 ÷8、动爻 ÷6）")
            out = meihua(y, m, d, a.hour, nums, minute=a.minute, lon=a.lon, use_tst=a.tst,
                         tz=a.tz, lunar=a.lunar, leap=a.leap, ambiguous=a.dst_ambiguous,
                         city=a.city)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
