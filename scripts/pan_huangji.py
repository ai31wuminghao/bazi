# -*- coding: utf-8 -*-
"""
皇极经世（邵雍）确定性排盘 —— 元会运世、六十卦配十二会、四正卦闰爻。

【已核对来源（L1）】
  · 《皇极经世绪言》卷一「以元经会」（中华书局聚珍仿宋影印本）
      https://upload.wikimedia.org/wikipedia/commons/0/09/SSID-13003083_%E7%9A%87%E6%A5%B5%E7%B6%93%E4%B8%96%E6%9B%B8%E7%B7%92%E8%A8%80_%E5%86%8A2.pdf
  · 《皇极经世书解》卷一／卷二（识典古籍 SK1578）
      https://www.shidianguji.com/book/SK1578/chapter/1kg1vrfhuyucy
  · 《皇极经世书传》卷二「以会经运」（识典古籍 CADAL02055263）
      https://www.shidianguji.com/book/CADAL02055263/chapter/1l5isultnbsj6
  · 《皇极经世心易发微》（明·杨向春）引朱子先天卦气
      https://www.diancang.xyz/xuanxuewushu/huangjijingshixinyifawei/41953.html
  · 先天六十四卦圆图歌诀（交叉校验卦序）
      https://www.sohu.com/a/413921731_120022133

【口径】
  · 一元＝12 会＝360 运＝4320 世＝129600 年；一会＝30 运＝10800 年；一运＝12 世＝360 年；一世＝30 年。
  · 六十卦（除乾、坤、坎、离四正卦作闰卦）配十二会，每会 5 卦 30 运。
  · 每卦六爻各管 1 运；会之中卦（第三卦）的九三爻为该会前后两节气之分界。
  · 四正卦（离、乾、坎、坤）各统三会，其六爻变卦各主一个节气，共 24 节气。
  · 开物＝寅会之中，丰之九四；闭物＝戌会之中，谦之九三。
  · 用数（开物至闭物）＝8 会 240 运 2880 世 86400 年；交数（开物前）＝75 运 900 世 27000 年。

【不实现】
  · 公元年 → 元／会／运／世 的自动换算：纪年基准（传统以唐尧甲辰年为巳会第 180 运未世）
    与「藏闰」算法各家有异，脚本只给换算规则与卦序，不替用户定基准。
  · 河洛理数卦序（与《皇极经世》原书不同，须分别声明，不得混用）。

用法：
  python pan_huangji.py info                 # 全部常量与十二会总表
  python pan_huangji.py hui 7                # 第七会（午会）详表
  python pan_huangji.py yun 186              # 第 186 运 → 会／卦／爻／节气
  python pan_huangji.py run                  # 四正卦闰爻变卦主节气表
  python pan_huangji.py gua 复               # 查一卦在本体系中的位置
"""
from __future__ import annotations

import argparse
import json

import core_calendar as C

# ---------------- 元会运世 ----------------
YUAN = 1
HUI_PER_YUAN = 12
YUN_PER_HUI = 30
SHI_PER_YUN = 12
NIAN_PER_SHI = 30
YUN_PER_YUAN = HUI_PER_YUAN * YUN_PER_HUI            # 360
SHI_PER_YUAN = YUN_PER_YUAN * SHI_PER_YUN            # 4320
NIAN_PER_YUAN = SHI_PER_YUAN * NIAN_PER_SHI           # 129600
NIAN_PER_HUI = YUN_PER_HUI * SHI_PER_YUN * NIAN_PER_SHI  # 10800
NIAN_PER_YUN = SHI_PER_YUN * NIAN_PER_SHI            # 360

# ---------------- 八卦（爻自下而上，1=阳 0=阴）----------------
BAGUA = {
    "乾": (1, 1, 1), "兑": (1, 1, 0), "离": (1, 0, 1), "震": (1, 0, 0),
    "巽": (0, 1, 1), "坎": (0, 1, 0), "艮": (0, 0, 1), "坤": (0, 0, 0),
}
BAGUA_XIANG = {"乾": "天", "兑": "泽", "离": "火", "震": "雷",
               "巽": "风", "坎": "水", "艮": "山", "坤": "地"}
