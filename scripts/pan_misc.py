# -*- coding: utf-8 -*-
"""
杂项确定性计算：袁天罡称骨、五运六气、择吉（建除／黄道／彭祖／宜忌）、五格剖象。
用法：
  python pan_misc.py chenggu 1990 1 1 12 [--lon 104.07]
  python pan_misc.py wuyun 2026
  python pan_misc.py zeji 2026 12 17
  python pan_misc.py wuge 张 3 三 3 丰 4
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

import core_calendar as C
import core_ganzhi as G
import core_shuli as S

# ---------------- 称骨 ----------------
def _q(liang: int, qian: int) -> float:
    return liang * 10 + qian


NIAN_GUZHONG = {}
for _gz, _v in {
    "甲子": _q(1, 2), "丙子": _q(1, 6), "戊子": _q(1, 5), "庚子": _q(0, 7), "壬子": _q(0, 5),
    "乙丑": _q(0, 9), "丁丑": _q(0, 8), "己丑": _q(0, 7), "辛丑": _q(0, 7), "癸丑": _q(0, 7),
    "丙寅": _q(0, 6), "戊寅": _q(0, 8), "庚寅": _q(0, 9), "壬寅": _q(0, 9), "甲寅": _q(1, 2),
    "丁卯": _q(0, 7), "己卯": _q(1, 9), "辛卯": _q(1, 2), "癸卯": _q(1, 2), "乙卯": _q(0, 8),
    "戊辰": _q(1, 2), "庚辰": _q(1, 2), "壬辰": _q(1, 0), "甲辰": _q(0, 8), "丙辰": _q(0, 8),
    "己巳": _q(0, 5), "辛巳": _q(0, 6), "癸巳": _q(0, 7), "乙巳": _q(0, 7), "丁巳": _q(0, 6),
    "庚午": _q(0, 9), "壬午": _q(0, 8), "甲午": _q(1, 5), "丙午": _q(1, 3), "戊午": _q(1, 9),
    "辛未": _q(0, 8), "癸未": _q(0, 7), "乙未": _q(0, 6), "丁未": _q(0, 5), "己未": _q(0, 6),
    "壬申": _q(0, 7), "甲申": _q(0, 5), "丙申": _q(0, 5), "戊申": _q(1, 4), "庚申": _q(0, 8),
    "癸酉": _q(0, 8), "乙酉": _q(1, 5), "丁酉": _q(1, 4), "己酉": _q(0, 5), "辛酉": _q(1, 6),
    "甲戌": _q(1, 5), "丙戌": _q(0, 6), "戊戌": _q(1, 4), "庚戌": _q(0, 9), "壬戌": _q(1, 0),
    "乙亥": _q(0, 9), "丁亥": _q(1, 6), "己亥": _q(0, 9), "辛亥": _q(1, 7), "癸亥": _q(0, 6),
}.items():
    NIAN_GUZHONG[_gz] = _v

YUE_GUZHONG = {1: _q(0, 6), 2: _q(0, 7), 3: _q(1, 8), 4: _q(0, 9), 5: _q(0, 5), 6: _q(1, 6),
               7: _q(0, 9), 8: _q(1, 5), 9: _q(1, 8), 10: _q(0, 8), 11: _q(0, 9), 12: _q(0, 5)}
RI_GUZHONG = {1: _q(0, 5), 2: _q(1, 0), 3: _q(0, 8), 4: _q(1, 5), 5: _q(1, 6), 6: _q(1, 5),
              7: _q(0, 8), 8: _q(1, 6), 9: _q(0, 8), 10: _q(1, 6), 11: _q(0, 9), 12: _q(1, 7),
              13: _q(0, 8), 14: _q(1, 7), 15: _q(1, 0), 16: _q(0, 8), 17: _q(0, 9),
              18: _q(1, 8), 19: _q(0, 5), 20: _q(1, 0), 21: _q(1, 0), 22: _q(0, 9),
              23: _q(0, 8), 24: _q(0, 9), 25: _q(1, 5), 26: _q(1, 8), 27: _q(0, 7),
              28: _q(0, 8), 29: _q(1, 6), 30: _q(0, 6)}
SHI_GUZHONG = {"子": _q(1, 6), "丑": _q(0, 6), "寅": _q(0, 7), "卯": _q(1, 0), "辰": _q(0, 9),
               "巳": _q(1, 6), "午": _q(1, 0), "未": _q(0, 8), "申": _q(0, 8), "酉": _q(0, 9),
               "戌": _q(0, 6), "亥": _q(0, 6)}

CHENGGU_GE = {
    "二两二": "身寒骨冷苦伶仃，此命推来生乞人。碌碌巴巴无度日，终年打拱过平年。",
    "二两三": "此命推来骨自轻，求谋作事事难成。妻儿兄弟应难许，别处他乡作散人。",
    "二两四": "此命推来福禄无，门庭困苦总难营。六亲骨肉皆无靠，流到他乡作老翁。",
    "二两五": "此命推来祖业微，门庭营度似稀奇。六亲骨肉如冰炭，一生勤劳自把持。",
    "二两六": "平生衣禄苦中求，独自经营事不休。离祖出门宜早计，晚来衣禄自无忧。",
    "二两七": "一生作事少商量，难靠祖宗作主张。独马单枪空做去，早来晚岁部无长。",
    "二两八": "一生作事似飘蓬，祖宗产业在梦中。若不过房并改姓，也当移徙两三通。",
    "二两九": "初年运限未曾享，纵有功名在后底。须过四旬绕可上，移居改姓始为良。",
    "三两": "劳劳碌碌苦中求，东走西奔何日休。若使终身勤与俭，老来稍可免忧愁。",
    "三两一": "忙忙碌碌苦中求，何日云开见日头。难得祖基家可立，中年衣食渐无忧。",
    "三两二": "初年运蹇事难谋，渐有财源如水流。到得中年衣食旺，那时名利一齐来。",
    "三两三": "早年做事事难成，百计徒劳枉费心。半世自如流水去，后来运到得黄金。",
    "三两四": "此命福气果如何，僧道门中衣禄多。离祖出家方得妙，终朝拜佛念彌陀。",
    "三两五": "平生福量不周全，祖业根基觉少传。营业生涯宜守旧，时来衣食胜从前。",
    "三两六": "不须劳碌过平生，独自成家福不轻。早有福星常照命，任君行去百般成。",
    "三两七": "此命般般事不成，弟兄少力自孤成。虽然祖业须微有，来得明时去得明。",
    "三两八": "一生骨肉最清高，早入黄门姓名标。待看看将三十六，蓝袍脱去换红袍。",
    "三两九": "此命终身运不穷，劳劳作事尽皆空。苦心竭力成家计，到得那时在梦中。",
    "四两": "生平衣禄是绵长，件件心中自主张。前面风霜多受过，后来必定享安康。",
    "四两一": "此命推来事不同，为人能干略凡庸。中年还有逍遥福，不比前年运未通。",
    "四两二": "得宽怀处且宽怀，何用双眉皱不开。若使中年命运济，那时名利一齐来。",
    "四两三": "为人心性最聪明，作事轩昂近贵人。衣禄一生天数定，不须劳碌是丰享。",
    "四两四": "来事由天莫苦求，须知福禄胜前途。当年财帛难如意，晚景欣然便不忧。",
    "四两五": "名利推来竟若何，前途辛苦后奔波。命中难养男与女，骨肉扶持也不多。",
    "四两六": "东西南北尽皆空，出姓移名更觉隆。衣禄无亏天数定，中年晚景一般同。",
    "四两七": "此命推来旺末年，妻荣子贵自怡然。平生原有滔滔福，可有财源如水源。",
    "四两八": "幼年运道未曾享，若是蹉跎再不兴。兄弟六亲皆无靠，一身事业晚年成。",
    "四两九": "此命推来福不轻，自成自立耀门庭。从来富贵人亲近，使婢差奴过一生。",
    "五两": "为名为利终日劳，中年福禄也多遭。老来是有财星照，不比前番日下高。",
    "五两一": "一世荣华事事通，不须劳碌自享丰。弟兄叔侄皆如意，家业成时福禄宏。",
    "五两二": "一世享通事事能，不须劳思自然能。家族欣然心皆好，家业丰享自称心。",
    "五两三": "此格推来气像真，兴家发达在其中。一生福禄安排家，欲是人间一富翁。",
    "五两四": "此命推来厚且清，诗画满腹看功成。丰衣足食自然稳，正是人间有福人。",
    "五两五": "走马扬鞭争名利，少年做事费筹谋。一朝福禄源源至，富贵荣华耀六亲。",
    "五两六": "此格推来礼义通，一生福禄用无穷。甜酸苦辣皆尝过，财源滚滚稳且丰。",
    "五两七": "福禄丰盈万事全，一生荣耀显双亲。名扬威振人钦敬，处世逍遥似遇春。",
    "五两八": "平生福禄自然来，名利双全福禄偕。雁塔题名为贵客，紫袍玉带走金阶。",
    "五两九": "细推此格妙且清，必定财高礼义通。甲第之中应有分，扬鞭走马显威荣。",
    "六两": "一朝金榜快题名，显祖荣宗立大功。衣食定然原裕足，田园财帛更丰盛。",
    "六两一": "不作朝中金榜客，定为世上一财翁。聪明天赋经书熟，名显高科自是荣。",
    "六两二": "此命推来福不穷，读书必定显亲宗。紫衣金带为卿相，富贵荣华皆可同。",
    "六两三": "命主为官福禄长，得来富贵定非常。名题雁塔传金榜，定中高科天下扬。",
    "六两四": "此格威权不可挡，紫袍金带坐高望。荣华富贵虽能及，积玉堆金满储仓。",
    "六两五": "细推此命福不轻，安国安邦极品人。文纷雕梁徽富贵，威声照耀四方闻。",
    "六两六": "此格人间一福人，堆金积玉满堂春。从来富贵由天定，正勿垂绅谒圣君。",
    "六两七": "此命生来福自宏，田园家业最高隆。平生衣禄丰盈足，一世荣华万事通。",
    "六两八": "富贵由大莫苦求，万金家计不须谋。十年不比前番事，祖业根基水上舟。",
    "六两九": "君是人间前禄星，一生富贵众人钦。纵然福禄由天定，安享荣华过一生。",
    "七两": "此命推来福不轻，不须愁虑苦劳心。一生天定衣与禄，富贵荣华主一生。",
    "七两一": "此命生来大不同，公侯卿相在其中。一生自有逍遥福，富贵荣华极品隆。",
}
_CN_NUM = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]


def _fmt(v: int) -> str:
    liang, qian = divmod(v, 10)
    if qian == 0:
        return f"{_CN_NUM[liang]}两"
    return f"{_CN_NUM[liang]}两{_CN_NUM[qian]}钱" if liang else f"{_CN_NUM[qian]}钱"


def _ge_name(v: int) -> str:
    liang, qian = divmod(v, 10)
    if qian == 0:
        return f"{_CN_NUM[liang]}两"
    return f"{_CN_NUM[liang]}两{_CN_NUM[qian]}"


def chenggu(y, m, d, h, minute=0, lon=None, use_tst=False, tz=8.0,
            lunar=False, leap=False, ambiguous=None, city=None) -> dict:
    """袁天罡称骨。默认标准时（仅还原夏令时）；use_tst=True 才用真太阳时。"""
    dt, detail = C.resolve_input_time(y, m, d, h, minute, lunar=lunar, leap=leap,
                                      lon=lon, tz=tz, use_tst=use_tst,
                                      ambiguous=ambiguous, city=city)
    l = C.Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0).getLunar()
    ec = l.getEightChar()
    nian_gz = l.getYearInGanZhi()          # 称骨以农历正月初一换年（非立春）
    yue = abs(l.getMonth())
    ri = l.getDay()
    shi_zhi = ec.getTime()[1]
    a = NIAN_GUZHONG[nian_gz]
    b = YUE_GUZHONG[yue]
    c = RI_GUZHONG[ri]
    e = SHI_GUZHONG[shi_zhi]
    total = a + b + c + e
    key = _ge_name(total)
    return {
        "口径声明": {
            "历法": "以农历年、农历月、农历日、时辰计",
            "年界": "称骨以农历正月初一换年（非立春）",
            "闰月": "闰月按同月骨重计（各家有异）",
            "时间口径": "标准时（钟表时间，已还原 1986–1991 夏令时）；加 --tst 才改用真太阳时",
            "来源": "袁天罡称骨算命法通行表（年 60 干支、月 12、日 30、时 12）",
        },
        "输入与校正": detail,
        "农历": {"年": nian_gz, "月": yue, "日": ri, "时辰": shi_zhi,
                "是否闰月": l.getMonth() < 0},
        "骨重": {"年": _fmt(a), "月": _fmt(b), "日": _fmt(c), "时": _fmt(e)},
        "总重": _fmt(total),
        "称骨歌": {"格": key, "歌": CHENGGU_GE.get(key, "超出称骨歌范围（二两二至七两一）")},
        "自检": {"农历月日在表范围内": 1 <= yue <= 12 and 1 <= ri <= 30,
                "时辰与钟点一致": shi_zhi == G.ZHI[C.shichen_index(dt)],
                "总重在称骨歌范围内(二两二至七两一)": 22 <= total <= 71,
                "总重=四段之和": total == NIAN_GUZHONG[nian_gz] + YUE_GUZHONG[yue]
                                + RI_GUZHONG[ri] + SHI_GUZHONG[shi_zhi]},
    }


# ---------------- 五运六气 ----------------
LIUQI = ["厥阴风木", "少阴君火", "太阴湿土", "少阳相火", "阳明燥金", "太阳寒水"]
ZHUQI = ["厥阴风木", "少阴君火", "少阳相火", "太阴湿土", "阳明燥金", "太阳寒水"]
WUYUN = {"甲": "土", "己": "土", "乙": "金", "庚": "金", "丙": "水", "辛": "水",
         "丁": "木", "壬": "木", "戊": "火", "癸": "火"}
WUYUN_ORDER = ["木", "火", "土", "金", "水"]
SITIAN_ZAIQUAN = {
    "子": ("少阴君火", "阳明燥金"), "午": ("少阴君火", "阳明燥金"),
    "丑": ("太阴湿土", "太阳寒水"), "未": ("太阴湿土", "太阳寒水"),
    "寅": ("少阳相火", "厥阴风木"), "申": ("少阳相火", "厥阴风木"),
    "卯": ("阳明燥金", "少阴君火"), "酉": ("阳明燥金", "少阴君火"),
    "辰": ("太阳寒水", "太阴湿土"), "戌": ("太阳寒水", "太阴湿土"),
    "巳": ("厥阴风木", "少阳相火"), "亥": ("厥阴风木", "少阳相火"),
}
TIANFU = {"乙卯", "乙酉", "丙辰", "丙戌", "丁巳", "丁亥", "戊子", "戊午", "戊寅", "戊申",
          "己丑", "己未"}
SUIHUI = {"甲辰", "甲戌", "己丑", "己未", "乙酉", "丙子", "丁卯", "戊午"}
TAIYI_TIANFU = {"乙酉", "戊午", "己丑", "己未"}
TONG_TIANFU = {"甲辰", "甲戌", "庚子", "庚午", "壬寅", "壬申"}
TONG_SUIHUI = {"辛丑", "辛未", "癸卯", "癸巳", "癸酉", "癸亥"}


def wuyun(year: int) -> dict:
    s = C.Solar.fromYmdHms(year, 6, 1, 12, 0, 0).getLunar()
    gz = s.getYearInGanZhiByLiChun()
    gan, zhi = gz[0], gz[1]
    yun = WUYUN[gan]
    taiguo = gan in "甲丙戊庚壬"
    sitian, zaiquan = SITIAN_ZAIQUAN[zhi]
    i3 = LIUQI.index(sitian)
    keqi = [LIUQI[(i3 - 2 + k) % 6] for k in range(6)]
    i0 = WUYUN_ORDER.index(yun)
    keyun = []
    for k in range(5):
        yy = WUYUN_ORDER[(i0 + k) % 5]
        keyun.append(yy + ("太过" if (taiguo if k % 2 == 0 else not taiguo) else "不及"))
    tags = []
    if gz in TIANFU:
        tags.append("天符")
    if gz in SUIHUI:
        tags.append("岁会")
    if gz in TAIYI_TIANFU:
        tags.append("太乙天符")
    if gz in TONG_TIANFU:
        tags.append("同天符")
    if gz in TONG_SUIHUI:
        tags.append("同岁会")
    return {
        "口径声明": {
            "主气": "六步固定：初厥阴风木、二少阴君火、三少阳相火、四太阴湿土、五阳明燥金、终太阳寒水；起于大寒，每步 60 日 87.5 刻",
            "客气": "司天为三之气、在泉为终之气；六气按厥阴→少阴→太阴→少阳→阳明→太阳次序排布",
            "中运": "甲己土、乙庚金、丙辛水、丁壬木、戊癸火；阳干太过、阴干不及",
            "客运": "从中运起初运，按木火土金水相生次序，太少相间",
            "年干支": "以立春换年",
            "同化": "运气同化共 26 年（天符 12、岁会 8、太乙天符 4、同天符 6、同岁会 6，去重后 26）",
        },
        "年份": year, "干支": gz,
        "中运": {"五运": yun, "太过不及": "太过" if taiguo else "不及",
                "运": f"{'太' if taiguo else '少'}{yun}"},
        "司天": sitian, "在泉": zaiquan,
        "六步": [{"步": ["初之气", "二之气", "三之气", "四之气", "五之气", "终之气"][k],
                 "主气": ZHUQI[k], "客气": keqi[k]} for k in range(6)],
        "客运": keyun,
        "运气同化": tags if tags else ["无"],
        "自检": {"司天为三之气": keqi[2] == sitian, "在泉为终之气": keqi[5] == zaiquan},
    }


# ---------------- 择吉 ----------------
JIANCHU12 = ["建", "除", "满", "平", "定", "执", "破", "危", "成", "收", "开", "闭"]
HUANGDAO12 = ["青龙", "明堂", "天刑", "朱雀", "金匮", "天德",
              "白虎", "玉堂", "天牢", "玄武", "司命", "勾陈"]


def zeji(y, m, d) -> dict:
    C.validate_solar_date(y, m, d)
    l = C.Solar.fromYmdHms(y, m, d, 12, 0, 0).getLunar()
    jianchu = l.getZhiXing()
    tianshen = l.getDayTianShen()
    ts_type = l.getDayTianShenType()
    return {
        "口径声明": {
            "十二建除": "建除满平定执破危成收开闭，从月建上起建，交节叠两值日",
            "黄道十二神": "青龙、明堂、天刑、朱雀、金匮、天德、白虎、玉堂、天牢、玄武、司命、勾陈；阳神顺行六阳辰、阴神顺行六阴辰",
            "口诀": "建满平收黑，除危定执黄，成开皆可用，破闭不可当",
            "宜忌": "取自 lunar_python（寿星天文历数据），不同通书版本有出入，须以所用通书为准",
        },
        "日期": f"{y}-{m:02d}-{d:02d}",
        "农历": f"{l.getYearInGanZhi()}年 {l.getMonthInChinese()}月{l.getDayInChinese()}",
        "干支": {"年": l.getYearInGanZhi(), "月": l.getMonthInGanZhi(),
                "日": l.getDayInGanZhi()},
        "建除": jianchu,
        "黄道十二神": {"神": tianshen, "类型": ts_type},
        "二十八宿": {"宿": l.getXiu(), "七曜": l.getXiuLuck()},
        "彭祖百忌": {"天干": l.getPengZuGan(), "地支": l.getPengZuZhi()},
        "宜": l.getDayYi(),
        "忌": l.getDayJi(),
        "自检": {"建除在十二值日内": jianchu in JIANCHU12,
                "黄道神在十二神内": tianshen in HUANGDAO12,
                "黄道类型与口诀一致": (ts_type == "黄道") ==
                                  (jianchu in ("除", "危", "定", "执", "成", "开")),
                "日干支与儒略日一致": l.getDayInGanZhi() == C.day_ganzhi(y, m, d)},
    }


# ---------------- 五格剖象 ----------------
def wuge(xing: str, xing_bh: list[int], ming: str, ming_bh: list[int]) -> dict:
    """五格剖象（熊崎健翁系，1930 年代经台湾、香港传入中国）。"""
    if len(xing_bh) != len(xing) or len(ming_bh) != len(ming):
        raise C.InputError(f"笔画数与字数不符：姓「{xing}」{len(xing)} 字给了 {len(xing_bh)} 个笔画，"
                           f"名「{ming}」{len(ming)} 字给了 {len(ming_bh)} 个笔画")
    if not xing or not ming:
        raise C.InputError("姓与名都不能为空")
    if any(v <= 0 for v in list(xing_bh) + list(ming_bh)):
        raise C.InputError("笔画数必须为正整数")
    tiange = sum(xing_bh) + (1 if len(xing_bh) == 1 else 0)
    renge = xing_bh[-1] + ming_bh[0]
    dige = sum(ming_bh) + (1 if len(ming_bh) == 1 else 0)
    zongge = sum(xing_bh) + sum(ming_bh)
    waige = tiange + dige - renge
    # 外格的独立推导（通行口径：姓首字＋名末字，单姓／单名各补 1，单姓单名得 2）
    if len(xing_bh) == 1 and len(ming_bh) == 1:
        exp_waige = 2
    elif len(xing_bh) == 1:
        exp_waige = ming_bh[-1] + 1
    elif len(ming_bh) == 1:
        exp_waige = xing_bh[0] + 1
    else:
        exp_waige = xing_bh[0] + ming_bh[-1]
    _wx = {1: "木", 2: "木", 3: "火", 4: "火", 5: "土", 6: "土", 7: "金", 8: "金",
           9: "水", 0: "水"}
    ge = {"天格": tiange, "人格": renge, "地格": dige, "外格": waige, "总格": zongge}
    return {
        "口径声明": {
            "流派": "五格剖象为日本熊崎健翁所创，1930 年代经台湾（白玉光／白惠文）与香港传入中国",
            "笔画": "以《康熙字典》繁体（旧字体）笔画为准，脚本须由调用方提供笔画数；"
                    "另有按新字体计笔画之流派，五格数值会变，须声明",
            "计算": "天格＝姓笔画和（单姓+1）；人格＝姓末字+名首字；地格＝名笔画和（单名+1）；"
                    "外格＝天格＋地格−人格（＝姓首字＋名末字，单姓／单名各补 1，单姓单名为 2）；"
                    "总格＝全部笔画和",
            "三才": "天格／人格／地格尾数定五行：1、2 木，3、4 火，5、6 土，7、8 金，9、0 水",
            "81数理": "吉凶分级以熊崎健翁原表为主（大吉27／吉8／中吉15／凶31）；"
                      "易卜版（大吉26／吉8／半吉17／凶28／大凶2）与豆丁版（大吉30／吉2／半吉15／凶33／大凶1）"
                      "逐数并列输出，不隐去差异。判词取中文流通版四字诀，不作为分级依据",
            "超81": "减 80 循环（熊崎式／中文主流）；另有「减 81」流派，须声明",
        },
        "姓名": xing + ming,
        "笔画": {"姓": dict(zip(xing, xing_bh)), "名": dict(zip(ming, ming_bh))},
        "五格": ge,
        "三才": {"配置": f"{_wx[tiange % 10]}-{_wx[renge % 10]}-{_wx[dige % 10]}",
                "天格": _wx[tiange % 10], "人格": _wx[renge % 10], "地格": _wx[dige % 10]},
        "数理": {k: S.lookup(v) for k, v in ge.items()},
        "自检": {"外格=姓首字+名末字(单姓单名补2)": waige == exp_waige,
                "总格=姓笔画和+名笔画和": zongge == sum(xing_bh) + sum(ming_bh),
                "人格=姓末字+名首字": renge == xing_bh[-1] + ming_bh[0],
                "天格=姓和(单姓+1)": tiange == sum(xing_bh) + (1 if len(xing_bh) == 1 else 0),
                "地格=名和(单名+1)": dige == sum(ming_bh) + (1 if len(ming_bh) == 1 else 0),
                "五格皆为正": all(v > 0 for v in ge.values())},
    }


def shuli(n: int) -> dict:
    """单查一个数理（可超过 81，自动减 80 循环）。"""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise C.InputError(f"数理必须是正整数，收到 {n!r}")
    r = S.lookup(n)
    r["口径声明"] = {
        "主表": "熊崎健翁原表（4 级：大吉 27／吉 8／中吉 15／凶 31）",
        "并列": "易卜流通版（5 级）、豆丁流通版（5 级）逐数并列，不隐去差异",
        "判词": "中文流通版四字诀，不作为分级依据",
        "超81": "减 80 循环；另有「减 81」流派，须声明",
    }
    r["自检"] = {"查表数在1–81内": 1 <= r["查表数"] <= 81,
                "超81按减80循环": r["查表数"] == (n - 1) % 80 + 1,
                "三套分级皆已给出": all(k in r["吉凶"] for k in
                                  ("熊崎原表（主）", "易卜流通版", "豆丁流通版"))}
    return r


def shuli_diff() -> dict:
    """三套 81 数理分级的全部分歧。"""
    d = S.diff_table()
    by_k = {}
    for row in d:
        by_k[row["熊崎原表"]] = by_k.get(row["熊崎原表"], 0) + 1
    return {
        "口径声明": "熊崎原表为主；易卜版、豆丁版为中文流通版，三者分级不一致处逐数并列",
        "分歧数": len(d),
        "明细": d,
        "自检": {
            "分歧明细无重复数": len(d) == len({r["数"] for r in d}),
            "分歧数=12（熊崎 vs 易卜，中吉≡半吉）": len(S.diff_kumazaki_yibyi()) == 12,
            "分歧各数均在1–81内": all(1 <= r["数"] <= 81 for r in d),
        },
    }


if __name__ == "__main__":
    import sys

    import core_io
    core_io.use_utf8_stdout()

    ap = argparse.ArgumentParser(
        epilog="五格用法：python pan_misc.py wuge <姓> <姓各字笔画,逗号分隔> <名> <名各字笔画,逗号分隔>\n"
               "例：python pan_misc.py wuge 张 11 三丰 3,4")
    ap.add_argument("mode", choices=["chenggu", "wuyun", "zeji", "wuge", "shuli",
                                     "shuli-diff", "shuli-selftest"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--city", type=str, default=None)
    ap.add_argument("--tz", type=float, default=None)
    ap.add_argument("--tst", action="store_true", help="改用真太阳时（须给 --lon 或 --city）")
    ap.add_argument("--lunar", action="store_true", help="输入为农历日期")
    ap.add_argument("--leap", action="store_true", help="农历闰月（须配合 --lunar）")
    ap.add_argument("--dst-ambiguous", choices=["dst", "standard"], default=None)
    a = ap.parse_args()

    # 各模式的位置参数个数：多传、少传都报错，不静默忽略
    NEED = {"chenggu": (4, 5), "wuyun": (1, 1), "zeji": (3, 3), "wuge": (4, 4),
            "shuli": (1, 1), "shuli-diff": (0, 0), "shuli-selftest": (0, 0)}
    lo, hi = NEED[a.mode]
    if not lo <= len(a.args) <= hi:
        if a.mode == "wuge":
            ap.error(f"wuge 恰好需要 4 个参数：<姓> <姓各字笔画,逗号分隔> <名> <名各字笔画,逗号分隔>；"
                     f"当前收到 {len(a.args)} 个：{a.args}。"
                     f"多字名请把笔画合并写在一个参数里，例：wuge 张 11 三丰 3,4")
        if lo == hi:
            ap.error(f"{a.mode} 恰好需要 {lo} 个参数，收到 {len(a.args)} 个：{a.args}")
        ap.error(f"{a.mode} 需要 {lo}–{hi} 个参数，收到 {len(a.args)} 个：{a.args}")

    # 只有称骨用到时间类选项，其余模式给了就必须报错而不是忽略
    if a.mode != "chenggu":
        used = [k for k, v in (("--lon", a.lon), ("--city", a.city), ("--tz", a.tz),
                               ("--tst", a.tst), ("--lunar", a.lunar), ("--leap", a.leap),
                               ("--dst-ambiguous", a.dst_ambiguous))
                if v not in (None, False)]
        if used:
            ap.error(f"{a.mode} 不接受时间类参数（收到 {'、'.join(used)}）；"
                     f"这些参数只有 chenggu 用得到")

    def _ints(vals, label):
        try:
            return [int(x) for x in vals]
        except ValueError:
            ap.error(f"{label} 必须是整数，收到 {vals}")

    tz = 8.0 if a.tz is None else a.tz
    try:
        if a.mode == "chenggu":
            y, m, d, h = _ints(a.args[:4], "chenggu 的 年 月 日 时")
            mi = _ints(a.args[4:5], "chenggu 的 分")[0] if len(a.args) > 4 else 0
            out = chenggu(y, m, d, h, mi, a.lon, use_tst=a.tst, tz=tz,
                          lunar=a.lunar, leap=a.leap, ambiguous=a.dst_ambiguous, city=a.city)
        elif a.mode == "wuyun":
            out = wuyun(_ints(a.args, "wuyun 的年份")[0])
        elif a.mode == "zeji":
            y, m, d = _ints(a.args, "zeji 的 年 月 日")
            out = zeji(y, m, d)
        elif a.mode == "shuli":
            out = shuli(_ints(a.args, "shuli 的数理")[0])
        elif a.mode == "shuli-diff":
            out = shuli_diff()
        elif a.mode == "shuli-selftest":
            out = S.selftest()
        else:
            try:
                xb = [int(x) for x in a.args[1].split(",")]
                mb = [int(x) for x in a.args[3].split(",")]
            except ValueError:
                ap.error("笔画参数必须是数字，多个字用英文逗号分隔，例：wuge 张 11 三丰 3,4")
            out = wuge(a.args[0], xb, a.args[2], mb)
    except C.InputError as e:
        print(f"输入错误：{e}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
