# -*- coding: utf-8 -*-
"""
把脚本内嵌的硬表导出为可读版（data/ 目录），保证「脚本 = 唯一事实源，data/ = 可读副本」。
用法：python export_tables.py
环境变量 BAZI_DATA_DIR 可指定输出目录（check_tables.py 用它导出到临时目录做逐字节比对）。

行尾一律写 LF（配 .gitattributes 的 eol=lf），确保任何平台上导出结果都与仓库逐字节一致。
"""
from __future__ import annotations

import csv
import json
import os

import core_ganzhi as G
import core_shuli
import pan_ziwei
import pan_qimen
import pan_misc
import pan_fengshui
import pan_astro
import pan_taiyi
import pan_liuren
import pan_huangji
import core_io

core_io.use_utf8_stdout()

OUT = os.environ.get("BAZI_DATA_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data")
OUT = os.path.abspath(OUT)
os.makedirs(OUT, exist_ok=True)
QUIET = bool(os.environ.get("BAZI_DATA_QUIET"))
YIN0 = pan_ziwei.YIN0


def w_csv(name, header, rows):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(header)
        wr.writerows(rows)
    if not QUIET:
        print("写出", name, len(rows), "行")


def w_json(name, obj):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if not QUIET:
        print("写出", name)


# ---------- 1. 紫微：起紫微全表
rows = []
for ju in (2, 3, 4, 5, 6):
    row = [f"{ju}局"]
    for day in range(1, 31):
        row.append(YIN0[pan_ziwei.ziwei_index(ju, day)])
    rows.append(row)
w_csv("紫微_起紫微全表.csv", ["局"] + [f"{d}日" for d in range(1, 31)], rows)

# ---------- 2. 紫微：主星亮度表
rows = []
for star, s in pan_ziwei.BRIGHTNESS.items():
    rows.append([star] + list(s))
w_csv("紫微_主星亮度表.csv", ["星"] + YIN0, rows)

# ---------- 2b. 紫微：quanshu 亮度表（《全书》卷三详文重构，L2）
rows = []
for star, s in pan_ziwei.BRIGHTNESS_QUANSHU.items():
    rows.append([star] + list(s))
w_csv("紫微_主星亮度表_quanshu.csv", ["星"] + YIN0, rows)

# ---------- 2c. 紫微：iztro vs quanshu 逐格差异表
rows = []
for d in pan_ziwei.brightness_diff():
    rows.append([d["星"], d["宫"], d["iztro"], d["quanshu"], d["备注"]])
w_csv("紫微_亮度差异_iztro_vs_quanshu.csv", ["星", "宫", "iztro", "quanshu", "备注"], rows)

# ---------- 3. 紫微：命主身主
MINGZHU = {"子": "贪狼", "丑": "巨门", "寅": "禄存", "卯": "文曲", "辰": "廉贞",
           "巳": "武曲", "午": "破军", "未": "武曲", "申": "廉贞", "酉": "文曲",
           "戌": "禄存", "亥": "巨门"}
SHENZHU = {"子": "火星", "丑": "天相", "寅": "天梁", "卯": "天同", "辰": "文昌",
           "巳": "天机", "午": "火星", "未": "天相", "申": "天梁", "酉": "天同",
           "戌": "文昌", "亥": "天机"}
rows = [[z, MINGZHU[z], SHENZHU[z]] for z in "子丑寅卯辰巳午未申酉戌亥"]
w_csv("紫微_命主身主.csv", ["地支", "命主(按命宫)", "身主(按生年支)"], rows)

# ---------- 4. 奇门：十干克应 81 格
rows = []
for (tp, dp), name in pan_qimen.SHIGAN_KEYING.items():
    rows.append([tp, dp, name])
rows.sort()
w_csv("奇门_十干克应81格.csv", ["天盘干", "地盘干", "格名"], rows)

# ---------- 5. 奇门：节气三元局数
rows = []
for jq, (a, b, c) in pan_qimen.JU.items():
    rows.append([jq, a, b, c])
w_csv("奇门_节气三元局数.csv", ["节气", "上元", "中元", "下元"], rows)

# ---------- 6. 称骨：四表
w_csv("称骨_年骨重.csv", ["年干支", "骨重(两)"],
      [[k, v] for k, v in pan_misc.NIAN_GUZHONG.items()])