BAGUA_FAN = {v: k for k, v in BAGUA.items()}

# ---------------- 六十卦配十二会（先天圆图序，去乾坤坎离四正卦）----------------
# 每会 5 卦，格式：(卦名, 下卦, 上卦)
HUI_GUA = [
    {"会": 1, "支": "子", "节气": ["冬至", "小寒"], "卦": [
        ("复", "震", "坤"), ("颐", "震", "艮"), ("屯", "震", "坎"),
        ("益", "震", "巽"), ("震", "震", "震")]},
    {"会": 2, "支": "丑", "节气": ["大寒", "立春"], "卦": [
        ("噬嗑", "震", "离"), ("随", "震", "兑"), ("无妄", "震", "乾"),
        ("明夷", "离", "坤"), ("贲", "离", "艮")]},
    {"会": 3, "支": "寅", "节气": ["雨水", "惊蛰"], "卦": [
        ("既济", "离", "坎"), ("家人", "离", "巽"), ("丰", "离", "震"),
        ("革", "离", "兑"), ("同人", "离", "乾")]},
    {"会": 4, "支": "卯", "节气": ["春分", "清明"], "卦": [
        ("临", "兑", "坤"), ("损", "兑", "艮"), ("节", "兑", "坎"),
        ("中孚", "兑", "巽"), ("归妹", "兑", "震")]},
    {"会": 5, "支": "辰", "节气": ["谷雨", "立夏"], "卦": [
        ("睽", "兑", "离"), ("兑", "兑", "兑"), ("履", "兑", "乾"),
        ("泰", "乾", "坤"), ("大畜", "乾", "艮")]},
    {"会": 6, "支": "巳", "节气": ["小满", "芒种"], "卦": [
        ("需", "乾", "坎"), ("小畜", "乾", "巽"), ("大壮", "乾", "震"),
        ("大有", "乾", "离"), ("夬", "乾", "兑")]},
    {"会": 7, "支": "午", "节气": ["夏至", "小暑"], "卦": [
        ("姤", "巽", "乾"), ("大过", "巽", "兑"), ("鼎", "巽", "离"),
        ("恒", "巽", "震"), ("巽", "巽", "巽")]},
    {"会": 8, "支": "未", "节气": ["大暑", "立秋"], "卦": [
        ("井", "巽", "坎"), ("蛊", "巽", "艮"), ("升", "巽", "坤"),
        ("讼", "坎", "乾"), ("困", "坎", "兑")]},
    {"会": 9, "支": "申", "节气": ["处暑", "白露"], "卦": [
        ("未济", "坎", "离"), ("解", "坎", "震"), ("涣", "坎", "巽"),
        ("蒙", "坎", "艮"), ("师", "坎", "坤")]},
    {"会": 10, "支": "酉", "节气": ["秋分", "寒露"], "卦": [
        ("遁", "艮", "乾"), ("咸", "艮", "兑"), ("旅", "艮", "离"),
        ("小过", "艮", "震"), ("渐", "艮", "巽")]},
    {"会": 11, "支": "戌", "节气": ["霜降", "立冬"], "卦": [
        ("蹇", "艮", "坎"), ("艮", "艮", "艮"), ("谦", "艮", "坤"),
        ("否", "坤", "乾"), ("萃", "坤", "兑")]},
    {"会": 12, "支": "亥", "节气": ["小雪", "大雪"], "卦": [
        ("晋", "坤", "离"), ("豫", "坤", "震"), ("观", "坤", "巽"),
        ("比", "坤", "坎"), ("剥", "坤", "艮")]},
]
GUA_NAME2POS = {}
for _h in HUI_GUA:
    for _i, (_n, _x, _s) in enumerate(_h["卦"]):
        GUA_NAME2POS[_n] = (_h["会"], _i + 1, _x, _s)

