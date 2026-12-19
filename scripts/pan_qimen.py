# -*- coding: utf-8 -*-
"""
奇门遁甲排局（确定性计算层）。
默认：时家转盘奇门 ＋ 拆补法定局；置闰法、飞盘为备选（须声明）。
用法：
  python pan_qimen.py 2026 12 17 10 [--lon 104.07] [--method chabu|zhirun]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta

import core_ganzhi as G
import core_calendar as C

GONG_NAME = {1: "坎一", 2: "坤二", 3: "震三", 4: "巽四", 5: "中五",
             6: "乾六", 7: "兑七", 8: "艮八", 9: "离九"}
GONG_FANG = {1: "正北", 2: "西南", 3: "正东", 4: "东南", 5: "中宫",
             6: "西北", 7: "正西", 8: "东北", 9: "正南"}
GONG_WX = {1: "水", 2: "土", 3: "木", 4: "木", 5: "土", 6: "金", 7: "金", 8: "土", 9: "火"}
RING = [1, 8, 3, 4, 9, 2, 7, 6]              # 八宫环形序（自坎一顺时针）
STAR = {1: "天蓬", 8: "天任", 3: "天冲", 4: "天辅", 9: "天英", 2: "天芮", 7: "天柱", 6: "天心"}
DOOR = {1: "休门", 8: "生门", 3: "伤门", 4: "杜门", 9: "景门", 2: "死门", 7: "惊门", 6: "开门"}
BASHEN = ["值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]
STAR_WX = {"天蓬": "水", "天任": "土", "天冲": "木", "天辅": "木", "天英": "火",
           "天芮": "土", "天柱": "金", "天心": "金"}
DOOR_WX = {"休门": "水", "生门": "土", "伤门": "木", "杜门": "木", "景门": "火",
           "死门": "土", "惊门": "金", "开门": "金"}

JIEQI_LIST = ["立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种", "夏至",
              "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪",
              "大雪", "冬至", "小寒", "大寒"]
JU = {  # 节气 -> (上元, 中元, 下元)
    "冬至": (1, 7, 4), "惊蛰": (1, 7, 4), "小寒": (2, 8, 5), "大寒": (3, 9, 6),
    "春分": (3, 9, 6), "立春": (8, 5, 2), "雨水": (9, 6, 3), "清明": (4, 1, 7),
    "立夏": (4, 1, 7), "谷雨": (5, 2, 8), "小满": (5, 2, 8), "芒种": (6, 3, 9),
    "夏至": (9, 3, 6), "白露": (9, 3, 6), "小暑": (8, 2, 5), "大暑": (7, 1, 4),
    "秋分": (7, 1, 4), "立秋": (2, 5, 8), "处暑": (1, 7, 4), "寒露": (6, 9, 3),
    "立冬": (6, 9, 3), "霜降": (5, 8, 2), "小雪": (4, 7, 1), "大雪": (4, 7, 1),
}
XUNSHOU_LIUYI = {"甲子": "戊", "甲戌": "己", "甲申": "庚", "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}
JIXING = {"戊": 3, "己": 2, "庚": 8, "辛": 9, "壬": 4, "癸": 4}
YIMA = {"申": "寅", "子": "寅", "辰": "寅", "寅": "申", "午": "申", "戌": "申",
        "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}
ZHI_GONG = {"子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
            "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6}

SHIGAN_KEYING = {  # 《奇门遁甲秘笈大全》十干克应（81 格）
    ("戊", "戊"): "伏吟", ("戊", "乙"): "青龙合灵", ("戊", "丙"): "青龙返首",
    ("戊", "丁"): "青龙耀明", ("戊", "己"): "贵人入狱", ("戊", "庚"): "值符飞宫",
    ("戊", "辛"): "青龙折足", ("戊", "壬"): "青龙入天牢", ("戊", "癸"): "青龙华盖",
    ("乙", "戊"): "利阴害阳", ("乙", "乙"): "日奇伏吟", ("乙", "丙"): "奇仪顺遂",
    ("乙", "丁"): "奇仪相佐", ("乙", "己"): "日奇入雾", ("乙", "庚"): "日奇被刑",
    ("乙", "辛"): "青龙逃走", ("乙", "壬"): "日奇入地", ("乙", "癸"): "华盖逢星",
    ("丙", "戊"): "飞鸟跌穴", ("丙", "乙"): "日月并行", ("丙", "丙"): "月奇孛师",
    ("丙", "丁"): "月奇朱雀", ("丙", "己"): "太孛入刑", ("丙", "庚"): "荧入太白",
    ("丙", "辛"): "谋事就成", ("丙", "壬"): "火入天罗", ("丙", "癸"): "华盖孛师",
    ("丁", "戊"): "青龙转光", ("丁", "乙"): "人遁", ("丁", "丙"): "星随月转",
    ("丁", "丁"): "奇入太阴", ("丁", "己"): "火入勾陈", ("丁", "庚"): "年月日时格",
    ("丁", "辛"): "朱雀入狱", ("丁", "壬"): "五神互合", ("丁", "癸"): "朱雀投江",
    ("己", "戊"): "犬遇青龙", ("己", "乙"): "墓神不明", ("己", "丙"): "火孛地户",
    ("己", "丁"): "朱雀入墓", ("己", "己"): "地户逢鬼", ("己", "庚"): "刑格",
    ("己", "辛"): "游魂入墓", ("己", "壬"): "地网高张", ("己", "癸"): "地刑玄武",
    ("庚", "戊"): "太白天乙伏宫", ("庚", "乙"): "太白蓬星", ("庚", "丙"): "太白入荧",
    ("庚", "丁"): "亭亭之格", ("庚", "己"): "刑格", ("庚", "庚"): "太白同宫",
    ("庚", "辛"): "白虎干格", ("庚", "壬"): "远行失迷道路", ("庚", "癸"): "大格",
    ("辛", "戊"): "困龙被伤", ("辛", "乙"): "白虎猖狂", ("辛", "丙"): "干合孛师",
    ("辛", "丁"): "狱神得奇", ("辛", "己"): "入狱自刑", ("辛", "庚"): "白虎出力",
    ("辛", "辛"): "伏吟天庭", ("辛", "壬"): "凶蛇入狱", ("辛", "癸"): "天牢华盖",
    ("壬", "戊"): "小蛇化龙", ("壬", "乙"): "小蛇", ("壬", "丙"): "水蛇入火",
    ("壬", "丁"): "干合蛇刑", ("壬", "己"): "凶蛇入狱", ("壬", "庚"): "太白擒蛇",
    ("壬", "辛"): "螣蛇相缠", ("壬", "壬"): "蛇入地罗", ("壬", "癸"): "幼女奸淫",
    ("癸", "戊"): "天乙会合", ("癸", "乙"): "华盖蓬星", ("癸", "丙"): "华盖孛师",
    ("癸", "丁"): "螣蛇妖矫", ("癸", "己"): "华盖地户", ("癸", "庚"): "太白入网",
    ("癸", "辛"): "网盖天牢", ("癸", "壬"): "复见螣蛇", ("癸", "癸"): "天网四张",
}


def current_jieqi(dt: datetime) -> tuple[str, datetime]:
    """返回已交的最新节气（节或气）及其交节时刻。"""
    s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    l = s.getLunar()
    cands = [l.getPrevJie(), l.getPrevQi()]
    best = max(cands, key=lambda x: x.getSolar().toYmdHms())
    return best.getName(), datetime.strptime(best.getSolar().toYmdHms(), "%Y-%m-%d %H:%M:%S")


def futou(jieqi_dt: datetime) -> str:
    """拆补法符头：交节日当天或之前最近的甲/己日。"""
    d = jieqi_dt.date()
    for i in range(10):
        dd = d - timedelta(days=i)
        gz = C.day_ganzhi(dd.year, dd.month, dd.day)
        if gz[0] in ("甲", "己"):
            return gz
    raise RuntimeError("未找到符头")


def sanyuan(futou_gz: str) -> str:
    z = futou_gz[1]
    if z in ("子", "午", "卯", "酉"):
        return "上元"
    if z in ("寅", "申", "巳", "亥"):
        return "中元"
    return "下元"


def build(y, m, d, h, minute=0, lon=None, method="chabu", use_tst=False, tz=8.0,
          lunar=False, leap=False, ambiguous=None, city=None):
    if method != "chabu":
        raise C.InputError(f"定局法 {method!r} 未实现：本脚本只实现了拆补法，"
                           f"置闰法（超神接气）需另行实现，"
                           f"请改用 --method chabu 或先自行换算局数")
    dt, detail = C.resolve_input_time(y, m, d, h, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst,
                                      ambiguous=ambiguous, city=city)

    jq_name, jq_dt = current_jieqi(dt)
    idx = JIEQI_LIST.index(jq_name)
    yang = idx >= 21 or idx < 9   # 冬至(index 21) 起至 夏至(index 9) 前为阳遁

    ft = futou(jq_dt)
    sy = sanyuan(ft)
    ju = JU[jq_name][{"上元": 0, "中元": 1, "下元": 2}[sy]]

    # 地盘三奇六仪
    seq = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]
    dipan = {}
    for i, g in enumerate(seq):
        if yang:
            gong = (ju - 1 + i) % 9 + 1
        else:
            gong = (ju - 1 - i) % 9 + 1
        dipan[gong] = g

    # 时辰干支
    s = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    ec = s.getLunar().getEightChar()
    shi_gz = ec.getTime()
    day_gz = ec.getDay()
    month_zhi = ec.getMonth()[1]
    shi_idx = G.jiazi_index(shi_gz[0], shi_gz[1])
    xun_start_idx = shi_idx - (shi_idx % 10)
    xun_head = G.jiazi_at(xun_start_idx)
    liuyi = XUNSHOU_LIUYI[xun_head]

    P = [k for k, v in dipan.items() if v == liuyi][0]
    if P == 5:
        P = 2
    shi_gan = shi_gz[0]
    if shi_gan == "甲":
        shi_gan = liuyi
    Q = [k for k, v in dipan.items() if v == shi_gan]
    Q = Q[0] if Q else 5
    if Q == 5:
        Q = 2

    shift = RING.index(Q) - RING.index(P)
    tianpan_gan, tianpan_star = {}, {}
    for gong in RING:
        src = RING[(RING.index(gong) - shift) % 8]
        tianpan_gan[gong] = dipan.get(src, "")
        tianpan_star[gong] = STAR[src]

    # 值使门：自旬首宫按九宫（洛书数序）飞布
    k = shi_idx - xun_start_idx + 1
    path = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    si = path.index(P)
    mi = (si + (k - 1)) % 9 if yang else (si - (k - 1)) % 9
    men_gong = path[mi]
    if men_gong == 5:
        men_gong = 2
    # 八门随值使门整体转盘（环形序不变）
    d_shift = RING.index(men_gong) - RING.index(P)
    door_at = {}
    for gong in RING:
        src = RING[(RING.index(gong) - d_shift) % 8]
        door_at[gong] = DOOR[src]

    # 八神
    bashen = {}
    qi = RING.index(Q)
    for i, name in enumerate(BASHEN):
        pos = (qi + i) % 8 if yang else (qi - i) % 8
        bashen[RING[pos]] = name

    # 标注
    kong = G.xunkong(shi_gz[0], shi_gz[1])
    ma_zhi = YIMA[shi_gz[1]]
    ma_gong = ZHI_GONG[ma_zhi]
    palaces = []
    for gong in [1, 8, 3, 4, 9, 2, 7, 6]:
        dp = dipan.get(gong, "")
        tp = tianpan_gan.get(gong, "")
        door = door_at.get(gong)
        palaces.append({
            "宫": GONG_NAME[gong], "方位": GONG_FANG[gong], "宫五行": GONG_WX[gong],
            "地盘干": dp, "天盘干": tp,
            "九星": tianpan_star.get(gong), "八门": door,
            "八神": bashen.get(gong),
            "十干克应": SHIGAN_KEYING.get((tp, dp), "") if tp and dp else "",
            "击刑": (JIXING.get(tp) == gong) if tp else False,
            "门迫": (G.WX_KE[DOOR_WX[door]] == GONG_WX[gong]) if door else False,
            "空亡": gong in [ZHI_GONG[z] for z in kong if z in ZHI_GONG],
            "马星": gong == ma_gong,
        })

    doors = [p["八门"] for p in palaces if p.get("八门")]
    stars = [p["九星"] for p in palaces if p.get("九星")]
    shens = [p["八神"] for p in palaces if p.get("八神")]
    checks = {
        "八门八宫齐备且不重复": len(doors) == 8 and len(set(doors)) == 8,
        "九星八宫齐备且不重复（中五宫寄坤二，不列九星）": len(stars) == 8 and len(set(stars)) == 8,
        "八神八宫齐备且不重复": len(shens) == 8 and len(set(shens)) == 8,
        "值符原宫=旬首六仪地盘宫": dipan.get(P) == liuyi or (P == 2 and dipan.get(5) == liuyi),
        "地盘戊落局数宫": dipan.get(ju) == "戊",
        "值使落宫不在中五宫": men_gong != 5,
    }

    return {
        "口径声明": {
            "排盘法": "时家转盘奇门",
            "定局法": "拆补法（置闰法未实现，--method zhirun 会直接报错而非输出拆补盘面）",
            "阴阳遁": "冬至后至夏至前为阳遁；夏至后至冬至前为阴遁（按交节实际时刻）",
            "三元": "符头＝交节日当天或之前最近的甲/己日；子午卯酉上元、寅申巳亥中元、辰戌丑未下元",
            "中宫": "中五宫寄坤二",
            "八神": "值符、腾蛇、太阴、六合、白虎、玄武、九地、九天（白虎/勾陈、玄武/朱雀有派别差异）",
            "入墓": "奇仪入墓各派分歧大，本脚本不自动标注，须查《统宗》核对",
            "时间口径": "标准时（钟表时间，已还原 1986–1991 夏令时）；加 --tst 才改用真太阳时",
        },
        "输入与校正": detail,
        "节气": {"名称": jq_name, "交节时刻": jq_dt.strftime("%Y-%m-%d %H:%M:%S")},
        "阴阳遁": "阳遁" if yang else "阴遁",
        "符头": ft, "三元": sy, "局数": f"{'阳' if yang else '阴'}遁{ju}局",
        "时辰": {"干支": shi_gz, "旬首": xun_head, "旬首六仪": liuyi},
        "值符": {"星": STAR[P], "原宫": GONG_NAME[P]},
        "值使": {"门": DOOR[P], "落宫": GONG_NAME[men_gong]},
        "九宫": palaces,
        "全局标注": {"旬空": "".join(kong), "马星": f"{ma_zhi}（{GONG_NAME[ma_gong]}）"},
        "自检": checks,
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
    ap.add_argument("--method", choices=["chabu"], default="chabu",
                    help="定局法：仅实现拆补法；置闰法未实现")
    a = ap.parse_args()
    try:
        out = build(a.year, a.month, a.day, a.hour, a.minute, a.lon, a.method,
                    use_tst=a.tst, tz=a.tz, lunar=a.lunar, leap=a.leap,
                    ambiguous=a.dst_ambiguous, city=a.city)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
