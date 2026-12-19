# -*- coding: utf-8 -*-
"""
子平八字排盘（确定性计算层）。
用法：
  python pan_bazi.py 1990 1 1 12 0 男 --city 成都 [--late-zi next_day|same_day]
  python pan_bazi.py 1990 1 1 12 0 男 --lon 104.07 [--tz 8] [--no-tst]
  python pan_bazi.py 2023 2 15 12 0 男 --lunar [--leap] --city 成都   # 农历输入
输出 JSON 盘面。解读由模型完成，本脚本只负责算得准。
输入缺失／非法／有歧义时以退出码 2 终止，绝不静默降级。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta

from lunar_python import Solar

import core_ganzhi as G
import core_calendar as C

SHICHEN_NAME = list(G.ZHI)


def build(year, month, day, hour, minute, gender, lon=None, use_tst=True,
          late_zi="next_day", tz=8.0, lunar=False, leap=False, ambiguous=None, city=None):
    """返回完整八字盘面 dict。gender: '男'/'女'。"""
    if late_zi not in ("next_day", "same_day"):
        raise C.InputError(f"late_zi 必须是 next_day 或 same_day，收到 {late_zi!r}")
    C.validate_gender(gender)
    dt, detail = C.resolve_input_time(year, month, day, hour, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst, ambiguous=ambiguous,
                                      city=city)
    detail["性别"] = gender

    near, boundary = C.near_shichen_boundary(dt)
    detail["距时辰交界<5分钟"] = near
    if near:
        detail["交界点"] = boundary
        detail["警告"] = "出生时刻靠近时辰交界，须请用户确认精确时间或选定定盘方式"

    solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    lunar_obj = solar.getLunar()
    ec = lunar_obj.getEightChar()
    sect = 1 if late_zi == "next_day" else 2
    ec.setSect(sect)

    pillars = {"year": ec.getYear(), "month": ec.getMonth(), "day": ec.getDay(), "time": ec.getTime()}
    day_gan = pillars["day"][0]
    day_zhi = pillars["day"][1]

    table = {}
    for k, gz in pillars.items():
        g, z = gz[0], gz[1]
        table[k] = {
            "干支": gz,
            "天干十神": G.shishen(day_gan, g) if k != "day" else "日主",
            "地支藏干": [{"干": cg, "五行": G.GAN_WX[cg], "十神": G.shishen(day_gan, cg),
                        "权重": w} for cg, w in G.CANGGAN[z]],
            "纳音": G.nayin(g, z),
            "旬空": "".join(G.xunkong(g, z)),
            "长生(本干口径)": G.changsheng(g, z),
            "长生(日干口径)": G.changsheng_by_daygan(day_gan, z),
        }

    zhis = [pillars[k][1] for k in ("year", "month", "day", "time")]
    gans = [pillars[k][0] for k in ("year", "month", "day", "time")]

    # 大运
    yun = ec.getYun(1 if gender == "男" else 0, sect=sect)
    dayun = []
    for d in yun.getDaYun():
        if d.getIndex() == 0:
            continue
        dayun.append({
            "序号": d.getIndex(), "干支": d.getGanZhi(),
            "起止年份": f"{d.getStartYear()}-{d.getEndYear()}",
            "起止虚岁": f"{d.getStartAge()}-{d.getEndAge()}",
        })

    # 流年（以立春换年）
    cur_year = datetime.now().year
    liunian = []
    for y in range(cur_year, cur_year + 20):
        idx = (y - 4) % 60
        liunian.append({"年份": y, "干支": G.jiazi_at(idx)})

    out = {
        "口径声明": {
            "历法": "公历输入（--lunar 时为农历），节气按定气（寿星天文历数据，lunar_python）",
            "真太阳时": "启用" if use_tst else "未启用（--no-tst，按标准时钟表时间）",
            "夏令时": "1986–1991 年中国夏令时按国务院通知还原；起止日的不存在／歧义时刻会报错而非静默选择",
            "晚子时": "23:00 起算次日（子初换日）" if late_zi == "next_day" else "23:00 仍算当日（子正换日）",
            "年柱": "以立春交节换年",
            "月柱": "以十二节交节换月",
            "起运": "阳男阴女顺排数至下一节，阴男阳女逆排数至上一节；3天=1年、1天=4个月、1时辰=10天",
            "藏干权重": "本气/中气/余气 = 6:3:1（午、亥为 7:3）",
            "十二长生": "同时给出「各柱本干」与「日干」两种口径",
        },
        "输入与校正": detail,
        "农历": {"年": lunar_obj.getYearInGanZhi(), "月": lunar_obj.getMonthInChinese() + "月",
                "日": lunar_obj.getDayInChinese(), "是否闰月": lunar_obj.getMonth() < 0},
        "四柱": pillars,
        "盘面明细": table,
        "日主": {"天干": day_gan, "五行": G.GAN_WX[day_gan], "阴阳": G.GAN_YY[day_gan]},
        "五行统计(含藏干权重)": G.wuxing_count(pillars),
        "地支关系": G.relations(zhis),
        "天干关系": {
            "天干五合": [f"{a}{b}合" for a, b in zip(gans, gans[1:]) if _gan_he(a, b)],
        },
        "神煞": G.shensha(day_gan, pillars["year"][1], pillars["month"][1], day_zhi, zhis),
        "节气": C.prev_next_jie(dt),
        "大运": {
            "方向": "顺排" if yun.isForward() else "逆排",
            "起运时刻": yun.getStartSolar().toYmdHms(),
            "起运年数": yun.getStartYear(), "起运月数": yun.getStartMonth(),
            "起运天数": yun.getStartDay(),
            "列表": dayun,
        },
        "流年(未来20年)": liunian,
        "自检": {},
    }

    # 自检：每项都必须可能为假，禁止恒真
    expect_day = C.day_ganzhi(dt.year, dt.month, dt.day)
    if late_zi == "next_day" and dt.hour == 23:
        nxt = dt + timedelta(days=1)
        expect_day = C.day_ganzhi(nxt.year, nxt.month, nxt.day)
    checks = []
    checks.append(("日干支与儒略日一致（含晚子时口径）", pillars["day"] == expect_day))
    checks.append(("四柱干支合法", all(len(v) == 2 and v[0] in G.GAN and v[1] in G.ZHI
                                     for v in pillars.values())))
    checks.append(("十神自洽", table["month"]["天干十神"] in
                   {"比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印"}))
    checks.append(("时柱地支与时辰序号一致",
                   pillars["time"][1] == G.ZHI[C.shichen_index(dt)]))
    out["自检"] = {k: bool(v) for k, v in checks}
    return out


def _gan_he(a: str, b: str) -> bool:
    he = {"甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛", "辛": "丙",
          "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊"}
    return he.get(a) == b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("year", type=int)
    ap.add_argument("month", type=int)
    ap.add_argument("day", type=int)
    ap.add_argument("hour", type=int)
    ap.add_argument("minute", type=int)
    ap.add_argument("gender", choices=["男", "女"])
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--city", type=str, default=None)
    ap.add_argument("--tz", type=float, default=8.0)
    ap.add_argument("--no-tst", action="store_true")
    ap.add_argument("--lunar", action="store_true", help="输入为农历日期")
    ap.add_argument("--leap", action="store_true", help="农历闰月（须配合 --lunar）")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None,
                    help="夏令时结束日 01:00–01:59 出现两次时指定归属")
    ap.add_argument("--late-zi", choices=["next_day", "same_day"], default="next_day")
    a = ap.parse_args()
    try:
        out = build(a.year, a.month, a.day, a.hour, a.minute, a.gender,
                    lon=a.lon, use_tst=not a.no_tst, late_zi=a.late_zi, tz=a.tz,
                    lunar=a.lunar, leap=a.leap, ambiguous=a.dst_ambiguous, city=a.city)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    import core_io
    core_io.use_utf8_stdout()
    main()
