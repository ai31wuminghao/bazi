# bazi — 多体系术数分析 Skill

严谨、客观、可解释的多体系术数分析技能包。

- **排盘全部由确定性脚本完成**，模型不做心算：干支、节气、宫位、卦象、局数、飞星一律调用 `scripts/`。
- **结论只依盘面证据**，按证据强度分级 A/B/C/D ＋ 确定性分档；只有完全肯定才给确定答案，非确定档禁用绝对化词、把握度数字必须写口径。
- **不推定真人身份／外貌／学历／相遇场景**。
- **禁止跨体系混断**：各体系独立成案、独立落盘，体系间只做声明式互参。

## 覆盖体系

| 档位 | 体系 | 排盘脚本 | 执行协议 |
|---|---|---|---|
| 主体系 | 子平八字（默认） | `pan_bazi.py` | `SKILL.md` A–E ＋ `references/bazi.md` |
| 主体系 | 紫微斗数 | `pan_ziwei.py` | `references/ziwei.md` |
| 主体系 | 六爻纳甲／梅花易数 | `pan_liuyao.py` | `references/liuyao.md` |
| 主体系 | 奇门遁甲 | `pan_qimen.py` | `references/qimen.md` |
| 第一档 | 大六壬 | `pan_liuren.py` | `references/liuren.md` |
| 第一档 | 太乙神数 | `pan_taiyi.py` | `references/taiyi.md` |
| 第一档 | 择吉（通书） | `pan_misc.py zeji` | `references/misc.md` |
| 第一档 | 合婚 | 复用 `pan_bazi.py` | `references/bazi.md` §合婚 |
| 第一档 | 姓名学（五格／81 数理） | `pan_misc.py wuge` / `shuli` / `shuli-diff` | `references/misc.md` |
| 第一档 | 阳宅风水（八宅＋玄空） | `pan_fengshui.py` | `references/fengshui.md` |
| 第二档 | 七政四余／果老星宗 | 无（须人工推步） | `references/second_tier.md` |
| 第二档 | 袁天罡称骨 | `pan_misc.py chenggu` | `references/misc.md` |
| 第二档 | 测字／梦占／相术 | 无 | `references/second_tier.md` |
| 第二档 | 皇极经世／河洛理数 | `pan_huangji.py` | `references/second_tier.md` |
| 第三档 | 五运六气（仅此一项） | `pan_misc.py wuyun` | `references/misc.md` |
| 新兴 | 古典占星 | `pan_astro.py` | `references/astro.md` |
| 新兴 | MBTI／荣格八维 | 无（自陈与量表皆可） | `references/mbti.md` |

## 安装

把整个 `bazi/` 目录放进你的 skills 目录，**目录名保持 `bazi`**（技能名来自目录名与 `SKILL.md` frontmatter）：

```bash
git clone https://github.com/ai31wuminghao/bazi.git ~/.agents/skills/bazi
# 或
git clone https://github.com/ai31wuminghao/bazi.git ~/.claude/skills/bazi
```

也可以直接解压 zip，把里面的 `bazi/` 整个拷进 skills 目录。

## 依赖

Python 3.10 及以上（在 3.13.16 上验证）：

```bash
pip install lunar_python sxtwl iztro-py pyswisseph
```

`pyswisseph` 缺外部星历文件（如凯龙星所需的 `seas_18.se1`）时自动回退 Moshier 内置星历，不影响主盘。

## 验证

```bash
cd bazi/scripts
python selftest.py        # 84/84 通过，退出码 0
python export_tables.py   # 把脚本内嵌硬表重新导出到 data/
```

自检是断盘的前置条件：退出码须为 0；任何脚本改动后必须重跑。脚本输出中的「口径声明」与「自检」须原样抄入落盘文件。

回归覆盖（节选）：

- 紫微起紫微借数算法 5 局 × 30 日共 150 格，与 `iztro` 实测逐格一致（脚本内另有独立实现交叉校验）；
- 紫微主星亮度表与 `iztro` 源码逐格比对；
- 玄空九运 × 二十四山顺逆，与《沈氏玄空学》旺山旺向列表比对；
- 太乙《古今图书集成·术数部》辛丑年实例；
- 皇极经世四正卦 24 爻全部做爻变反算校验；
- 占星埃及界各星度数合计 = 360（土 57／木 79／火 66／金 82／水 76）；
- 姓名学 81 数理三套分级逐数核对，分歧数单列。

## 脚本用法（均在 `scripts/` 目录下执行）