# ---------------- 四正卦闰爻（各统三会，六爻变卦各主一节气）----------------
# 格式：正卦 → [(爻位名, 爻序(1-6), 变卦名, 主节气)]
RUN_YAO = {
    "离": {"统会": [1, 2, 3], "爻": [
        ("初九", 1, "旅", "冬至"), ("六二", 2, "大有", "小寒"),
        ("九三", 3, "噬嗑", "大寒"), ("九四", 4, "贲", "立春"),
        ("六五", 5, "同人", "雨水"), ("上九", 6, "丰", "惊蛰")]},
    "乾": {"统会": [4, 5, 6], "爻": [
        ("初九", 1, "姤", "春分"), ("九二", 2, "同人", "清明"),
        ("九三", 3, "履", "谷雨"), ("九四", 4, "小畜", "立夏"),
        ("九五", 5, "大有", "小满"), ("上九", 6, "夬", "芒种")]},
    "坎": {"统会": [7, 8, 9], "爻": [
        ("初六", 1, "节", "夏至"), ("九二", 2, "比", "小暑"),
        ("六三", 3, "井", "大暑"), ("六四", 4, "困", "立秋"),
        ("九五", 5, "师", "处暑"), ("上六", 6, "涣", "白露")]},
    "坤": {"统会": [10, 11, 12], "爻": [
        ("初六", 1, "复", "秋分"), ("六二", 2, "师", "寒露"),
        ("六三", 3, "谦", "霜降"), ("六四", 4, "豫", "立冬"),
        ("六五", 5, "比", "小雪"), ("上六", 6, "剥", "大雪")]},
}
ZHENG_GUA = ["离", "乾", "坎", "坤"]

# ---------------- 开物／闭物 ----------------
KAIWU = {"会": 3, "支": "寅", "卦": "丰", "爻": "九四", "运": 76,
         "说明": "寅会之中，丰之九四（星己卯七十六）"}
BIWU = {"会": 11, "支": "戌", "卦": "谦", "爻": "九三", "运": 315,
        "说明": "戌会之中，谦之九三（星戊三百一十五）"}
YONGSHU = {"会数": 8, "运数": 240, "世数": 2880, "年数": 86400,
           "说明": "开物至闭物为全会者七、半会者二，合八会；通闰数 256 爻"}
JIAOSHU = {"运数": 75, "世数": 900, "年数": 27000,
           "说明": "开物前：子丑二会及寅会之半"}

# 爻位名（阳爻称九、阴爻称六）
_YAO_NAME_YANG = ["初九", "九二", "九三", "九四", "九五", "上九"]
_YAO_NAME_YIN = ["初六", "六二", "六三", "六四", "六五", "上六"]


def liuyao(xia: str, shang: str) -> tuple[int, ...]:
    """由下卦、上卦得六爻（自下而上）。"""
    return BAGUA[xia] + BAGUA[shang]


def yao_names(yao: tuple[int, ...]) -> list[str]:
    return [(_YAO_NAME_YANG[i] if v else _YAO_NAME_YIN[i]) for i, v in enumerate(yao)]


def bian_gua(yao: tuple[int, ...], idx: int) -> tuple[str, str]:
    """第 idx 爻（1-6，自下而上）动变出之卦，返回 (下卦, 上卦)。"""
    y = list(yao)
    y[idx - 1] = 1 - y[idx - 1]
    x = BAGUA_FAN[tuple(y[0:3])] if tuple(y[0:3]) in BAGUA_FAN else None
    s = BAGUA_FAN[tuple(y[3:6])] if tuple(y[3:6]) in BAGUA_FAN else None
    if x is None or s is None:
        raise ValueError("非法卦象")
    return x, s


def gua_fullname(name: str, xia: str, shang: str) -> str:
    if xia == shang:
        return f"{BAGUA_XIANG[xia]}为{BAGUA_XIANG[xia]}（{name}）"
    return f"{BAGUA_XIANG[shang]}{BAGUA_XIANG[xia]}{name}"


