# 经典与来源清单（SOURCES）

本文件登记**本技能实际核对过**的原文出处。凡未在此登记的出处，**不得在断语中引用**。
L1 = 经典原文（最高优先级）；L2 = 后世注疏／权威整理；L3 = 现代通行本／工具库。

---

## 一、已核对来源（按体系）

### 太乙神数

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 《景祐太乙福应经》卷一 | 积年、五元六纪、天目、计神、客目、主客算 | https://www.shidianguji.com/book/CADAL02094381/chapter/1lb4qiujwgm57 |
| L1 | 《太乙统宗宝鉴》 | 积年（乾隆九年甲子积 10155661）、元纪行宫 | https://upload.wikimedia.org/wikipedia/commons/5/5c/CNTS-00047979419_1_%E5%A4%AA%E4%B9%99%E7%B5%B1%E5%AE%97%E5%AF%B6%E9%91%91.pdf |
| L1 | 《钦定古今图书集成·术数部·太乙门》 | 辛丑年实例回归（丙子元入局 26 → 太乙乾一、天目丑、计神丑、客目艮、主算 32、客算 31） | https://cnkgraph.com/Category/%E6%AC%BD%E5%AE%9A%E5%8F%A4%E4%BB%8A%E5%9C%96%E6%9B%B8%E9%9B%86%E6%88%90/%E8%A1%93%E6%95%B8/4307?volumnId=KR7a0017_718 |
| L1 | 《武经总要·太乙》 | 方位、八正宫 | https://www.shidianguji.com/zh/book/SK1390/chapter/1l94vald3plie |
| L2 | 《太乙秘书》七十二局 | 格局 | https://gushu.net.cn/guji/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%A4%AA%E4%B9%99%E7%A7%98%E4%B9%A6.html |
| L2 | 《太乙神数》（PDF 汇编） | 交叉校验 | https://www.xuanxuecenter.com/files/tai_yi_shen_shu.pdf |
| L3 | 维基文库·太乙神数 | 名义与术语 | https://www.newton.com.tw/wiki/%E5%A4%AA%E4%B9%99%E7%A5%9E%E6%95%B8 |

### 玄空风水

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 《沈氏玄空学》卷四「九宫挨星掌诀」 | **飞星顺逆定法**（入中星取其所属洛书宫内与坐山／向首同元龙之山，以该山阴阳定顺逆；阳顺阴逆；五黄入中则视山向本身阴阳） | https://www.diancang.xyz/xuanxuewushu/20693/375885.html |
| L1 | 《天心正运》卷一 | 飞星顺逆表交叉校验 | https://www.shidianguji.com/book/CADAL01036497/chapter/1lcieyppj4vmy |
| L2 | 《沈氏玄空学精解》 | 旺山旺向列表 | https://www.docin.com/p-126115996.html |
| L2 | 三元龙阴阳（九星飞泊风水学实践应用法） | 二十四山三元龙阴阳 | http://www.shturl.cc/b0af98d2d0010328eab78918531a4a02 |

### 奇门遁甲

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 《奇门遁甲秘笈大全》卷二 | **十干克应 81 格全表**（已内嵌 `scripts/pan_qimen.py` 的 `SHIGAN_KEYING`） | https://www.guoxuedashi.com/a/4205d/60396f.html |
| L1 | 《烟波钓叟歌》《奇门遁甲统宗》 | 排局规则、格局全表（**尚未逐条核对**） | — |

### 袁天罡称骨

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L2 | 《称骨算命》全表（年 60／月 12／日 30／时 12 骨重 ＋《称骨歌》二两二至七两一） | 已内嵌 `scripts/pan_misc.py`；回归：1971-01-27 00:00（农历辛亥正月初一子时）→ 四两四钱 | http://grandsutras.org/html/YuanTianGang.html |

### 紫微斗数

| 级别 | 文献／工具 | 用途 | 链接 |
|---|---|---|---|
| L1 | 《紫微斗数全书》安星表、亮度表、格局表 | 紫微定位、十四主星、亮度、四化 | — |
| L3 | `iztro-py`（开源实现） | **本技能实测数据来源**：紫微落宫 5 局×30 日共 150 格、十四主星亮度全表、命主／身主表、十二长生／博士十二神、杂曜与副曜全表、小限、大限 | https://github.com/SylarLong/iztro |

### 历法与天文