```bash
python pan_bazi.py 1990 1 1 12 0 男 --lon 104.07
python pan_ziwei.py --date 1990-01-01 --hour 12 --gender 男
python pan_liuyao.py liuyao --lines 111000 --date 2026-12-17 --hour 10 --moving 3
python pan_liuyao.py meihua --date 2026-12-17 --hour 10
python pan_qimen.py 2026 12 17 10
python pan_liuren.py 2026 12 17 10
python pan_taiyi.py 2026
python pan_fengshui.py bazhai  --year 1990 --gender 男 --sit 乾 --face 巽
python pan_fengshui.py xuankong --year 2026 --sit 壬 --face 丙
python pan_misc.py chenggu 1990 1 1 12 --lon 104.07
python pan_misc.py wuyun 2026
python pan_misc.py zeji 2026 12 17
python pan_misc.py wuge 张 11 三 3 丰 4
python pan_misc.py shuli 61            # 单查一数理（可 >81，自动减 80）
python pan_misc.py shuli-diff          # 81 数理三套分级的全部分歧
python pan_huangji.py info             # 皇极经世常量与十二会总表
python pan_huangji.py hui 7            # 午会详表
python pan_huangji.py yun 196          # 第 196 运 → 午会鼎九四
python pan_huangji.py run              # 四正卦闰爻主节气表（含爻变反算校验）
python pan_astro.py 1990 1 1 12 --tz 8 --lon 104.07 --lat 30.67 --hsys P
python pan_astro.py 1990 1 1 12 --bounds egyptian   # 改用埃及界
python pan_astro.py bounds ptolemy                   # 导出界表
```

## 工作方式

1. **路由**：`SKILL.md` §一 路由表 ＋ 路由原则。点名体系或触发词直接命中；不点名则按意图判定——意图含糊 → 八字；单一具体事件短期成败 → 六爻；复杂多线 → 大六壬；何时／何方动手 → 奇门；择日 → 择吉；国运年成 → 太乙；阳宅坐向 → 风水。
2. **脚本层强制**：排盘一律调脚本，模型不得自行推算。
3. **分阶段落盘**：八字按 A–E 协议（00 盘面档案 → 01 定盘 → 02 命局 → 03 运程 → 04 专项与评分 → 05 总报告），每阶段全文写文件、对话只留 ≤15 行摘要。
4. **多体系互参**：事实分离、分工不重叠、冲突并列不调和；唯一的增益是「两体系同向时证据层级上调一档」。
5. **反馈校准**：判读与实况不符时，先定位是排盘错误、取法错误还是应期口径问题，再局部重推；禁止为迁就反馈事后改结论。

## 证据强度分级

| 层级 | 含义 | 典型内容 |
|---|---|---|
| **A 强依据** | 盘面可直接核验的结构事实 | 四柱、藏干十神、宫位星曜、卦象、三传四课、宅命盘数字、建除黄道、司天在泉 |
| **B 中依据** | 经典有明文、需推演的判断 | 旺衰定级、格局成否、用神取用、应期推算、主客算吉凶 |
| **C 弱依据** | 象法取象、流派分歧项、民俗类 | 方位、器物、季节、性情取象、称骨歌、测字、梦占、相术、MBTI 描述 |
| **D 边界外** | 明确不推断 | 他人内心状态、离散计数、绝对数值、真人身份／外貌／学历／相遇场景 |

## 确定性分档（决定能不能说死）

与证据层级是两个维度：层级管「依据多强」，确定性管「能不能下断语」。

| 档 | 判据 | 表达要求 |
|---|---|---|
| **确定** | 完全肯定：脚本可核验的盘面事实；或已与原文逐条核对且多源一致的经典明文；或多体系同向且各体系均达 A 层 | 直接陈述为事实，不加模糊词，不给数字 |
| **有据倾向** | 经典有明文但需推演（B 层），或体系内推演而无第二源 | 不下确定断语；禁用绝对化词；可给把握度数字，但必须同时写明口径 |
| **仅供参考** | 取象、民俗、流派分歧项（C 层） | 不给数字、不作断言，标「仅供参考」 |
| **D 层** | 禁断项 | 一律不推断 |

**出处不写进断语正文**，但每条依据内部必须可追溯到脚本输出字段或 `classics/SOURCES.md` 已登记且已核对的来源；未登记、未核对的条文、口诀、格局名、表项一律不得使用，严禁凭记忆补条文。

**输出前自审（强制 8 项）**：有据／非编造／层级相符／确定性匹配／数字口径／未触及 D 层／无跨体系串用／脚本自检全 true。任一项不过则删改该条，不得整体输出；自审结果只在落盘文件末尾记一行，不向用户展开。

