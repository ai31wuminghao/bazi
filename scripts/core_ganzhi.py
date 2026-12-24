# -*- coding: utf-8 -*-
"""
干支与命理基础表（唯一数据源）。
所有排盘脚本必须从这里取表，禁止各自硬编码。
口径声明写在各表 docstring 里，输出时随盘面一并记录。
"""
from __future__ import annotations

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"

GAN_WX = dict(zip(GAN, "木木火火土土金金水水"))
ZHI_WX = dict(zip(ZHI, "水土木木土火火土金金土水"))
GAN_YY = {g: ("阳" if i % 2 == 0 else "阴") for i, g in enumerate(GAN)}
ZHI_YY = {z: ("阳" if i % 2 == 0 else "阴") for i, z in enumerate(ZHI)}

WX_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}   # 生
WX_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}      # 克

# ---------------------------------------------------------------- 藏干
# 口径：子平通行「本气/中气/余气」三档权重。午、亥为二气藏干（7:3）。
# 争议：另有 6:3:1 通用档、6:2:2 档、以及《子平真诠》不设权重只论本气。
# 引用本表时必须随盘面注明所采用档位。
CANGGAN = {
    "子": [("癸", 1.0)],
    "丑": [("己", 0.6), ("癸", 0.3), ("辛", 0.1)],
    "寅": [("甲", 0.6), ("丙", 0.3), ("戊", 0.1)],
    "卯": [("乙", 1.0)],
    "辰": [("戊", 0.6), ("乙", 0.3), ("癸", 0.1)],
    "巳": [("丙", 0.6), ("庚", 0.3), ("戊", 0.1)],
    "午": [("丁", 0.7), ("己", 0.3)],
    "未": [("己", 0.6), ("丁", 0.3), ("乙", 0.1)],
    "申": [("庚", 0.6), ("壬", 0.3), ("戊", 0.1)],
    "酉": [("辛", 1.0)],
    "戌": [("戊", 0.6), ("辛", 0.3), ("丁", 0.1)],
    "亥": [("壬", 0.7), ("甲", 0.3)],
}

# ---------------------------------------------------------------- 纳音（30 组）
NAYIN_30 = [
    "海中金", "炉中火", "大林木", "路旁土", "剑锋金", "山头火", "涧下水",
    "城头土", "白蜡金", "杨柳木", "泉中水", "屋上土", "霹雳火", "松柏木",
    "长流水", "沙中金", "山下火", "平地木", "壁上土", "金箔金", "覆灯火",
    "天河水", "大驿土", "钗钏金", "桑柘木", "大溪水", "沙中土", "天上火",
    "石榴木", "大海水",
]

# ---------------------------------------------------------------- 十二长生
CHANGSHENG = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
# 长生起点：甲亥 丙寅 戊寅 庚巳 壬申（阳顺）；乙午 丁酉 己酉 辛子 癸卯（阴逆）
CS_START = {"甲": "亥", "丙": "寅", "戊": "寅", "庚": "巳", "壬": "申",
            "乙": "午", "丁": "酉", "己": "酉", "辛": "子", "癸": "卯"}

# ---------------------------------------------------------------- 刑冲合害破
LIUHE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
         "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
LIUHE_WX = {"子丑": "土", "寅亥": "木", "卯戌": "火", "辰酉": "金", "巳申": "水", "午未": "火土"}
LIUCHONG = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
            "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
SANHE = {"水": ("申", "子", "辰"), "木": ("亥", "卯", "未"),
         "火": ("寅", "午", "戌"), "金": ("巳", "酉", "丑")}
SANHUI = {"木": ("寅", "卯", "辰"), "火": ("巳", "午", "未"),
          "金": ("申", "酉", "戌"), "水": ("亥", "子", "丑")}