def hui_info(hui: int) -> dict:
    """第 hui 会（1=子会）详表。"""
    if isinstance(hui, bool) or not isinstance(hui, int) or not 1 <= hui <= 12:
        raise C.InputError(f"会号须为 1–12 的整数，收到 {hui!r}")
    h = HUI_GUA[hui - 1]
    yun0 = (hui - 1) * YUN_PER_HUI + 1
    shi0 = (hui - 1) * YUN_PER_HUI * SHI_PER_YUN + 1
    guas = []
    for i, (name, xia, shang) in enumerate(h["卦"]):
        y = liuyao(xia, shang)
        guas.append({
            "序": i + 1, "卦": name, "全名": gua_fullname(name, xia, shang),
            "下卦": xia, "上卦": shang, "六爻": "".join(str(v) for v in y),
            "爻名": yao_names(y),
            "起运": yun0 + i * 6, "止运": yun0 + i * 6 + 5,
            "年数": 6 * NIAN_PER_YUN,
        })
    return {
        "会": hui, "支": h["支"],
        "节气": h["节气"],
        "起运": yun0, "止运": yun0 + YUN_PER_HUI - 1,
        "起世": shi0, "止世": shi0 + YUN_PER_HUI * SHI_PER_YUN - 1,
        "年数": NIAN_PER_HUI,
        "中卦": guas[2]["卦"],
        "分界": f"{guas[2]['卦']}九三为界：前 15 运主{h['节气'][0]}，后 15 运主{h['节气'][1]}",
        "五卦": guas,
        "闰卦": [k for k, v in RUN_YAO.items() if hui in v["统会"]],
        "自检": {
            "五卦起止运连续覆盖本会": [g["起运"] for g in guas] == [yun0 + i * 6 for i in range(5)]
                                  and guas[-1]["止运"] == yun0 + YUN_PER_HUI - 1,
            "卦名与上下卦反查一致": all(GUA_NAME2POS[g["卦"]][2] == g["下卦"]
                                  and GUA_NAME2POS[g["卦"]][3] == g["上卦"] for g in guas),
            "每卦六爻齐备": all(len(g["六爻"]) == 6 for g in guas),
        },
    }


def yun_info(yun: int) -> dict:
    """第 yun 运（1–360）→ 会／卦／爻／节气／世。"""
    if isinstance(yun, bool) or not isinstance(yun, int) or not 1 <= yun <= YUN_PER_YUAN:
        raise C.InputError(f"运号须为 1–{YUN_PER_YUAN} 的整数，收到 {yun!r}")
    hui = (yun - 1) // YUN_PER_HUI + 1
    h = HUI_GUA[hui - 1]
    off = (yun - 1) % YUN_PER_HUI            # 0..29
    gi = off // 6                            # 0..4
    yi = off % 6 + 1                         # 1..6
    name, xia, shang = h["卦"][gi]
    y = liuyao(xia, shang)
    jq = h["节气"][0] if off < 15 else h["节气"][1]
    shi0 = (yun - 1) * SHI_PER_YUN + 1
    return {
        "运": yun, "会": hui, "支": h["支"],
        "卦序": gi + 1, "卦": name, "全名": gua_fullname(name, xia, shang),
        "爻序": yi, "爻名": yao_names(y)[yi - 1],
        "节气": jq,
        "起世": shi0, "止世": shi0 + SHI_PER_YUN - 1,
        "年数": NIAN_PER_YUN,
        "说明": "一爻管一运（12 世 360 年）；会之中卦九三为前后两节气分界",
        "自检": {
            "会号在1–12内": 1 <= hui <= 12,
            "爻序在1–6内": 1 <= yi <= 6,
            "起世与运号一致": shi0 == (yun - 1) * SHI_PER_YUN + 1,
            "卦名与上下卦反查一致": GUA_NAME2POS[name][2] == xia and GUA_NAME2POS[name][3] == shang,
            "节气取自本会两节气": jq in h["节气"],
        },
    }