w_csv("称骨_月骨重.csv", ["农历月", "骨重(两)"],
      [[k, v] for k, v in pan_misc.YUE_GUZHONG.items()])
w_csv("称骨_日骨重.csv", ["农历日", "骨重(两)"],
      [[k, v] for k, v in pan_misc.RI_GUZHONG.items()])
w_csv("称骨_时骨重.csv", ["时辰", "骨重(两)"],
      [[k, v] for k, v in pan_misc.SHI_GUZHONG.items()])
w_csv("称骨_称骨歌.csv", ["骨重", "歌诀"],
      [[k, v] for k, v in pan_misc.CHENGGU_GE.items()])

# ---------- 7. 五运六气
w_csv("五运六气_司天在泉.csv", ["年支", "司天", "在泉"],
      [[k, v[0], v[1]] for k, v in pan_misc.SITIAN_ZAIQUAN.items()])
w_csv("五运六气_主气六步.csv", ["步", "主气"],
      [[i + 1, v] for i, v in enumerate(pan_misc.ZHUQI)])
w_csv("五运六气_六气.csv", ["序", "六气"],
      [[i + 1, v] for i, v in enumerate(pan_misc.LIUQI)])
w_csv("五运六气_中运.csv", ["年干", "五运", "太过不及"],
      [[k, v, "太过" if k in "甲丙戊庚壬" else "不及"]
       for k, v in pan_misc.WUYUN.items()])
w_csv("五运六气_运气同化.csv", ["年干支"],
      [[k] for k in sorted(pan_misc.TONG_SUIHUI)])

# ---------- 8. 玄空：三元龙阴阳 / 九宫三山
rows = []
for shan, yuan in pan_fengshui.SAN_YUAN.items():
    rows.append([shan, yuan, "阳" if shan in pan_fengshui.YANG_SHAN else "阴"])
rows.sort(key=lambda r: (r[1], r[0]))
w_csv("玄空_二十四山三元龙阴阳.csv", ["山", "元龙", "阴阳"], rows)

rows = []
for gong, shans in pan_fengshui.GONG_SHAN3.items():
    rows.append([gong, pan_fengshui.GONG_NAME9[gong],
                 shans["地"], shans["天"], shans["人"]])
w_csv("玄空_九宫三山.csv", ["洛书宫", "宫名", "地元", "天元", "人元"], rows)

rows = []
for yun, s in pan_fengshui.SHEN_WANGSHAN.items():
    rows.append([yun, s])
w_csv("玄空_沈氏旺山旺向.csv", ["运", "旺山旺向"], rows)

# ---------- 9. 八宅：游年八星
rows = []
for gua, stars in pan_fengshui.YOU_NIAN.items():
    for target, star in stars.items():
        rows.append([gua, target, star])
w_csv("八宅_游年八星.csv", ["宅卦", "对方卦", "游年星"], rows)

# ---------- 10. 太乙
w_csv("太乙_十六神.csv", ["宫", "神名"],
      [[k, v] for k, v in pan_taiyi.SHEN16_NAME.items()])
w_csv("太乙_八门.csv", ["门", "吉凶"],
      [[k, v] for k, v in pan_taiyi.BAMEN_JX.items()])

# ---------- 11. 大六壬：月将
w_csv("六壬_月将.csv", ["中气", "月将地支", "神名"],
      [[k, v, pan_liuren.YUEJIANG_NAME[v]]
       for k, v in pan_liuren.ZHONGQI_YUEJIANG.items()])

# ---------- 12. 干支基础表
w_csv("干支_纳音三十组.csv", ["序", "纳音"],
      [[i + 1, v] for i, v in enumerate(G.NAYIN_30)])
w_csv("干支_地支藏干.csv", ["地支", "藏干(干:权重)"],
      [[k, " ".join(f"{a}:{b}" for a, b in v)] for k, v in G.CANGGAN.items()])
w_csv("干支_十二长生起宫.csv", ["天干", "长生宫"], [[k, v] for k, v in G.CS_START.items()])

# ---------- 13. 占星：本质尊贵
rows = []
for p, _ in pan_astro.PLANETS:
    dom = "／".join(pan_astro.DOMICILE.get(p, []))
    det = "／".join(pan_astro.DETRIMENT.get(p, []))
    ex = pan_astro.EXALT.get(p, ("", 0))
    rows.append([p, dom, f"{ex[0]} {ex[1]}°", det, pan_astro.FALL.get(p, "")])
