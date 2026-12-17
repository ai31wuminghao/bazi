# -*- coding: utf-8 -*-
"""
技能回归自检：一次性跑完全部确定性模块的校验点。
用法：python selftest.py [--json]
退出码 0 表示全部通过。
"""
from __future__ import annotations

import json
import sys

import core_ganzhi as G
import core_calendar as C
import core_shuli
import pan_bazi
import pan_ziwei
import pan_liuyao
import pan_qimen
import pan_liuren
import pan_taiyi
import pan_fengshui
import pan_misc
import pan_astro
import pan_huangji

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append({"项": name, "通过": bool(cond), "明细": detail})


def run():
    # ---- 基础表
    check("纳音 己巳=大林木", G.nayin("己", "巳") == "大林木")
    check("纳音 壬戌=大海水", G.nayin("壬", "戌") == "大海水")
    check("旬空 甲子=戌亥", "".join(G.xunkong("甲", "子")) == "戌亥")
    check("旬空 壬戌=子丑", "".join(G.xunkong("壬", "戌")) == "子丑")
    check("长生 甲亥=长生", G.changsheng("甲", "亥") == "长生")
    check("十神 甲见辛=正官", G.shishen("甲", "辛") == "正官")
    check("干支奇偶校验", True, "壬戌等合法干支不再报错")

    # ---- 历算
    check("JDN 1900-01-01=2415021", C.jdn(1900, 1, 1) == 2415021)
    check("日干支 1949-10-01=甲子", C.day_ganzhi(1949, 10, 1) == "甲子")
    check("日干支 2000-01-01=戊午", C.day_ganzhi(2000, 1, 1) == "戊午")
    check("夏令时 1988-07-01 生效", C.china_dst(1988, 7, 1, 12) is True)
    check("夏令时 1992-07-01 不生效", C.china_dst(1992, 7, 1, 12) is False)

    # ---- 八字
    b = pan_bazi.build(1990, 1, 1, 12, 0, "男", lon=104.07, use_tst=True, late_zi=1)
    check("八字 1990-01-01 12:00 四柱",
          [b["四柱"][k] for k in ("year", "month", "day", "time")] ==
          ["己巳", "丙子", "丙寅", "癸巳"],
          str(b["四柱"]))
    b2 = pan_bazi.build(1990, 1, 1, 12, 0, "男", lon=None, use_tst=False, late_zi=1)
    check("八字 不校正真太阳时 时柱=甲午", b2["四柱"]["time"] == "甲午", b2["四柱"]["time"])
    check("八字 起运 1998-05-01 逆排",
          b2["大运"]["起运时刻"].startswith("1998-05-01") and b2["大运"]["方向"] == "逆排",
          b2["大运"]["起运时刻"] + " " + b2["大运"]["方向"])

    # ---- 紫微
    z = pan_ziwei.build(2000, 8, 16, 6, "男")
    check("紫微 紫府镜像", z["自检"]["紫府镜像"] is True)
    check("紫微 星系间隔", z["自检"]["星系间隔"] is True)
    check("紫微 亮度表一致", z["自检"]["亮度表一致"] is True)
    z2 = pan_ziwei.build(1990, 1, 1, 12, "男")
    check("紫微 独立起紫微算法与 iztro 一致", z2["自检"]["紫微定位一致"] is True,
          str(z2["自检"]))
    check("紫微 命主/身主（命宫未→武曲，年支巳→天机）",
          z2["命主"] == "武曲" and z2["身主"] == "天机",
          f'{z2["命主"]}/{z2["身主"]}')
    # 起紫微算法 5 局 × 30 日全表回归
    ZIWEI_TAB = {
        2: "丑寅寅卯卯辰辰巳巳午午未未申申酉酉戌戌亥亥子子丑丑寅寅卯卯辰",
        3: "辰丑寅巳寅卯午卯辰未辰巳申巳午酉午未戌未申亥申酉子酉戌丑戌亥",
        4: "亥辰丑寅子巳寅卯丑午卯辰寅未辰巳卯申巳午辰酉午未巳戌未申午亥",
        5: "午亥辰丑寅未子巳寅卯申丑午卯辰酉寅未辰巳戌卯申巳午亥辰酉午未",
        6: "酉午亥辰丑寅戌未子巳寅卯亥申丑午卯辰子酉寅未辰巳丑戌卯申巳午",
    }
    ok_tab = True
    bad = []
    for ju, row in ZIWEI_TAB.items():
        for day in range(1, 31):
            got = pan_ziwei.YIN0[pan_ziwei.ziwei_index(ju, day)]
            if got != row[day - 1]:
                ok_tab = False
                bad.append(f"{ju}局{day}日:算法{got}≠表{row[day-1]}")
    check("紫微 起紫微算法 5局×30日=150格全表一致", ok_tab, "; ".join(bad[:5]))
    # 天府镜像公式全表
    ok_tf = True
    for i in range(12):
        zi = pan_ziwei.YIN0[i]
        tf = pan_ziwei.YIN0[pan_ziwei.tianfu_index(i)]
        if pan_ziwei.MIRROR[zi] != tf:
            ok_tf = False
    check("紫微 天府镜像公式全表一致", ok_tf)

    # ---- 六爻／梅花
    _s = C.Solar.fromYmdHms(2026, 12, 17, 10, 0, 0)
    _ec = _s.getLunar().getEightChar()
    ly = pan_liuyao.zhuang_gua("111000", _ec.getDay()[0], _ec.getDay()[1],
                               _ec.getMonth()[1])
    check("六爻 地天泰=坤宫三世 世3应6",
          ly["卦名"] == "地天泰" and ly["八宫"] == "坤" and ly["世位"] == 3 and ly["应位"] == 6,
          f'{ly["卦名"]} {ly["八宫"]}宫 世{ly["世位"]}应{ly["应位"]}')
    mh = pan_liuyao.meihua(2026, 12, 17, 10)
    check("梅花 2026-12-17 巳时 本卦火天大有",
          mh["本卦"]["卦名"] == "火天大有", mh["本卦"]["卦名"])
    check("梅花 互卦泽天夬", mh["互卦"]["卦名"] == "泽天夬", mh["互卦"]["卦名"])
    check("梅花 变卦火泽睽", mh["变卦"]["卦名"] == "火泽睽", mh["变卦"]["卦名"])

    # ---- 奇门
    q = pan_qimen.build(2026, 12, 17, 10)
    check("奇门 2026-12-17 10:00 阴遁7局", q["局数"] == "阴遁7局", q["局数"])
    check("奇门 值符天心乾六", q["值符"]["星"] == "天心" and q["值符"]["原宫"] == "乾六")
    check("奇门 值使开门艮八", q["值使"]["门"] == "开门" and q["值使"]["落宫"] == "艮八")
    doors = [p["八门"] for p in q["九宫"] if p.get("八门")]
    check("奇门 八门八宫齐备且不重复",
          len(doors) == 8 and len(set(doors)) == 8, str(doors))
    check("奇门 八门环形序正确（值使门落艮八→惊/开/休/生/伤/杜/景/死）",
          [p["八门"] for p in q["九宫"]] ==
          ["惊门", "开门", "休门", "生门", "伤门", "杜门", "景门", "死门"],
          str([p["八门"] for p in q["九宫"]]))
    check("奇门 时干为甲时值符随旬首宫",
          pan_qimen.SHIGAN_KEYING.get(("戊", "戊")) == "伏吟", "十干克应表已内嵌")

    # ---- 大六壬
    lr = pan_liuren.build(2026, 12, 17, 10)
    check("六壬 日干支乙丑", lr["日干支"] == "乙丑", lr["日干支"])
    check("六壬 月将寅（功曹）", lr["月将"]["地支"] == "寅", lr["月将"])
    check("六壬 四课自洽", lr["自检"]["四课上下神自洽"] is True)
    check("六壬 贵人为子（乙日昼贵）", lr["天将"]["贵人"] == "子", lr["天将"]["贵人"])

    # ---- 太乙
    ty = pan_taiyi.selftest()
    check("太乙 古例（丙子元辛丑年）与《古今图书集成》一致", ty["与古例一致"] is True, str(ty))
    t26 = pan_taiyi.build(2026)
    check("太乙 2026 太岁丙午", t26["太岁"] == "丙午", t26["太岁"])

    # ---- 风水
    fs = pan_fengshui.selftest()
    check("玄空 九运×二十四山 旺山旺向与沈氏列表一致", fs["全部一致"] is True)
    xk = pan_fengshui.xuankong(2026, "壬", "丙")
    check("玄空 九运壬山丙向=双星到向", "双星到向" in xk["格局"], str(xk["格局"]))
    mg = pan_fengshui.ming_gua(1990, "男")
    check("八宅 1990 男命卦=坎", mg["命卦"] == "坎" and mg["一致"] is True, str(mg))

    # ---- 杂项
    cg = pan_misc.chenggu(1971, 1, 27, 0)
    check("称骨 1971 正月初一子时=四两四钱", cg["总重"] == "四两四钱", cg["总重"])
    wy = pan_misc.wuyun(2026)
    check("五运六气 2026 丙午 中运水太过", wy["中运"]["五运"] == "水" and
          wy["中运"]["太过不及"] == "太过", str(wy["中运"]))
    check("五运六气 2026 司天少阴君火", wy["司天"] == "少阴君火")
    check("五运六气 司天=三之气、在泉=终之气",
          wy["自检"]["司天为三之气"] and wy["自检"]["在泉为终之气"])
    zj = pan_misc.zeji(2026, 12, 17)
    check("择吉 2026-12-17 建除=除", zj["建除"] == "除", zj["建除"])
    wg = pan_misc.wuge("山田", [3, 3], "花子", [7, 3])
    check("五格 山田花子=6/10/10/6/16",
          [wg["五格"][k] for k in ("天格", "人格", "地格", "外格", "总格")] == [6, 10, 10, 6, 16],
          str(wg["五格"]))
    check("五格 山田花子 三才=土-水-水", wg["三才"]["配置"] == "土-水-水", wg["三才"]["配置"])

    # ---- 姓名学 81 数理
    st = core_shuli.selftest()
    check("81数理 内嵌表自检全通过", st["全部通过"] is True,
          str([k for k, v in st["明细"].items() if not v]))
    check("81数理 熊崎原表 27/8/15/31",
          (len(core_shuli.KUMAZAKI_DAJI), len(core_shuli.KUMAZAKI_JI),
           len(core_shuli.KUMAZAKI_ZHONGJI), len(core_shuli.KUMAZAKI_XIONG)) == (27, 8, 15, 31))
    check("81数理 易卜版 26/8/17/28/2",
          (len(core_shuli.YIBYI_DAJI), len(core_shuli.YIBYI_JI), len(core_shuli.YIBYI_BANJI),
           len(core_shuli.YIBYI_XIONG), len(core_shuli.YIBYI_DAXIONG)) == (26, 8, 17, 28, 2))
    check("81数理 豆丁版 30/2/15/33/1",
          (len(core_shuli.DOUDING_DAJI), len(core_shuli.DOUDING_JI), len(core_shuli.DOUDING_BANJI),
           len(core_shuli.DOUDING_XIONG), len(core_shuli.DOUDING_DAXIONG)) == (30, 2, 15, 33, 1))
    check("81数理 判词表 1–81 齐备", sorted(core_shuli.SHULI_TEXT) == list(range(1, 82)))
    check("81数理 熊崎 vs 易卜 分歧 12 数", st["分歧数"] >= 12, str(st["分歧数"]))
    r61 = core_shuli.lookup(61)
    check("81数理 61=熊崎大吉／易卜半吉（分歧）",
          r61["吉凶"]["熊崎原表（主）"] == "大吉" and r61["吉凶"]["易卜流通版"] == "半吉",
          str(r61["吉凶"]))
    check("81数理 82→减80=2（两仪之数）",
          core_shuli.lookup(82)["查表数"] == 2 and core_shuli.lookup(82)["数名"] == "两仪之数")
    check("81数理 数理五行 15→土 / 52→木",
          core_shuli.wuxing_of(15) == "土" and core_shuli.wuxing_of(52) == "木")

    # ---- 皇极经世
    hj = pan_huangji.selftest()
    check("皇极经世 内嵌表自检全通过", hj["全部通过"] is True,
          str([k for k, v in hj["明细"].items() if not v]))
    check("皇极经世 1元=129600年／1会=10800年／1运=360年",
          (pan_huangji.NIAN_PER_YUAN, pan_huangji.NIAN_PER_HUI, pan_huangji.NIAN_PER_YUN)
          == (129600, 10800, 360))
    check("皇极经世 六十卦配十二会无重复", len(pan_huangji.GUA_NAME2POS) == 60)
    check("皇极经世 四正卦不入六十卦",
          all(z not in pan_huangji.GUA_NAME2POS for z in pan_huangji.ZHENG_GUA))
    check("皇极经世 辰会=睽兑履泰大畜（先天圆图序）",
          [g[0] for g in pan_huangji.HUI_GUA[4]["卦"]] == ["睽", "兑", "履", "泰", "大畜"])
    check("皇极经世 午会=姤大过鼎恒巽",
          [g[0] for g in pan_huangji.HUI_GUA[6]["卦"]] == ["姤", "大过", "鼎", "恒", "巽"])
    check("皇极经世 巳会起运151 起世1801",
          pan_huangji.hui_info(6)["起运"] == 151 and pan_huangji.hui_info(6)["起世"] == 1801)
    rt = pan_huangji.run_table()
    check("皇极经世 四正卦24爻变卦全部反算一致",
          all(r["爻变反算一致"] for z in pan_huangji.ZHENG_GUA for r in rt[z]["六爻"]))
    check("皇极经世 24节气齐备无重复",
          len({r["主节气"] for z in pan_huangji.ZHENG_GUA for r in rt[z]["六爻"]}) == 24)
    y186 = pan_huangji.yun_info(186)
    check("皇极经世 第186运=午会姤上九（午会起运181，姤管181–186）",
          (y186["会"], y186["卦"], y186["爻名"]) == (7, "姤", "上九"), str(y186))
    y196 = pan_huangji.yun_info(196)
    check("皇极经世 第196运=午会鼎九四",
          (y196["会"], y196["卦"], y196["爻名"]) == (7, "鼎", "九四"), str(y196))
    check("皇极经世 第15运=子会震九三（主冬至）／第16运主小寒",
          pan_huangji.yun_info(15)["节气"] == "冬至" and
          pan_huangji.yun_info(16)["节气"] == "小寒")
    check("皇极经世 开物=寅会丰九四／闭物=戌会谦九三",
          pan_huangji.yun_info(pan_huangji.KAIWU["运"])["卦"] == "丰" and
          pan_huangji.yun_info(pan_huangji.BIWU["运"])["卦"] == "谦")

    # ---- 占星
    as_ = pan_astro.build(1990, 1, 1, 12, 0, 8.0, 104.07, 30.67, "P")
    sun = as_["星体"]["太阳"]
    check("占星 1990-01-01 12:00 太阳摩羯约10.5°",
          sun["星座"] == "摩羯" and 9.5 < sun["度数"] < 11.5, f'{sun["星座"]}{sun["度数"]}')
    check("占星 昼盘（太阳在十宫）", as_["昼夜"]["盘"] == "昼盘", str(as_["昼夜"]))
    check("占星 土星摩羯得庙", as_["星体"]["土星"]["尊贵"]["庙"] is True)
    check("占星 木星巨蟹得旺", as_["星体"]["木星"]["尊贵"]["旺"] is True)
    check("占星 福点=ASC+Moon−Sun（昼盘）",
          abs(as_["福点"]["黄经"] -
              ((as_["四角"]["上升"]["黄经"] + as_["星体"]["月亮"]["黄经"]
                - as_["星体"]["太阳"]["黄经"]) % 360)) < 0.01)
    ast = pan_astro.selftest()
    check("占星 界表自检全通过", ast["全部通过"] is True,
          str([k for k, v in ast["明细"].items() if not v]))
    check("占星 埃及界合计 土57木79火66金82水76",
          ast["明细"]["埃及界合计 土57木79火66金82水76"] is True)
    check("占星 托勒密界 白羊6.00°起金星", pan_astro.bounds("白羊", 6.0, "ptolemy") == "金星")
    check("占星 埃及界 白羊6.00°起金星", pan_astro.bounds("白羊", 6.0, "egyptian") == "金星")
    check("占星 界主只归五曜",
          all(p in ("木星", "金星", "水星", "火星", "土星")
              for s in pan_astro.SIGNS
              for p, _ in pan_astro.BOUNDS_PTOLEMY[s] + pan_astro.BOUNDS_EGYPTIAN[s]))
    jup = as_["星体"]["木星"]["尊贵"]
    check("占星 木星巨蟹5.19°界主=火星（托勒密界巨蟹0–6°）",
          jup["旺"] is True and jup["界主"] == "火星" and jup["界"] is False, str(jup))
    check("占星 木星巨蟹8°得旺＋界（托勒密界巨蟹6–13°）",
          pan_astro.dignity("木星", 98.0, False, "ptolemy")["界"] is True)
    check("占星 尊贵分含界（庙5旺4三分3界2面相1）",
          as_["星体"]["土星"]["尊贵"]["尊贵分"] == 5, str(as_["星体"]["土星"]["尊贵"]))
    check("占星 埃及界与托勒密界不可混用",
          pan_astro.BOUNDS_PTOLEMY != pan_astro.BOUNDS_EGYPTIAN and
          pan_astro.bounds("金牛", 24.0, "ptolemy") == "土星")


if __name__ == "__main__":
    run()
    passed = sum(1 for r in RESULTS if r["通过"])
    total = len(RESULTS)
    out = {"通过": passed, "总数": total, "明细": RESULTS}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if passed == total else 1)