def run_table() -> dict:
    """四正卦闰爻变卦主节气表（并由爻变算法反算校验）。"""
    out = {}
    for zg, v in RUN_YAO.items():
        y = liuyao(zg, zg)
        rows = []
        for yname, idx, bian, jq in v["爻"]:
            x, s = bian_gua(y, idx)
            _, gx, gs = HUI_GUA_BY_NAME(bian)[0]
            ok = (x, s) == (gx, gs)
            rows.append({"爻": yname, "爻序": idx, "变卦": bian,
                         "变卦全名": gua_fullname(bian, x, s),
                         "主节气": jq, "爻变反算一致": ok})
        out[zg] = {"统会": v["统会"],
                   "统会支": [HUI_GUA[i - 1]["支"] for i in v["统会"]],
                   "六爻": rows}
    all_rows = [r for v in out.values() for r in v["六爻"]]
    out["自检"] = {
        "四正卦齐备": sorted(k for k in out if k != "自检") == sorted(ZHENG_GUA),
        "四正卦共24爻": len(all_rows) == 24,
        "爻变反算全部一致": all(r["爻变反算一致"] for r in all_rows),
        "24节气无重复": len({r["主节气"] for r in all_rows}) == 24,
    }
    return out


def HUI_GUA_BY_NAME(name: str):
    """返回 [(卦名, 下卦, 上卦)]（用于反查）。"""
    hui, idx, xia, shang = GUA_NAME2POS[name]
    return [(name, xia, shang)]


def gua_info(name: str) -> dict:
    if name not in GUA_NAME2POS:
        raise C.InputError(f"卦名「{name}」不在六十卦（配十二会者）中；"
                           f"乾、坤、坎、离为四正卦，作闰卦不入六十卦。"
                           f"可用卦名：{'、'.join(sorted(GUA_NAME2POS))}")
    hui, idx, xia, shang = GUA_NAME2POS[name]
    h = HUI_GUA[hui - 1]
    y = liuyao(xia, shang)
    yun0 = (hui - 1) * YUN_PER_HUI + (idx - 1) * 6 + 1
    return {
        "卦": name, "全名": gua_fullname(name, xia, shang),
        "下卦": xia, "上卦": shang, "六爻": "".join(str(v) for v in y),
        "爻名": yao_names(y),
        "会": hui, "支": h["支"], "会内序": idx,
        "起运": yun0, "止运": yun0 + 5, "年数": 6 * NIAN_PER_YUN,
        "是否中卦": idx == 3,
        "自检": {
            "卦名与上下卦反查一致": GUA_NAME2POS[name][2] == xia and GUA_NAME2POS[name][3] == shang,
            "起运落在本会范围内": (hui - 1) * YUN_PER_HUI + 1 <= yun0 <= hui * YUN_PER_HUI,
            "六爻齐备": len(y) == 6,
        },
    }