w_csv("占星_本质尊贵.csv", ["星", "庙", "旺", "陷", "落"], rows)

rows = []
for el, d in pan_astro.TRIPLICITY.items():
    rows.append([el, d["昼"], d["夜"], d["共"]])
w_csv("占星_三分主星.csv", ["象", "昼主", "夜主", "共用主"], rows)

# ---------- 14. 占星：界（两套）
for kind, label in (("ptolemy", "托勒密界_LillySolarFire"),
                    ("egyptian", "埃及界_四书I23")):
    rows = []
    for s in pan_astro.SIGNS:
        for r in pan_astro.bounds_table(kind):
            if r["星座"] == s:
                rows.append([r["星座"], r["界主"], r["起度"], r["止度"], r["宽"]])
    w_csv(f"占星_{label}.csv", ["星座", "界主", "起度", "止度", "宽"], rows)

# ---------- 15. 姓名学：81 数理（三套分级并列）
rows = []
for n in range(1, 82):
    name, text, note = core_shuli.SHULI_TEXT[n]
    rows.append([n, name, text, note,
                 core_shuli.KUMAZAKI[n], core_shuli.YIBYI[n], core_shuli.DOUDING[n],
                 core_shuli.wuxing_of(n),
                 "一致" if core_shuli._canon(core_shuli.KUMAZAKI[n])
                 == core_shuli._canon(core_shuli.YIBYI[n])
                 == core_shuli._canon(core_shuli.DOUDING[n]) else "分歧",
                 "／".join(k for k, v in core_shuli.YUNSHI.items() if n in v)])
w_csv("姓名学_81数理三套分级.csv",
      ["数", "数名", "判词", "备注", "熊崎原表(主)", "易卜流通版", "豆丁流通版",
       "数理五行", "三套是否一致", "诱导作用"], rows)

rows = [[k, "、".join(str(x) for x in v)] for k, v in core_shuli.YUNSHI.items()]
w_csv("姓名学_诱导作用分类.csv", ["类别", "数理"], rows)

rows = [[x["数"], x["数名"], x["熊崎原表"], x["易卜流通版"], x["豆丁流通版"]]
        for x in core_shuli.diff_table()]
w_csv("姓名学_81数理分级分歧.csv",
      ["数", "数名", "熊崎原表(主)", "易卜流通版", "豆丁流通版"], rows)

# ---------- 16. 皇极经世
rows = []
for h in pan_huangji.HUI_GUA:
    yun0 = (h["会"] - 1) * pan_huangji.YUN_PER_HUI + 1
    shi0 = (h["会"] - 1) * pan_huangji.YUN_PER_HUI * pan_huangji.SHI_PER_YUN + 1
    for i, (name, xia, shang) in enumerate(h["卦"]):
        rows.append([h["会"], h["支"], h["节气"][0], h["节气"][1], i + 1, name,
                     f"{pan_huangji.BAGUA_XIANG[shang]}{pan_huangji.BAGUA_XIANG[xia]}{name}"
                     if xia != shang else f"{pan_huangji.BAGUA_XIANG[xia]}为{xia}",
                     xia, shang,
                     "".join(str(v) for v in pan_huangji.liuyao(xia, shang)),
                     yun0 + i * 6, yun0 + i * 6 + 5,
                     shi0 + i * 6 * pan_huangji.SHI_PER_YUN,
                     shi0 + (i * 6 + 5) * pan_huangji.SHI_PER_YUN + 5,
                     6 * pan_huangji.NIAN_PER_YUN])
w_csv("皇极经世_六十卦配十二会.csv",
      ["会", "支", "节气一", "节气二", "会内序", "卦", "全名", "下卦", "上卦", "六爻",
       "起运", "止运", "起世", "止世", "年数"], rows)

rows = []
rt = pan_huangji.run_table()
for zg in pan_huangji.ZHENG_GUA:
    for r in rt[zg]["六爻"]:
        rows.append([zg, "／".join(rt[zg]["统会支"]), r["爻"], r["爻序"],
                     r["变卦"], r["变卦全名"], r["主节气"], r["爻变反算一致"]])
w_csv("皇极经世_四正卦闰爻主节气.csv",
      ["正卦", "统会", "爻", "爻序", "变卦", "变卦全名", "主节气", "爻变反算一致"], rows)

print("全部导出完成 →", OUT)
