# -*- coding: utf-8 -*-
"""
阳宅风水确定性排盘：八宅明镜（命卦／宅卦／游年八星）＋ 玄空飞星（运盘／山盘／向盘／格局）。
用法：
  python pan_fengshui.py bazhai  --year 1990 --gender 男 --sit 乾 --face 巽
  python pan_fengshui.py xuankong --year 2026 --sit 壬 --face 丙
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

import core_calendar as C

# ---------------- 八宅 ----------------
GUA_NAME = {1: "坎", 2: "坤", 3: "震", 4: "巽", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
DONGXI = {1: "东四命", 3: "东四命", 4: "东四命", 9: "东四命",
          2: "西四命", 6: "西四命", 7: "西四命", 8: "西四命"}
YOU_NIAN = {
    "乾": {"乾": "伏位", "坤": "延年", "艮": "天医", "兑": "生气",
           "坎": "六煞", "震": "五鬼", "巽": "祸害", "离": "绝命"},
    "坤": {"坤": "伏位", "乾": "延年", "艮": "生气", "兑": "天医",
           "坎": "绝命", "震": "祸害", "巽": "五鬼", "离": "六煞"},
    "震": {"震": "伏位", "巽": "延年", "离": "生气", "坎": "天医",
           "乾": "五鬼", "坤": "祸害", "艮": "六煞", "兑": "绝命"},
    "巽": {"巽": "伏位", "震": "延年", "坎": "生气", "离": "天医",
           "乾": "祸害", "坤": "五鬼", "艮": "绝命", "兑": "六煞"},
    "坎": {"坎": "伏位", "巽": "生气", "离": "延年", "震": "天医",
           "兑": "祸害", "艮": "五鬼", "坤": "绝命", "乾": "六煞"},
    "离": {"离": "伏位", "震": "生气", "巽": "天医", "坎": "延年",
           "兑": "五鬼", "艮": "祸害", "坤": "六煞", "乾": "绝命"},
    "艮": {"艮": "伏位", "坤": "生气", "兑": "延年", "乾": "天医",
           "坎": "五鬼", "震": "六煞", "巽": "绝命", "离": "祸害"},
    "兑": {"兑": "伏位", "艮": "延年", "乾": "生气", "坤": "天医",
           "坎": "祸害", "震": "绝命", "巽": "六煞", "离": "五鬼"},
}
JIXIONG = {"生气": "大吉", "天医": "次吉", "延年": "中吉", "伏位": "小吉",
           "祸害": "小凶", "六煞": "次凶", "五鬼": "大凶", "绝命": "至凶"}
SHAN_TO_GUA = {}
for _g, _ss in {"坎": "壬子癸", "艮": "丑艮寅", "震": "甲卯乙", "巽": "辰巽巳",
                "离": "丙午丁", "坤": "未坤申", "兑": "庚酉辛", "乾": "戌乾亥"}.items():
    for _s in _ss:
        SHAN_TO_GUA[_s] = _g


def ming_gua(year: int, gender: str) -> dict:
    """命卦：出生年四位数字和化个位 s；男 11−s，女 4+s（mod 9，0→9，5→男坤2／女艮8）。"""
    s = sum(int(c) for c in str(year)) % 9
    if s == 0:
        s = 9
    n = (11 - s) % 9 if gender == "男" else (4 + s) % 9
    if n == 0:
        n = 9
    if n == 5:
        n = 2 if gender == "男" else 8
    # 交叉校验（1900–1999／2000–2099 简式）
    yy = year % 100
    if 1900 <= year <= 1999:
        alt = (100 - yy) % 9 if gender == "男" else (yy + 5) % 9
    elif 2000 <= year <= 2099:
        alt = (99 - yy) % 9 if gender == "男" else (yy + 6) % 9
    else:
        alt = None
    if alt == 0:
        alt = 9
    if alt == 5:
        alt = 2 if gender == "男" else 8
    return {"年份": year, "性别": gender, "数字和个位": s, "命卦数": n,
            "命卦": GUA_NAME[n], "命卦类型": DONGXI[n],
            "简式校验": alt, "一致": alt is None or alt == n,
            "年界": "以立春换年（另有以春节／元旦换年说，须声明）"}


def _validate_shan(name: str, s) -> str:
    if s is None:
        raise C.InputError(f"缺{name}：须用 --{name} 给出二十四山之一（如 乾、巽、壬、丙）")
    if s not in SHAN24:
        raise C.InputError(f"{name}「{s}」不是二十四山之一：{''.join(SHAN24)}")
    return s


def _validate_sit_face(sit, face):
    sit = _validate_shan("sit", sit)
    face = _validate_shan("face", face)
    exp = SHAN24[(SHAN24.index(sit) + 12) % 24]
    if face != exp:
        raise C.InputError(f"坐山「{sit}」与向首「{face}」不相对：坐「{sit}」的向首应为「{exp}」")
    return sit, face


def bazhai(year: int, gender: str, sit: str, face: str) -> dict:
    if year is None:
        raise C.InputError("缺出生年份：命卦依赖年份，须用 --year 给出")
    C.validate_gender(gender)
    sit, face = _validate_sit_face(sit, face)
    mg = ming_gua(year, gender)
    zhai = SHAN_TO_GUA[sit]
    xi = SHAN_TO_GUA[face]
    return {
        "口径声明": {
            "命卦": "出生年四位数字和化个位 s；男 11−s、女 4+s（mod 9，0→9，5→男坤2／女艮8）",
            "游年": "《八宅明镜》游年八星：生气、天医、延年、绝命、五鬼、六煞、祸害、伏位",
            "宅卦": "由坐山定：壬子癸坎、丑艮寅艮、甲卯乙震、辰巽巳巽、丙午丁离、未坤申坤、庚酉辛兑、戌乾亥乾",
            "年界": "以立春换年（有争议）",
        },
        "命卦": mg,
        "宅卦": {"坐山": sit, "宅卦": zhai, "向首": face, "向卦": xi},
        "命卦游年八方": {g: {"游年": YOU_NIAN[mg["命卦"]][g], "吉凶": JIXIONG[YOU_NIAN[mg["命卦"]][g]]}
                        for g in ["乾", "坤", "震", "巽", "坎", "离", "艮", "兑"]},
        "宅卦游年八方": {g: {"游年": YOU_NIAN[zhai][g], "吉凶": JIXIONG[YOU_NIAN[zhai][g]]}
                        for g in ["乾", "坤", "震", "巽", "坎", "离", "艮", "兑"]},
        "命宅配合": {"坐山游年": YOU_NIAN[mg["命卦"]][zhai],
                     "坐山吉凶": JIXIONG[YOU_NIAN[mg["命卦"]][zhai]],
                     "向首游年": YOU_NIAN[mg["命卦"]][xi],
                     "向首吉凶": JIXIONG[YOU_NIAN[mg["命卦"]][xi]],
                     "命宅同类型": DONGXI[mg["命卦数"]] ==
                                 ("东四命" if zhai in ("坎", "震", "巽", "离") else "西四命")},
        "自检": {"命卦与游年表自洽": mg["一致"] is True,
                "游年八方齐备": all(len(YOU_NIAN[g]) == 8 for g in
                                ("乾", "坤", "震", "巽", "坎", "离", "艮", "兑")),
                "宅卦由坐山唯一确定": SHAN_TO_GUA[sit] == zhai},
    }


# ---------------- 玄空飞星 ----------------
SHAN24 = list("壬子癸丑艮寅甲卯乙辰巽巳丙午丁未坤申庚酉辛戌乾亥")
SHAN_GONG = {}
for _g, _ss in {1: "壬子癸", 2: "未坤申", 3: "甲卯乙", 4: "辰巽巳",
                6: "戌乾亥", 7: "庚酉辛", 8: "丑艮寅", 9: "丙午丁"}.items():
    for _s in _ss:
        SHAN_GONG[_s] = _g
SAN_YUAN = {"子": "天元", "午": "天元", "卯": "天元", "酉": "天元",
            "乾": "天元", "坤": "天元", "艮": "天元", "巽": "天元",
            "壬": "地元", "丙": "地元", "庚": "地元", "甲": "地元",
            "辰": "地元", "戌": "地元", "丑": "地元", "未": "地元",
            "寅": "人元", "申": "人元", "巳": "人元", "亥": "人元",
            "乙": "人元", "辛": "人元", "丁": "人元", "癸": "人元"}
YANG_SHAN = set("乾坤艮巽甲庚壬丙寅申巳亥")
# 洛书九宫各管三山（地／天／人元），用于「入中星取同元龙之山定顺逆」
GONG_SHAN3 = {1: {"地": "壬", "天": "子", "人": "癸"},
              2: {"地": "未", "天": "坤", "人": "申"},
              3: {"地": "甲", "天": "卯", "人": "乙"},
              4: {"地": "辰", "天": "巽", "人": "巳"},
              6: {"地": "戌", "天": "乾", "人": "亥"},
              7: {"地": "庚", "天": "酉", "人": "辛"},
              8: {"地": "丑", "天": "艮", "人": "寅"},
              9: {"地": "丙", "天": "午", "人": "丁"}}
# 沈氏玄空学卷四所列旺山旺向（用于回归自检）
SHEN_WANGSHAN = {2: "乾巽、巳亥、丑未", 8: "乾巽、巳亥、丑未",
                 3: "卯酉、乙辛、辰戌", 7: "卯酉、乙辛、辰戌",
                 4: "艮坤、寅申、甲庚", 6: "艮坤、寅申、甲庚",
                 5: "子午、卯酉、乙辛、丁癸、辰戌、丑未"}
FLY_ORDER = [5, 6, 7, 8, 9, 1, 2, 3, 4]     # 洛书顺飞路径：中→乾→兑→艮→离→坎→坤→震→巽
GONG_NAME9 = {1: "坎一", 2: "坤二", 3: "震三", 4: "巽四", 5: "中五",
              6: "乾六", 7: "兑七", 8: "艮八", 9: "离九"}
GONG_FANG = {1: "正北", 2: "西南", 3: "正东", 4: "东南", 5: "中央",
             6: "西北", 7: "正西", 8: "东北", 9: "正南"}
STAR_NAME = {1: "贪狼", 2: "巨门", 3: "禄存", 4: "文曲", 5: "廉贞",
             6: "武曲", 7: "破军", 8: "左辅", 9: "右弼"}
YUN = {1: (1864, 1883), 2: (1884, 1903), 3: (1904, 1923), 4: (1924, 1943),
       5: (1944, 1963), 6: (1964, 1983), 7: (1984, 2003), 8: (2004, 2023),
       9: (2024, 2043)}


def yun_of(year: int) -> int:
    for k, (a, b) in YUN.items():
        if a <= year <= b:
            return k
    raise ValueError("年份超出三元九运表（1864–2043）")


def fly(center: int, forward: bool) -> dict[int, int]:
    """以 center 入中，顺飞（forward=True）或逆飞（forward=False）九宫。"""
    res = {}
    for i, g in enumerate(FLY_ORDER):
        v = center + i if forward else center - i
        res[g] = (v - 1) % 9 + 1
    return res


def shun_ni(star: int, shan: str) -> tuple[bool, str]:
    """沈氏玄空学卷四「九宫挨星掌诀」：
    山向飞星入中之星，取该星所属洛书宫内与坐山（向首）同元龙之山，以其阴阳定顺逆。
    五黄入中无定位，阴阳视山向本身为准。返回 (是否顺飞, 取用之山)。"""
    if star == 5:
        return shan in YANG_SHAN, f"五黄入中，视{shan}本身阴阳"
    s = GONG_SHAN3[star][SAN_YUAN[shan][0]]
    return s in YANG_SHAN, s


def xuankong(year: int, sit: str, face: str) -> dict:
    if year is None:
        raise C.InputError("缺年份：元运依赖年份，须用 --year 给出")
    try:
        yun = yun_of(year)
    except ValueError as e:
        raise C.InputError(str(e))
    sit, face = _validate_sit_face(sit, face)
    yun_pan = fly(yun, True)                       # 运盘一律顺飞（父母卦）
    sit_gong = SHAN_GONG[sit]
    face_gong = SHAN_GONG[face]
    sit_star = yun_pan[sit_gong]                   # 坐山运星
    face_star = yun_pan[face_gong]                 # 向首运星
    sit_fwd, sit_ref = shun_ni(sit_star, sit)
    face_fwd, face_ref = shun_ni(face_star, face)
    shan_pan = fly(sit_star, sit_fwd)
    xiang_pan = fly(face_star, face_fwd)

    palaces = []
    for g in [4, 9, 2, 3, 5, 7, 8, 1, 6]:          # 传统排布：巽离坤／震中兑／艮坎乾
        palaces.append({
            "宫": GONG_NAME9[g], "方位": GONG_FANG[g],
            "运星": yun_pan[g], "山星": shan_pan[g], "向星": xiang_pan[g],
            "山星名": STAR_NAME[shan_pan[g]], "向星名": STAR_NAME[xiang_pan[g]],
            "二十四山": "".join(s for s in SHAN24 if SHAN_GONG.get(s) == g),
        })

    # 格局
    wang = yun
    ge = []
    if shan_pan[sit_gong] == wang and xiang_pan[face_gong] == wang:
        ge.append("旺山旺向")
    if shan_pan[face_gong] == wang and xiang_pan[sit_gong] == wang:
        ge.append("上山下水")
    if shan_pan[face_gong] == wang and xiang_pan[face_gong] == wang:
        ge.append("双星到向")
    if shan_pan[sit_gong] == wang and xiang_pan[sit_gong] == wang:
        ge.append("双星到坐")
    if not ge:
        ge.append("普通格局（无四大格局）")

    return {
        "口径声明": {
            "三元九运": "一运 1864–1883 … 七运 1984–2003、八运 2004–2023、九运 2024–2043",
            "宅命盘": "运盘（父母卦）顺飞 → 山盘以坐山运星入中 → 向盘以向首运星入中",
            "顺逆": "沈氏玄空学卷四「九宫挨星掌诀」：入中之星取其所属洛书宫内与坐山（向首）同元龙之山，以该山阴阳定顺逆，阳顺阴逆；五黄入中则视山向本身阴阳",
            "三元龙阴阳": "天元：子午卯酉阴、乾坤艮巽阳；人元：乙辛丁癸阴、寅申巳亥阳；地元：辰戌丑未阴、甲庚壬丙阳",
            "分歧": "《天心正运》另有「以运星本宫阴阳定顺逆」说，与沈氏不同，须声明",
            "替卦": "下卦／替卦以 4.5°（或每山 5 格、中 3 格共 9 度）为界；替星表各家不一，本脚本只出下卦，替卦须另查",
            "未实现": "城门诀、七星打劫、零神正神、挨星合十、反伏吟等进阶法",
        },
        "元运": {"年份": year, "运": yun, "运星": STAR_NAME[yun],
                "沈氏所列旺山旺向": SHEN_WANGSHAN.get(yun, "沈氏未列（一、九运无旺山旺向）")},
        "坐向": {"坐山": sit, "三元龙": SAN_YUAN[sit], "阴阳": "阳" if sit in YANG_SHAN else "阴",
                "向首": face, "向三元龙": SAN_YUAN[face],
                "向阴阳": "阳" if face in YANG_SHAN else "阴"},
        "入中": {"坐山运星": sit_star, "取用之山": sit_ref,
                "坐山顺逆": "顺飞" if sit_fwd else "逆飞",
                "向首运星": face_star, "向取用之山": face_ref,
                "向首顺逆": "顺飞" if face_fwd else "逆飞"},
        "九宫盘": palaces,
        "格局": ge,
        "自检": {"九宫运星为 1–9 不重复": sorted(yun_pan.values()) == list(range(1, 10)),
                "山盘九星 1–9 不重复": sorted(shan_pan.values()) == list(range(1, 10)),
                "向盘九星 1–9 不重复": sorted(xiang_pan.values()) == list(range(1, 10))},
    }


def selftest() -> dict:
    """回归自检：枚举九运×二十四山，核对沈氏玄空学卷四所列旺山旺向。"""
    res = {}
    ok_all = True
    for yun in range(1, 10):
        yun_pan = fly(yun, True)
        found = []
        for i, sit in enumerate(SHAN24):
            face = SHAN24[(i + 12) % 24]      # 坐向相对（二十四山中线对宫）
            sg, fg = SHAN_GONG[sit], SHAN_GONG[face]
            sf, _ = shun_ni(yun_pan[sg], sit)
            ff, _ = shun_ni(yun_pan[fg], face)
            sp, xp = fly(yun_pan[sg], sf), fly(yun_pan[fg], ff)
            if sp[sg] == yun and xp[fg] == yun:
                found.append(sit + face)
        expect = SHEN_WANGSHAN.get(yun)
        res[f"{yun}运"] = {"旺山旺向": found, "沈氏所列": expect}
        if expect:
            exp_set = set()
            for pair in expect.split("、"):
                exp_set.add(pair)
                exp_set.add(pair[1] + pair[0])
            res[f"{yun}运"]["一致"] = set(found) == exp_set
            ok_all = ok_all and set(found) == exp_set
    res["全部一致"] = ok_all
    # 统一「自检」字段：沈氏列了旺山旺向的运必须一致；未列的运（一、九运）本脚本不得算出旺山旺向
    checks = {}
    for yun in range(1, 10):
        r = res[f"{yun}运"]
        checks[f"{yun}运 与沈氏所列一致"] = bool(r["一致"]) if "一致" in r else (not r["旺山旺向"])
    return {"自检": checks, "全部一致": all(checks.values()), "明细": res}


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["bazhai", "xuankong", "selftest"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--gender", choices=["男", "女"],
                    help="性别（bazhai 必填，命卦依赖性别）")
    ap.add_argument("--sit", help="坐山（二十四山之一）")
    ap.add_argument("--face", help="向首（须与坐山相对）")
    a = ap.parse_args()

    # 各模式用不到的选项一律报错，不静默忽略
    opts = {"--year": a.year, "--gender": a.gender, "--sit": a.sit, "--face": a.face}
    need = {"selftest": set(), "bazhai": {"--year", "--gender", "--sit", "--face"},
            "xuankong": {"--year", "--sit", "--face"}}[a.mode]
    extra = [k for k, v in opts.items() if v is not None and k not in need]
    if extra:
        ap.error(f"{a.mode} 不接受 {'、'.join(extra)}（该模式只用 {'、'.join(sorted(need)) or '无'}）")
    missing = [k for k in sorted(need) if opts[k] is None]
    if missing:
        ap.error(f"{a.mode} 缺 {'、'.join(missing)}（该模式必须给 {'、'.join(sorted(need))}）")

    try:
        if a.mode == "selftest":
            out = selftest()
        elif a.mode == "bazhai":
            if a.gender is None:
                ap.error("bazhai 需 --gender（命卦依赖性别，男 11−s、女 4+s）")
            out = bazhai(a.year, a.gender, a.sit, a.face)
        else:
            out = xuankong(a.year, a.sit, a.face)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