| 级别 | 文献／工具 | 用途 | 链接 |
|---|---|---|---|
| L3 | `lunar_python`（寿星天文历） | 节气、八字、大运、择吉建除／黄道十二神／二十八宿／彭祖百忌 | https://github.com/6tail/lunar-python |
| L3 | `pyswisseph`（Swiss Ephemeris 2.10.03） | 古典占星星历、宫位、相位 | https://github.com/astrorigin/pyswisseph |
| L1 | 国务院办公厅《关于夏时制的通知》系列（1986–1991）、国办函〔1990〕16 号 | **中国夏令时起止规则**：1986 年 5 月 4 日 02:00 起；1987–1991 年 4 月 11 日起第一个星期日 02:00 起；1986–1991 年 9 月 11 日起第一个星期日 02:00（北京夏令时）止 | https://www.gov.cn/zhengce/zhengceku/2010-12/17/content_1368.htm |
| L1 | IANA tzdb `asia` 文件 `Rule PRC` | 夏令时规则交叉校验（含「起止时刻为 2:00」的时区专家注释） | https://data.iana.org/time-zones/tzdb-2021b/asia |

> `sxtwl`（寿星万年历）曾列为依赖用于历法交叉校验，但脚本从未 import，v1.2 起已从依赖中移除，
> 因此**不构成已核对来源**，断语中不得引用其结论。

### 古典占星

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 托勒密《四书》（Tetrabiblos）卷一·18 | 三分主星（昼主／夜主／共用主）；庙旺陷落**仅给星座不给度数** | — |
| L1 | 托勒密《四书》卷一·23–24 | **埃及界全表**（I.23）、**托勒密界全表**（I.24）；托勒密自述埃及界「更值得信赖」、迦勒底界「准确性可疑」 | https://www.skyscript.co.uk/tetrabiblos.html |
| L1 | 托勒密《四书》Ashmand 译本（Project Gutenberg 70850） | 埃及界全表（第二源）；埃及界各星合计 土57／木79／火66／金82／水76 | https://www.gutenberg.org/files/70850/70850-0.txt |
| L1 | Firmicus Maternus《Mathesis》 | 庙旺陷落度数 | — |
| L2 | Lilly《Christian Astrology》(1647) p.57 | **托勒密界主表**（现代主流软件默认口径） | — |
| L2 | Solar Fire 9 User Guide「Terms」 | 托勒密界（Ptolemy）／埃及界（Egyptian）两套软件实现 | https://www.esotech.com.au/SFHelp/terms.htm |
| L2 | 牛津 MHS Astrolabe Glossary「Terms」 | 埃及界／托勒密界；「伊斯兰星盘制作者多偏好埃及界」 | https://www.mhs.ox.ac.uk/astrolabe/catalogue/Glossary/mainGlossary@Glossary_ID=49.html |
| L2 | deVore《Encyclopedia of Astrology》Terms 词条 | 界表各家对照；Robbins 译本与 Lilly 表出入提示 | http://www.zaytsev.com/Devore/t.html |
| L2 | 德文维基 Termini (Astrologie) | 四套界表（埃及／迦勒底／托勒密／Lilly）对照 | http://www.shturl.cc/8740479acf7c80821cb31d670f3f9f5c |
| L2 | Chaldean order（迦勒底七曜序） | 面相（face）10° 一格 | — |

### 姓名学（五格剖象／81 数理）

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 熊崎健翁原表（Stellica「姓名判断の画数早見表（熊崎式）」） | **81 数理吉凶分级主表**（4 级：大吉 27／吉 8／中吉 15／凶 31）；康熙字典体计笔画；82 以上减 80 | https://www.stellica.jp/blog/name-reading-strokes |
| L2 | 易卜「姓名学 81 数理吉凶总览」 | 中文流通版分级（5 级：大吉 26／吉 8／半吉 17／凶 28／大凶 2）；四字判词（异文） | https://yibyi.com/xingming/shuli |
| L2 | 《五格数理剖析》（豆丁网） | 中文流通版分级（5 级：大吉 30／吉 2／半吉 15／凶 33／大凶 1）；**判词 1–81 完整**；五格计算法；12 类诱导作用 | https://www.docin.com/touch_new/preview_new.do?id=532926451 |
| L2 | UraCalc「姓名判断 画数一覧（81数霊）」 | 多处标注「流派で判定が分かれやすい」，佐证各派分级不一 | https://uracalc.com/seimei/kakusuu/ |
| L2 | 厦门大学《中日姓名预测学漫谈及比较》 | **源流考**：1918 熊崎健翁创立五格剖象法；1933 白玉光赴日师从熊崎；1937 回台出版《熊崎氏姓名学之神秘》《姓名之命运学》《姓名学之奥秘》；81 以上减 80 循环；数理五行只看个位 | https://dspace.xmu.edu.cn/bitstream/handle/2288/104123/%e4%b8%ad%e6%97%a5%e5%a7%93%e5%90%8d%e9%a2%84%e6%b5%8b%e5%ad%a6%e6%bc%ab%e8%b0%88%e5%8f%8a%e6%af%94%e8%be%83.pdf?sequence=1&isAllowed=y |