## 红线

- 非确定档禁用「命中注定／一定／绝对／百分百／必然」；禁用无口径的概率数字。确定档不受此限，且必须直接陈述。
- 不占寿夭生死（拒答）；不占他人隐私与第三方内心；疾病只提示就医、不代诊断；医疗／法律／重大财务决策只提供参考视角，并附「决策权在用户」。
- 禁止引用不存在的经典、杜撰口诀、创造格局或十神关系；安星表／局数表／克应表／数理表等大表未与原文核对不得引用；未在 `classics/SOURCES.md` 登记的出处不得在断语中引用。
- 流派分歧分别陈述，结尾注明「本次采用：X／理由：Y」。

## 已选定的多版本项

| 事项 | 选定版本 | 并列保留 |
|---|---|---|
| 姓名学 81 数理吉凶 | **熊崎健翁原表**（4 级：大吉 27／吉 8／中吉 15／凶 31）——唯一可溯源至创始人且原典稳定 | 易卜流通版（5 级 26/8/17/28/2）、豆丁流通版（5 级 30/2/15/33/1）逐数并列；判词取豆丁版 1–81 四字诀，不作分级依据 |
| 占星界（bounds） | **Lilly／Solar Fire 版托勒密界**——现代主流软件默认、可复现 | 埃及界（《四书》I.23，`--bounds egyptian`）；迦勒底界未内嵌（托勒密自述其准确性可疑） |
| 皇极经世六十卦配十二会 | **先天圆图序**（辰会＝睽、兑、履、泰、大畜） | 《绪言》影印 OCR 作「兌聧」判定为误差 |

分歧逐条见 `registry.md` §三（太乙积年、玄空顺逆、紫微庚干四化、六壬昼夜贵、奇门寄宫、晚子时、藏干权重等）。

## 明确不做

- 皇极经世公元年 → 元／会／运／世换算（纪年基准与藏闰算法各家有异，须由用户声明基准）。
- 玄空替卦、城门诀、七星打劫、零神正神（替星表各家不一，只出下卦）。
- 太乙月计／日计／时计（需积月积日与冬至日盈差校正）。
- 奇门奇仪入墓（各派分歧大，不自动标注）。
- 河洛理数卦序（与《皇极经世》原书不同，不得混用）。
- 七政四余、测字、梦占、相术无脚本（须人工推步／人工取象）。
- MBTI 不做类型诊断：自陈与量表皆可；量表结果须记录名称、版本、日期与偏好强度，自陈须标注「自陈，未经量表」或「自陈推定，非量表结果」。

## 目录结构

```
bazi/
├── SKILL.md                 路由 ＋ 脚本层强制 ＋ 红线 ＋ 八字 A–E 协议
├── registry.md              体系注册表、已核对来源、分歧登记、证据分级
├── README.md
├── scripts/                 确定性计算层（唯一事实源）
│   ├── core_ganzhi.py       干支／藏干权重／纳音／长生／旬空／十神／刑冲合害破／神煞／节气
│   ├── core_calendar.py     儒略日／日干支／均时差／真太阳时／夏令时／时辰交界／城市经纬度
│   ├── core_shuli.py        姓名学 81 数理（三套分级并列）＋ 判词 ＋ 诱导作用 ＋ 超 81 换算
│   ├── pan_bazi.py  pan_ziwei.py  pan_liuyao.py  pan_qimen.py
│   ├── pan_liuren.py  pan_taiyi.py  pan_fengshui.py  pan_misc.py  pan_astro.py
│   ├── pan_huangji.py       皇极经世：元会运世／六十卦配十二会／四正卦闰爻／开物闭物
│   ├── selftest.py          回归自检（84/84，退出码 0）
│   └── export_tables.py     把内嵌硬表导出到 data/
├── data/                    可读版硬表（由 export_tables.py 导出，勿手改）
├── references/              各体系执行协议与表项说明（11 份）
├── classics/SOURCES.md      已核对原文出处清单（未登记不得引用）
└── templates/               落盘模板（00 档案／01 排盘／02 断语／03 复盘）
```

## 来源

已核对原文出处见 `classics/SOURCES.md`（太乙、玄空、六壬、奇门、称骨、五运六气、择吉、八宅、紫微、古典占星界、姓名学、皇极经世、MBTI）。尚未与原文逐条核对的内容在该文件末尾列出，断语中不得引用。

## 免责声明

本技能包用于传统文化与术数文献的整理、推算与研究。推算结果不构成医疗、法律、财务或任何现实决策依据，决策权在用户。