XING = {  # 相刑
    "寅巳申": ("寅", "巳", "申"), "丑戌未": ("丑", "戌", "未"), "子卯": ("子", "卯"),
    "辰": ("辰",), "午": ("午",), "酉": ("酉",), "亥": ("亥",),
}
LIUHAI = {"子": "未", "未": "子", "丑": "午", "午": "丑", "寅": "巳", "巳": "寅",
          "卯": "辰", "辰": "卯", "申": "亥", "亥": "申", "酉": "戌", "戌": "酉"}
LIUPO = {"子": "酉", "酉": "子", "卯": "午", "午": "卯", "辰": "丑", "丑": "辰",
          "未": "戌", "戌": "未", "寅": "亥", "亥": "寅", "巳": "申", "申": "巳"}

# ---------------------------------------------------------------- 神煞（八字常用）
# 天乙贵人：主流口诀「甲戊庚牛羊，乙己鼠猴乡，丙丁猪鸡位，壬癸蛇兔藏，六辛逢马虎」
# 争议：《御定星历考原》《大六壬指南》作「壬癸兔蛇藏」（昼夜贵次序相反），见 liuren 模块。
TIANYI = {"甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
          "乙": ("子", "申"), "己": ("子", "申"),
          "丙": ("亥", "酉"), "丁": ("亥", "酉"),
          "壬": ("卯", "巳"), "癸": ("卯", "巳"),
          "辛": ("午", "寅")}
WENCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
            "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
LUSHEN = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
          "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGREN = {"甲": "卯", "乙": "辰", "丙": "午", "丁": "未", "戊": "午",
           "己": "未", "庚": "酉", "辛": "戌", "壬": "子", "癸": "丑"}
YIMA = {"申": "寅", "子": "寅", "辰": "寅", "寅": "申", "午": "申", "戌": "申",
        "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}
TAOHUA = {"申": "酉", "子": "酉", "辰": "酉", "寅": "卯", "午": "卯", "戌": "卯",
          "巳": "午", "酉": "午", "丑": "午", "亥": "子", "卯": "子", "未": "子"}
JIESHA = {"申": "巳", "子": "巳", "辰": "巳", "寅": "亥", "午": "亥", "戌": "亥",
          "巳": "寅", "酉": "寅", "丑": "寅", "亥": "申", "卯": "申", "未": "申"}
ZAISHA = {"申": "午", "子": "午", "辰": "午", "寅": "子", "午": "子", "戌": "子",
          "巳": "卯", "酉": "卯", "丑": "卯", "亥": "酉", "卯": "酉", "未": "酉"}
KUIGANG = {"壬辰", "庚戌", "庚辰", "戊戌"}
SHIE_DABAI = {"甲辰", "乙巳", "丙申", "丁亥", "戊戌", "己丑", "庚辰", "辛巳", "壬申", "癸亥"}
YINYANG_CHACUO = {"丙子", "丁丑", "戊寅", "辛卯", "壬辰", "癸巳", "丙午", "丁未",
                  "戊申", "辛酉", "壬戌", "癸亥"}
TIANLUO = {"戌", "亥"}   # 戌亥为天罗（男忌）
DILUO = {"辰", "巳"}     # 辰巳为地罗（女忌）
TIANYI_MEDIC = {  # 天医星：月支前一位
    "寅": "丑", "卯": "寅", "辰": "卯", "巳": "辰", "午": "巳", "未": "午",
    "申": "未", "酉": "申", "戌": "酉", "亥": "戌", "子": "亥", "丑": "子",
}
JINYU = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未",
         "己": "申", "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}
GUCHEN = {"寅": "巳", "卯": "巳", "辰": "巳", "巳": "申", "午": "申", "未": "申",
          "申": "亥", "酉": "亥", "戌": "亥", "亥": "寅", "子": "寅", "丑": "寅"}
GUASU = {"寅": "丑", "卯": "丑", "辰": "丑", "巳": "辰", "午": "辰", "未": "辰",
         "申": "未", "酉": "未", "戌": "未", "亥": "戌", "子": "戌", "丑": "戌"}

# 二十四节气（节=月令换月，气=中气）
JIEQI_JIE = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑", "立秋", "白露",
             "寒露", "立冬", "大雪", "小寒"]