def info() -> dict:
    return {
        "口径声明": {
            "换算": f"1 元＝{HUI_PER_YUAN} 会＝{YUN_PER_YUAN} 运＝{SHI_PER_YUAN} 世＝{NIAN_PER_YUAN} 年；"
                    f"1 会＝{YUN_PER_HUI} 运＝{NIAN_PER_HUI} 年；1 运＝{SHI_PER_YUN} 世＝{NIAN_PER_YUN} 年；1 世＝{NIAN_PER_SHI} 年",
            "配卦": "六十卦（除乾、坤、坎、离四正卦作闰卦）配十二会，每会 5 卦 30 运；每卦六爻各管 1 运",
            "分界": "会之中卦（第三卦）九三为界：前 15 运主第一节气，后 15 运主第二节气",
            "闰卦": "离统子丑寅、乾统卯辰巳、坎统午未申、坤统酉戌亥；四正卦六爻变卦各主一节气，共 24 节气",
            "开物闭物": f"开物＝{KAIWU['说明']}；闭物＝{BIWU['说明']}",
            "用数交数": f"用数＝{YONGSHU['会数']} 会 {YONGSHU['运数']} 运 {YONGSHU['世数']} 世 {YONGSHU['年数']} 年；"
                        f"交数＝{JIAOSHU['运数']} 运 {JIAOSHU['世数']} 世 {JIAOSHU['年数']} 年",
            "来源": "《皇极经世绪言》卷一（中华书局聚珍仿宋影印）、《皇极经世书解》卷一/卷二、《皇极经世书传》卷二、"
                    "《皇极经世心易发微》引朱子先天卦气、先天六十四卦圆图歌诀",
            "不实现": "公元年→元/会/运/世自动换算（纪年基准与藏闰各家有异，须声明）；河洛理数卦序（与原书不同，不得混用）",
        },
        "元会运世": {"元": YUAN, "会": HUI_PER_YUAN, "运": YUN_PER_YUAN,
                     "世": SHI_PER_YUAN, "年": NIAN_PER_YUAN},
        "十二会总表": [{"会": h["会"], "支": h["支"], "节气": h["节气"],
                        "五卦": [g[0] for g in h["卦"]],
                        "起运": (h["会"] - 1) * YUN_PER_HUI + 1,
                        "起世": (h["会"] - 1) * YUN_PER_HUI * SHI_PER_YUN + 1,
                        "闰卦": [k for k, v in RUN_YAO.items() if h["会"] in v["统会"]]}
                       for h in HUI_GUA],
        "开物": KAIWU, "闭物": BIWU, "用数": YONGSHU, "交数": JIAOSHU,
        "自检": {
            "元会运世换算自洽": (NIAN_PER_YUAN == HUI_PER_YUAN * NIAN_PER_HUI
                              == YUN_PER_YUAN * NIAN_PER_YUN
                              == SHI_PER_YUAN * NIAN_PER_SHI),
            "十二会齐备": len(HUI_GUA) == HUI_PER_YUAN,
            "十二会共60卦": sum(len(h["卦"]) for h in HUI_GUA) == 60,
            "用数=8会240运86400年": (YONGSHU["会数"], YONGSHU["运数"], YONGSHU["年数"])
                                == (8, 240, 86400),
        },
    }