### 皇极经世

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L1 | 《皇极经世绪言》卷一「以元经会」（中华书局聚珍仿宋影印本） | **六十卦配十二会全表**、各会起运起世、四正卦闰爻主节气、开物闭物 | https://upload.wikimedia.org/wikipedia/commons/0/09/SSID-13003083_%E7%9A%87%E6%A5%B5%E7%B6%93%E4%B8%96%E6%9B%B8%E7%B7%92%E8%A8%80_%E5%86%8A2.pdf |
| L1 | 《皇极经世书解》卷一（识典古籍 SK1578） | 六十卦配十二会（第二源） | https://www.shidianguji.com/book/SK1578/chapter/1kg1vrfhuyucy |
| L1 | 《皇极经世书传》卷二「以会经运」（识典古籍 CADAL02055263） | 开物寅中丰之九四（星己卯 76）、闭物戌中谦之九三（星戊 315）、乾六爻变主节气、用数 8 会 240 运 86400 年／通闰 256 爻、交数 75 运 900 世 27000 年 | https://www.shidianguji.com/book/CADAL02055263/chapter/1l5isultnbsj6 |
| L2 | 《皇极经世心易发微》（明·杨向春）引朱子先天卦气 | 辰会卦序（睽、兑、履、泰、大畜）；元会运世换算 | https://www.diancang.xyz/xuanxuewushu/huangjijingshixinyifawei/41953.html |
| L2 | 先天六十四卦圆图歌诀 | 卦序交叉校验；辰会卦序 | https://www.sohu.com/a/413921731_120022133 |
| L3 | `scripts/pan_huangji.py` | 六十卦配会、四正卦 24 爻变卦全部做爻变反算校验（`selftest.py` 回归） | — |

### 荣格八维／MBTI

| 级别 | 文献 | 用途 | 链接 |
|---|---|---|---|
| L2 | John Beebe《Energies and Patterns in Psychological Type》 | 八原型模型（英雄／父母／永恒少年／阿尼玛／对立人格／老人／骗子／恶魔） | — |
| L3 | NRC 1991 报告；Form M 重测研究（四周 65% 四项全同、93% 三或四项同、相关 .57–.81） | 重测信度 | — |
| L3 | 荷兰 COTAN 评语；Pittenger 1993／2005 | 效度争议、大五对比 | — |

---

## 二、未核对、不得引用的项目

以下内容**本技能尚未与原文逐条核对**，断语中不得引用具体条文：

- 《烟波钓叟歌》《奇门遁甲统宗》格局全表、入墓表；
- 《黄金策》分类占断断语；
- 《梅花易数》三要十应条目、八卦万物类象完整表；
- 《紫微斗数全书》格局表（仅核对了安星、亮度、四化、十二神）；
- 《三命通会》合婚说（仅框架，具体条文未核对）；
- 《敦煌梦书》《梦林玄解》梦象条目；
- 《麻衣神相》《神相全编》十二宫部位图、五行形局；
- 二十八宿度表（七政四余，各代历元不同）；
- 《穷通宝鉴》调候用神表；
- 各家神煞全表；
- 迦勒底界（Chaldean bounds）全表 —— 托勒密自述其「顺序与数量均未由该族作者记录或解释，准确性可疑」，未内嵌；
- 河洛理数卦序（与《皇极经世》原书不同，不得混用）；
- 皇极经世公元年→元／会／运／世换算基准与藏闰算法（各家有异，脚本不实现）。

---

## 三、核对方法（本技能强制）

1. 优先取 L1 原文（古籍影印／权威点校本）；L2 注疏需标明注家；L3 工具库需可复现（脚本调用）。
2. **凡表项必须可回溯到具体出处**（书名＋卷次＋URL 或影印页）。
3. 多版本并存时**登记分歧**（见 `registry.md` 分歧登记），不擅自取舍。
4. 工具库口径与古籍不一致时，**以古籍为准**并登记差异。
5. 任何新增表项进入本文件前，必须先跑 `python scripts/selftest.py`。
