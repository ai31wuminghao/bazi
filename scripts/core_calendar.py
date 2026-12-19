# -*- coding: utf-8 -*-
"""
历算核心：儒略日、干支纪日、真太阳时、均时差、中国夏令时、节气与农历。
依赖：lunar_python（节气/农历/干支）。sxtwl 未被任何脚本使用，已从依赖中移除。
所有排盘脚本共用本模块，禁止各自实现历算。

设计原则：**不静默降级**。缺失、非法、有歧义的输入一律抛 InputError，
由 CLI 以非零退出码终止，绝不悄悄换成一个"看起来合理"的值继续算。
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

from lunar_python import Lunar, Solar

# 常用出生地经度（东经为正）。查不到必须报错，禁止默认 120°。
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

# 中国夏令时实施年份（国务院办公厅通知；IANA tzdb `Rule PRC`）
DST_YEARS = (1986, 1987, 1988, 1989, 1990, 1991)


class InputError(ValueError):
    """输入缺失、非法或有歧义。CLI 必须以非零退出码终止，不得静默降级。"""


# ---------------- 参数校验 ----------------
def validate_int_range(name: str, v, lo: int, hi: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise InputError(f"{name} 必须是整数，收到 {v!r}")
    if not (lo <= v <= hi):
        raise InputError(f"{name}={v} 超出允许范围 [{lo}, {hi}]")
    return v


def validate_lon(lon) -> float:
    if lon is None:
        raise InputError("缺少经度：须用 --lon 或 --city 指定；确实不做真太阳时请显式加 --no-tst")
    try:
        v = float(lon)
    except (TypeError, ValueError):
        raise InputError(f"经度必须是数字，收到 {lon!r}")
    if not (-180.0 <= v <= 180.0):
        raise InputError(f"经度 {v} 超出范围 [-180, 180]")
    return v


def validate_lat(lat) -> float:
    if lat is None:
        raise InputError("缺少纬度：须用 --lat 指定")
    try:
        v = float(lat)
    except (TypeError, ValueError):
        raise InputError(f"纬度必须是数字，收到 {lat!r}")
    if not (-90.0 <= v <= 90.0):
        raise InputError(f"纬度 {v} 超出范围 [-90, 90]")
    return v


def validate_tz(tz) -> float:
    try:
        v = float(tz)
    except (TypeError, ValueError):
        raise InputError(f"时区必须是数字，收到 {tz!r}")
    if not (-12.0 <= v <= 14.0):
        raise InputError(f"时区 {v} 超出范围 [-12, 14]")
    return v


def validate_gender(g) -> str:
    if g not in ("男", "女"):
        raise InputError(f"性别必须是「男」或「女」，收到 {g!r}")
    return g


def validate_solar_date(y: int, m: int, d: int) -> datetime:
    validate_int_range("年", y, 1, 9999)
    validate_int_range("月", m, 1, 12)
    validate_int_range("日", d, 1, 31)
    try:
        return datetime(y, m, d)
    except ValueError as e:
        raise InputError(f"公历日期 {y}-{m:02d}-{d:02d} 不存在：{e}")


def validate_clock(hour: int, minute: int = 0) -> None:
    validate_int_range("小时", hour, 0, 23)
    validate_int_range("分钟", minute, 0, 59)


def city_lon(city: str) -> float:
    if city not in CITY_LON:
        raise InputError(f"城市「{city}」不在内置表中，请改用 --lon 给出经度。"
                         f"内置城市：{'、'.join(sorted(CITY_LON))}")
    return CITY_LON[city]


# ---------------- 儒略日 / 干支 ----------------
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
    idx = (n + 49) % 60
    return GAN[idx % 10] + ZHI[idx % 12]


def equation_of_time(y: int, m: int, d: int) -> float:
    """均时差（分钟），Spencer (1971) 公式，精度约 ±0.5 分钟。"""
    n = jdn(y, m, d) - jdn(y, 1, 1) + 1
    b = 2 * math.pi * (n - 1) / 365.0
    return 229.18 * (0.000075 + 0.001868 * math.cos(b) - 0.032077 * math.sin(b)
                     - 0.014615 * math.cos(2 * b) - 0.040849 * math.sin(2 * b))


# ---------------- 中国夏令时 ----------------
def _first_sunday_on_or_after(y: int, month: int, day: int) -> datetime:
    d = datetime(y, month, day)
    return d + timedelta(days=(6 - d.weekday()) % 7)


def china_dst_bounds(y: int):
    """
    中国夏令时起止（1986–1991），返回 (开始_标准时, 结束_标准时)；该年无夏令时返回 None。

    规则（国务院办公厅通知 ＋ IANA tzdb `Rule PRC`）：
      1986 年特例：5 月 4 日 02:00（北京时间）开始；
      1987–1991 年：4 月 11 日起第一个星期日 02:00（北京时间）开始；
      1986–1991 年：9 月 11 日起第一个星期日 02:00（**北京夏令时**）结束。
    开始时钟表由 02:00 拨到 03:00（02:00–02:59 不存在）；
    结束时钟表由 02:00 拨回 01:00（01:00–01:59 出现两次）。
    结束时刻是夏令时钟面 02:00，折合标准时 01:00，故此处返回 01:00。
    """
    if y not in DST_YEARS:
        return None
    if y == 1986:
        start_std = datetime(1986, 5, 4, 2, 0)
    else:
        start_std = _first_sunday_on_or_after(y, 4, 11).replace(hour=2, minute=0)
    end_std = _first_sunday_on_or_after(y, 9, 11).replace(hour=2, minute=0) - timedelta(hours=1)
    return start_std, end_std


def dst_status(dt: datetime):
    """
    判断钟表时间 dt 处于夏令时的哪一侧。
    返回 (status, detail)，status ∈
      'standard'    标准时
      'dst'         夏令时（钟表快 1 小时）
      'nonexistent' 该钟表时间不存在（夏令时开始日 02:00–02:59）
      'ambiguous'   该钟表时间出现两次（夏令时结束日 01:00–01:59）
    """
    b = china_dst_bounds(dt.year)
    if b is None:
        return "standard", {"夏令时": f"{dt.year} 年无夏令时"}
    start_std, end_std = b
    s_dst = dt - timedelta(hours=1)
    s_std = dt
    dst_ok = start_std <= s_dst < end_std
    std_ok = (s_std < start_std) or (s_std >= end_std)
    detail = {
        "夏令时年份": dt.year,
        "开始(标准时)": start_std.strftime("%Y-%m-%d %H:%M"),
        "结束(标准时)": end_std.strftime("%Y-%m-%d %H:%M"),
        "钟表时间": dt.strftime("%Y-%m-%d %H:%M"),
    }
    if dst_ok and std_ok:
        detail["说明"] = ("该钟表时间在夏令时结束日出现两次（先夏令时、后标准时），"
                          "须用 --dst-ambiguous dst|standard 指定")
        return "ambiguous", detail
    if dst_ok:
        detail["标准时"] = s_dst.strftime("%Y-%m-%d %H:%M")
        return "dst", detail
    if std_ok:
        detail["标准时"] = s_std.strftime("%Y-%m-%d %H:%M")
        return "standard", detail
    detail["说明"] = "该钟表时间不存在（夏令时开始日 02:00 拨到 03:00），请核对出生时间记录"
    return "nonexistent", detail


def resolve_dst(dt: datetime, ambiguous: str | None = None):
    """把钟表时间还原为标准时（北京时间）。不存在或未指定歧义时抛 InputError。"""
    status, detail = dst_status(dt)
    if status == "nonexistent":
        raise InputError(f"{dt:%Y-%m-%d %H:%M} 这个钟表时间不存在：{detail['说明']}")
    if status == "ambiguous":
        if ambiguous not in ("dst", "standard"):
            raise InputError(f"{dt:%Y-%m-%d %H:%M} 的夏令时归属有歧义：{detail['说明']}")
        detail["歧义选择"] = "按夏令时" if ambiguous == "dst" else "按标准时"
        return (dt - timedelta(hours=1) if ambiguous == "dst" else dt), detail
    if status == "dst":
        return dt - timedelta(hours=1), detail
    return dt, detail


def china_dst(y: int, m: int, d: int, h: int, minute: int = 0) -> bool:
    """该钟表时间是否为夏令时。歧义或不存在时抛 InputError，不做静默选择。"""
    status, _ = dst_status(datetime(y, m, d, h, minute))
    if status in ("nonexistent", "ambiguous"):
        raise InputError(f"{y}-{m:02d}-{d:02d} {h:02d}:{minute:02d} 的夏令时归属为 {status}，"
                         f"须用 dst_status / resolve_dst 处理")
    return status == "dst"


# ---------------- 真太阳时 ----------------
def true_solar_time(dt: datetime, lon, tz_offset: float = 8.0,
                    apply_dst: bool = True, ambiguous: str | None = None):
    """
    真太阳时校正。
    公式：真太阳时 = 钟表时间(已还原夏令时) + (经度 − 时区中央经线) × 4 分钟 + 均时差
    返回 (校正后时间, 校正明细)。经度、时区非法时抛 InputError。
    """
    lon = validate_lon(lon)
    tz_offset = validate_tz(tz_offset)
    if apply_dst:
        base, dst_detail = resolve_dst(dt, ambiguous)
    else:
        base, dst_detail = dt, {"夏令时": "未还原（apply_dst=False）"}
    central = tz_offset * 15.0
    lon_min = (lon - central) * 4.0
    eot = equation_of_time(base.year, base.month, base.day)
    total = lon_min + eot
    corrected = base + timedelta(minutes=total)
    detail = {
        "原始钟表时间": dt.strftime("%Y-%m-%d %H:%M"),
        "夏令时还原": dst_detail,
        "经度": lon,
        "时区中央经线": central,
        "经度差校正(分钟)": round(lon_min, 2),
        "均时差(分钟)": round(eot, 2),
        "合计校正(分钟)": round(total, 2),
        "真太阳时": corrected.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return corrected, detail


# ---------------- 农历输入 ----------------
def lunar_to_solar(y: int, m: int, d: int, leap: bool = False) -> datetime:
    """农历日期 → 公历日期。闰月用 leap=True；月份或日期不存在时抛 InputError。"""
    from lunar_python import LunarYear
    validate_int_range("年", y, 1, 9999)
    validate_int_range("月", m, 1, 12)
    validate_int_range("日", d, 1, 30)
    mm = -m if leap else m
    label = f"农历 {y} 年{'闰' if leap else ''}{m} 月"
    try:
        ly = LunarYear.fromYear(y)
    except Exception as e:
        raise InputError(f"{label} 无法解析：{e}")
    day_count = None
    for mo in ly.getMonths():
        if mo.getMonth() == mm:
            day_count = mo.getDayCount()
            break
    if day_count is None:
        raise InputError(f"{label} 不存在（该年无{'闰' if leap else ''}{m} 月）")
    if d > day_count:
        raise InputError(f"{label} 只有 {day_count} 天，没有 {d} 日")
    l = Lunar.fromYmdHms(y, mm, d, 12, 0, 0)
    s = l.getSolar()
    return datetime(s.getYear(), s.getMonth(), s.getDay())


# ---------------- 统一入口 ----------------
def resolve_input_time(year, month, day, hour, minute=0, *, lunar=False, leap=False,
                       lon=None, tz=8.0, use_tst=True, ambiguous=None, city=None):
    """
    所有排盘脚本的时间入口：校验 → 农历转公历 → 夏令时还原 → 真太阳时。
    返回 (datetime, detail)。任何缺失／非法／歧义都抛 InputError，不静默降级。

    use_tst=False 只关闭真太阳时，**不关闭夏令时还原**（钟表时间仍可能是夏令时）。

    冲突参数一律报错，不静默忽略：
      - leap=True 但 lunar=False → 报错（闰月只能配农历输入）；
      - city 给了却查不到 → 报错（即使同时给了 lon 也不放过）；
      - city 与 lon 同时给且经度不一致 → 报错；
      - 给了 lon／city 却 use_tst=False → 报错（该参数会被忽略）。
    """
    validate_clock(hour, minute)
    if leap and not lunar:
        raise InputError("闰月（--leap）只能与农历输入（--lunar）一起使用；"
                         "公历输入没有闰月概念")
    if city is not None:
        city_value = city_lon(city)          # 查不到即抛 InputError，不因已有 lon 而放过
        if lon is not None:
            try:
                given = float(lon)
            except (TypeError, ValueError):
                raise InputError(f"经度必须是数字，收到 {lon!r}")
            if abs(given - city_value) > 1e-6:
                raise InputError(f"--lon 与 --city 冲突：城市「{city}」的经度是 {city_value}，"
                                 f"但 --lon 给的是 {given}；请只保留其中一个")
        lon = city_value
    if not use_tst and (lon is not None or city is not None):
        raise InputError("给了经度／城市却不启用真太阳时，该参数会被静默忽略。"
                         "要么去掉经度／城市，要么启用真太阳时"
                         "（八字：去掉 --no-tst；其余体系：加 --tst）")
    if lunar:
        sd = lunar_to_solar(year, month, day, leap)
        y, m, d = sd.year, sd.month, sd.day
        detail = {"输入历法": "农历" + ("（闰月）" if leap else ""),
                  "农历输入": f"{year}-{month:02d}-{day:02d}",
                  "换算公历": sd.strftime("%Y-%m-%d")}
    else:
        validate_solar_date(year, month, day)
        y, m, d = year, month, day
        detail = {"输入历法": "公历"}
    raw = datetime(y, m, d, hour, minute)
    detail["原始钟表时间"] = raw.strftime("%Y-%m-%d %H:%M")

    if use_tst:
        lon = validate_lon(lon)
        tz = validate_tz(tz)
        dt, tst = true_solar_time(raw, lon, tz, apply_dst=True, ambiguous=ambiguous)
        detail["真太阳时校正"] = tst
    else:
        dt, dst_detail = resolve_dst(raw, ambiguous)
        detail["夏令时还原"] = dst_detail
        detail["真太阳时"] = "未启用（--no-tst），按标准时钟表时间排盘"
    return dt, detail


# ---------------- 时辰 ----------------
def shichen_index(dt: datetime) -> int:
    """时辰序号（0=子）。23:00–00:59 为子时。"""
    return ((dt.hour + 1) // 2) % 12


def near_shichen_boundary(dt: datetime, minutes: int = 5):
    """是否距时辰交界不足 minutes 分钟（默认 5 分钟）。"""
    idx = shichen_index(dt)
    for hh in range(24):
        cand = dt.replace(hour=hh, minute=0, second=0, microsecond=0)
        if shichen_index(cand) != shichen_index(cand - timedelta(minutes=1)):
            if abs((dt - cand).total_seconds()) <= minutes * 60:
                return True, cand.strftime("%H:%M")
    return False, ""


# ---------------- 节气 ----------------
def jieqi_list(y: int) -> dict:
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

    import core_io
    core_io.use_utf8_stdout()
    print(json.dumps({
        "JDN校验": {"1900-01-01": jdn(1900, 1, 1), "1949-10-01": jdn(1949, 10, 1)},
        "日干支校验": {"1949-10-01": day_ganzhi(1949, 10, 1), "2000-01-01": day_ganzhi(2000, 1, 1)},
        "夏令时起止": {str(y): [b[0].strftime("%Y-%m-%d %H:%M"), b[1].strftime("%Y-%m-%d %H:%M")]
                       for y in DST_YEARS for b in [china_dst_bounds(y)]},
        "真太阳时样例": true_solar_time(datetime(1990, 1, 1, 12, 0), 104.07)[1],
    }, ensure_ascii=False, indent=2))