def selftest() -> dict:
    ok = {}
    ok["换算 1元=129600年"] = NIAN_PER_YUAN == 129600
    ok["换算 1会=10800年"] = NIAN_PER_HUI == 10800
    ok["换算 1运=360年"] = NIAN_PER_YUN == 360
    ok["换算 1世=30年"] = NIAN_PER_SHI == 30
    ok["十二会各5卦"] = all(len(h["卦"]) == 5 for h in HUI_GUA)
    ok["六十卦无重复"] = len(GUA_NAME2POS) == 60
    ok["四正卦不入六十卦"] = all(z not in GUA_NAME2POS for z in ZHENG_GUA)
    ok["六十卦下卦序列=震离兑乾巽坎艮坤"] = \
        [GUA_NAME2POS[g[0]][2] for h in HUI_GUA for g in h["卦"]][:5] == ["震"] * 5 and \
        GUA_NAME2POS["明夷"][2] == "离" and GUA_NAME2POS["临"][2] == "兑" and \
        GUA_NAME2POS["泰"][2] == "乾" and GUA_NAME2POS["姤"][2] == "巽" and \
        GUA_NAME2POS["讼"][2] == "坎" and GUA_NAME2POS["遁"][2] == "艮" and \
        GUA_NAME2POS["否"][2] == "坤"
    # 圆图下卦八段卦数：震8 离7 兑8 乾7 巽8 坎7 艮8 坤7（离乾坎坤各少一正卦）＝60
    from collections import Counter
    c = Counter(GUA_NAME2POS[g[0]][2] for h in HUI_GUA for g in h["卦"])
    got_cnt = (c["震"], c["离"], c["兑"], c["乾"],
               c["巽"], c["坎"], c["艮"], c["坤"])
    ok["圆图下卦 震8离7兑8乾7巽8坎7艮8坤7=60"] = (
        got_cnt == (8, 7, 8, 7, 8, 7, 8, 7) and sum(c.values()) == 60)
    # 会起运／起世
    ok["巳会起运151 起世1801"] = hui_info(6)["起运"] == 151 and hui_info(6)["起世"] == 1801
    ok["午会起运181 起世2161"] = hui_info(7)["起运"] == 181 and hui_info(7)["起世"] == 2161
    ok["亥会起运331 起世3961"] = hui_info(12)["起运"] == 331 and hui_info(12)["起世"] == 3961
    # 闰卦爻变反算
    rt = run_table()
    ok["四正卦24爻变卦全部反算一致"] = all(
        r["爻变反算一致"] for z in ZHENG_GUA for r in rt[z]["六爻"])
    ok["四正卦24节气齐备无重复"] = \
        len({r["主节气"] for z in ZHENG_GUA for r in rt[z]["六爻"]}) == 24
    # 运→卦
    y = yun_info(186)
    ok["第186运=午会姤上九"] = y["会"] == 7 and y["卦"] == "姤" and y["爻名"] == "上九"
    y = yun_info(196)
    ok["第196运=午会鼎九四"] = y["会"] == 7 and y["卦"] == "鼎" and y["爻名"] == "九四"
    y = yun_info(15)
    ok["第15运=子会屯六三"] = y["会"] == 1 and y["卦"] == "屯" and y["爻名"] == "六三"
    y = yun_info(28)
    ok["第28运=子会震九四"] = y["会"] == 1 and y["卦"] == "震" and y["爻名"] == "九四"
    ok["第15运主冬至（前15运）"] = yun_info(15)["节气"] == "冬至"
    ok["第16运主小寒（后15运）"] = yun_info(16)["节气"] == "小寒"
    # 开物闭物定位
    ok["开物=寅会丰九四"] = KAIWU["会"] == 3 and KAIWU["卦"] == "丰" and \
        yun_info(KAIWU["运"])["卦"] == "丰"
    ok["闭物=戌会谦九三"] = BIWU["会"] == 11 and BIWU["卦"] == "谦" and \
        yun_info(BIWU["运"])["卦"] == "谦"
    ok["用数=8会240运86400年"] = (YONGSHU["会数"], YONGSHU["运数"], YONGSHU["年数"]) == (8, 240, 86400)
    return {"自检": ok, "全部通过": all(ok.values())}


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["info", "hui", "yun", "run", "gua", "selftest"])
    ap.add_argument("arg", nargs="?")
    a = ap.parse_args()

    # 需要 / 不需要参数的模式：多传、少传都报错，不静默忽略
    NEED_ARG = {"hui": True, "yun": True, "gua": True,
                "info": False, "run": False, "selftest": False}
    if NEED_ARG[a.mode] and a.arg is None:
        ap.error(f"{a.mode} 需要 1 个参数（{'会号 1–12' if a.mode == 'hui' else '运号 1–360' if a.mode == 'yun' else '卦名'}）")
    if not NEED_ARG[a.mode] and a.arg is not None:
        ap.error(f"{a.mode} 不接受参数，收到 {a.arg!r}")

    try:
        if a.mode == "info":
            out = info()
        elif a.mode == "hui":
            try:
                n = int(a.arg)
            except ValueError:
                ap.error(f"会号必须是 1–12 的整数，收到 {a.arg!r}")
            out = hui_info(n)
        elif a.mode == "yun":
            try:
                n = int(a.arg)
            except ValueError:
                ap.error(f"运号必须是 1–360 的整数，收到 {a.arg!r}")
            out = yun_info(n)
        elif a.mode == "run":
            out = run_table()
        elif a.mode == "gua":
            out = gua_info(a.arg)
        else:
            out = selftest()
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