JIEQI_QI = ["雨水", "春分", "谷雨", "小满", "夏至", "大暑", "处暑", "秋分",
            "霜降", "小雪", "冬至", "大寒"]


# ---------------------------------------------------------------- 函数
def jiazi_index(gan: str, zhi: str) -> int:
    """干支在六十甲子中的序号（0=甲子）。"""
    gi, zi = GAN.index(gan), ZHI.index(zhi)
    if (gi - zi) % 2 != 0:
        raise ValueError(f"{gan}{zhi} 不是合法干支（干支奇偶须同性）")
    for i in range(60):
        if i % 10 == gi and i % 12 == zi:
            return i
    raise ValueError("unreachable")


def jiazi_at(index: int) -> str:
    index %= 60
    return GAN[index % 10] + ZHI[index % 12]


def nayin(gan: str, zhi: str) -> str:
    """纳音五行。六十甲子每两柱同纳音：index//2。"""
    return NAYIN_30[jiazi_index(gan, zhi) // 2]


def xunkong(gan: str, zhi: str) -> tuple[str, str]:
    """旬空（空亡）。以日/时/任何柱干支起旬，甲子旬空戌亥。"""
    i = jiazi_index(gan, zhi)
    xun_start = i - (i % 10)
    k1 = (xun_start + 10) % 12
    k2 = (xun_start + 11) % 12
    return ZHI[k1], ZHI[k2]


def shishen(day_gan: str, target_gan: str) -> str:
    """十神：以日干为我。"""
    dw, tw = GAN_WX[day_gan], GAN_WX[target_gan]
    same_yy = GAN_YY[day_gan] == GAN_YY[target_gan]
    if dw == tw:
        return "比肩" if same_yy else "劫财"
    if WX_SHENG[dw] == tw:
        return "食神" if same_yy else "伤官"
    if WX_KE[dw] == tw:
        return "偏财" if same_yy else "正财"
    if WX_KE[tw] == dw:
        return "七杀" if same_yy else "正官"
    return "偏印" if same_yy else "正印"


def changsheng(gan: str, zhi: str) -> str:
    """十二长生（各柱本干口径，阳顺阴逆）。"""
    start = CS_START[gan]
    off = ZHI.index(zhi) - ZHI.index(start)
    idx = off % 12 if GAN_YY[gan] == "阳" else (-off) % 12
    return CHANGSHENG[idx]


def changsheng_by_daygan(day_gan: str, zhi: str) -> str:
    """十二长生（日干口径）：所有地支一律以日干论长生。"""
    return changsheng(day_gan, zhi)


def wuxing_count(pillars: dict[str, str], weight_mode: str = "6-3-1") -> dict[str, float]:
    """
    五行力量统计。pillars: {"year":"甲子",...}。
    口径：月支权重 1.0×3（得令加成由调用方另算），其余地支 1.0，天干 1.0；
    藏干按 CANGGAN 权重分摊。仅作结构性参考，不得当作精确数值。
    """
    cnt = {"木": 0.0, "火": 0.0, "土": 0.0, "金": 0.0, "水": 0.0}
    for name, gz in pillars.items():
        g, z = gz[0], gz[1]
        cnt[GAN_WX[g]] += 1.0
        for cg, w in CANGGAN[z]:
            cnt[GAN_WX[cg]] += w
    return {k: round(v, 3) for k, v in cnt.items()}


def liuhe_wuxing(a: str, b: str) -> str:
    """六合化五行：按地支序规范化键查表，任意输入顺序结果一致。"""
    if LIUHE.get(a) != b:
        raise ValueError(f"{a}{b}不是六合")
    key = a + b if ZHI.index(a) < ZHI.index(b) else b + a
    if key in LIUHE_WX:
        return LIUHE_WX[key]
    if key[::-1] in LIUHE_WX:
        return LIUHE_WX[key[::-1]]
    raise KeyError(f"LIUHE_WX 缺少六合对：{a}{b}")


def relations(zhis: list[str]) -> list[str]:
    """地支刑冲合害破穿，逐项列出（只报存在的）。"""
    out, seen = [], set()
    present = set(zhis)
    n = len(zhis)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = zhis[i], zhis[j]
            if LIUHE.get(a) == b:
                out.append(f"{a}{b}六合（化{liuhe_wuxing(a, b)}）")
            if LIUCHONG.get(a) == b:
                out.append(f"{a}{b}六冲")
            if LIUHAI.get(a) == b:
                out.append(f"{a}{b}六害（穿）")
            if LIUPO.get(a) == b:
                out.append(f"{a}{b}六破")
            for key, grp in XING.items():
                if a in grp and b in grp:
                    if len(grp) == 1:
                        if a == b:
                            out.append(f"{a}自刑")
                    elif a != b:
                        if len(grp) == 3:
                            out.append(f"{a}{b}相刑（{key}）")
                        else:  # 子卯相刑
                            out.append(f"{a}{b}相刑")
    for wx, grp in SANHE.items():
        if all(z in present for z in grp):
            out.append(f"{''.join(grp)}三合{wx}局")
        else:
            hit = [z for z in grp if z in present]
            if len(hit) == 2 and abs(ZHI.index(hit[0]) - ZHI.index(hit[1])) not in (0, 6):
                missing = next(z for z in grp if z not in hit)
                out.append(f"{''.join(hit)}半合{wx}（缺{missing}）")
    for wx, grp in SANHUI.items():
        if all(z in present for z in grp):
            out.append(f"{''.join(grp)}三会{wx}方")
    # 去重保序
    res = []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def shensha(day_gan: str, year_zhi: str, month_zhi: str, day_zhi: str,
            target_list: list[str]) -> dict[str, list[str]]:
    """查常用神煞落点。target_list 为待检地支列表。"""
    res = {}
    checks = {
        "天乙贵人": [z for z in TIANYI[day_gan]],
        "文昌": [WENCHANG[day_gan]],
        "禄神": [LUSHEN[day_gan]],
        "羊刃": [YANGREN[day_gan]],
        "金舆": [JINYU[day_gan]],
        "驿马": [YIMA[year_zhi], YIMA[day_zhi]],
        "桃花": [TAOHUA[year_zhi], TAOHUA[day_zhi]],
        "劫煞": [JIESHA[year_zhi], JIESHA[day_zhi]],
        "灾煞": [ZAISHA[year_zhi], ZAISHA[day_zhi]],
        "天医": [TIANYI_MEDIC[month_zhi]],
        "孤辰": [GUCHEN[year_zhi]],
        "寡宿": [GUASU[year_zhi]],
    }
    for name, cand in checks.items():
        hit = [z for z in target_list if z in cand]
        if hit:
            res[name] = hit
    return res


if __name__ == "__main__":
    import json

    import core_io
    core_io.use_utf8_stdout()
    print(json.dumps({
        "纳音样例": {gz: nayin(gz[0], gz[1]) for gz in ["甲子", "己巳", "丙寅", "壬戌", "癸亥"]},
        "旬空样例": {gz: "".join(xunkong(gz[0], gz[1])) for gz in ["甲子", "丙寅", "壬戌"]},
        "长生样例": {f"{g}{z}": changsheng(g, z) for g, z in
                    [("甲", "亥"), ("甲", "寅"), ("丙", "寅"), ("己", "酉"), ("己", "巳"), ("辛", "子")]},
        "十神样例": {f"甲见{g}": shishen("甲", g) for g in GAN},
    }, ensure_ascii=False, indent=2))
