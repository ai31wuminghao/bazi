# -*- coding: utf-8 -*-
"""
历算核心：儒略日、干支纪日、真太阳时、均时差、中国夏令时、节气与农历。
依赖：lunar_python（节气/农历/干支），可选 sxtwl（节气交叉校验）。
所有排盘脚本共用本模块，禁止各自实现历算。
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

from lunar_python import Solar

# 常用出生地经度（东经为正）。查不到时必须向用户索取经度，禁止默认 120°。
CITY_LON = {
    "北京": 116.41, "上海": 121.47, "广州": 113.26, "深圳": 114.06, "成都": 104.07,
    "重庆": 106.55, "杭州": 120.16, "南京": 118.80, "武汉": 114.31, "西安": 108.95,
    "天津": 117.20, "苏州": 120.59, "长沙": 112.94, "郑州": 113.63, "青岛": 120.38,
    "济南": 117.00, "合肥": 117.28, "福州": 119.30, "厦门": 118.09, "南昌": 115.86,
    "昆明": 102.83, "贵阳": 106.63, "南宁": 108.37, "海口": 110.32, "太原": 112.55,
    "石家庄": 114.51, "沈阳": 123.43, "长春": 125.32, "哈尔滨": 126.54, "大连": 121.61,
    "兰州": 103.83, "银川": 106.23, "西宁": 101.78, "乌鲁木齐": 87.62, "拉萨": 91.11,
    "呼和浩特": 111.75, "宜宾": 104.64, "绵阳": 104.68, "泸州": 105.44, "南充": 106.11,
    "香港": 114.17, "澳门": 113.54, "台北": 121.56, "高雄": 120.30,
}


def jdn(y: int, m: int, d: int) -> int:
    """公历日期的儒略日数（格里历，0h UT）。"""
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def day_ganzhi(y: int, m: int, d: int) -> str:
    """日干支（以 JDN 推算，1900-01-01 = 甲戌 校验点）。"""
    from core_ganzhi import GAN, ZHI
    n = jdn(y, m, d)
    # 校验：1949-10-01 为甲子日（JDN 2433191）
    idx = (n + 49) % 60
    return GAN[idx % 10] + ZHI[idx % 12]


def equation_of_time(y: int, m: int, d: int) -> float:
    """均时差（分钟），Spencer (1971) 公式，精度约 ±0.5 分钟。"""
    n = jdn(y, m, d) - jdn(y, 1, 1) + 1
    b = 2 * math.pi * (n - 1) / 365.0
    return 229.18 * (0.000075 + 0.001868 * math.cos(b) - 0.032077 * math.sin(b)
                     - 0.014615 * math.cos(2 * b) - 0.040849 * math.sin(2 * b))


def china_dst(y: int, m: int, d: int, h: int) -> bool:
    """
    中国夏令时（1986–1991）：每年 4 月第二个星期日 02:00 至 9 月第二个星期日 02:00，
    钟表拨快 1 小时。排盘须先还原为北京时间。
    """
    if y < 1986 or y > 1991:
        return False
    def second_sunday(month):
        first = datetime(y, month, 1)
        offset = (6 - first.weekday()) % 7  # weekday(): 周一=0 … 周日=6
        first_sun = 1 + offset
        return first_sun + 7
    start = datetime(y, 4, second_sunday(4), 2, 0)
    end = datetime(y, 9, second_sunday(9), 2, 0)
    cur = datetime(y, m, d, h, 0)
    return start <= cur < end


def true_solar_time(dt: datetime, lon: float, tz_offset: float = 8.0,
                    apply_dst: bool = True) -> tuple[datetime, dict]:
    """
    真太阳时校正。
    公式：真太阳时 = 钟表时间(已还原夏令时) + (经度 − 时区中央经线) × 4 分钟 + 均时差
    返回 (校正后时间, 校正明细)。
    """
    base = dt
    dst = False
    if apply_dst and china_dst(dt.year, dt.month, dt.day, dt.hour):
        base = dt - timedelta(hours=1)
        dst = True
    central = tz_offset * 15.0
    lon_min = (lon - central) * 4.0
    eot = equation_of_time(base.year, base.month, base.day)
    total = lon_min + eot
    corrected = base + timedelta(minutes=total)
    detail = {
        "原始钟表时间": dt.strftime("%Y-%m-%d %H:%M"),
        "夏令时还原": dst,
        "经度": lon,
        "时区中央经线": central,
        "经度差校正(分钟)": round(lon_min, 2),
        "均时差(分钟)": round(eot, 2),
        "合计校正(分钟)": round(total, 2),
        "真太阳时": corrected.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return corrected, detail


def shichen_index(dt: datetime) -> int:
    """时辰序号（0=子）。23:00–00:59 为子时。"""
    h = dt.hour
    return ((h + 1) // 2) % 12


def near_shichen_boundary(dt: datetime, minutes: int = 5) -> tuple[bool, str]:
    """是否距时辰交界不足 minutes 分钟（默认 5 分钟）。"""
    idx = shichen_index(dt)
    # 时辰交界点：23:00, 01:00, 03:00 ...
    for hh in range(24):
        cand = dt.replace(hour=hh, minute=0, second=0, microsecond=0)
        if shichen_index(cand) != shichen_index(cand - timedelta(minutes=1)):
            if abs((dt - cand).total_seconds()) <= minutes * 60:
                return True, cand.strftime("%H:%M")
    return False, ""


def jieqi_list(y: int) -> dict[str, str]:
    """某年全部节气（北京时间）时刻表，来自 lunar_python（寿星天文历数据）。"""
    s = Solar.fromYmdHms(y, 1, 1, 12, 0, 0)
    t = s.getLunar().getJieQiTable()
    return {k: v.toYmdHms() for k, v in t.items() if v is not None}


def prev_next_jie(dt: datetime) -> dict:
    """出生时刻前后最近的「节」（换月节气）与「气」（中气）。"""
    s = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    l = s.getLunar()
    return {
        "上一节": {"名称": l.getPrevJie().getName(), "时刻": l.getPrevJie().getSolar().toYmdHms()},
        "下一节": {"名称": l.getNextJie().getName(), "时刻": l.getNextJie().getSolar().toYmdHms()},
        "上一气": {"名称": l.getPrevQi().getName(), "时刻": l.getPrevQi().getSolar().toYmdHms()},
        "下一气": {"名称": l.getNextQi().getName(), "时刻": l.getNextQi().getSolar().toYmdHms()},
    }


if __name__ == "__main__":
    import json
    print(json.dumps({
        "JDN校验": {"1900-01-01": jdn(1900, 1, 1), "1949-10-01": jdn(1949, 10, 1)},
        "日干支校验": {"1949-10-01": day_ganzhi(1949, 10, 1), "2000-01-01": day_ganzhi(2000, 1, 1)},
        "夏令时校验": {"1988-07-01": china_dst(1988, 7, 1, 12), "1992-07-01": china_dst(1992, 7, 1, 12)},
        "真太阳时样例": true_solar_time(datetime(1990, 1, 1, 12, 0), 104.07)[1],
    }, ensure_ascii=False, indent=2))
