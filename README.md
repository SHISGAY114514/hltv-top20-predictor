# HTPM · Counter-Strike 2 年度选手排名预测

**HTPM 4.6 · 2026 年 12 月 21 日**　按 [HLTV 最新评选导言](https://www.hltv.org/news/46291/top-20-players-of-2026-introduction)重算。24 站、1,643 图、303 名出场选手，194 人达到观察线。HTPM 为独立预测，年度排名由 HLTV 发布。

**[查看 4.6 预测长图](output/model_cards/HTPM-4.6-ranking.png)** · [打开原图并保存](https://raw.githubusercontent.com/SHISGAY114514/hltv-top20-predictor/main/output/model_cards/HTPM-4.6-ranking.png)

图首为 TOP 20 速览，升降对比 12 月 17 日的 4.5 正式榜。前 30 名附个人解读、四组 Rating 3.0、奖项和七项得分，第 31–194 名列出排名、选手和总分。

[交互报告，下载后用浏览器打开](output/forecast_4_6/HTPM-4.6.html) · [全榜与前 30 解读](output/forecast_4_6/formal/fe90af4ab4824d5c/ranking.md) · [24 站权重与评语](output/forecast_4_6/formal/fe90af4ab4824d5c/events.md) · [4.5 对照 CSV](output/forecast_4_6/formal/fe90af4ab4824d5c/comparison.csv) · [详细 JSON](output/forecast_4_6/formal/fe90af4ab4824d5c/scores.json)

|名次|选手|分数|较 4.5|名次|选手|分数|较 4.5|
|---:|---|---:|---:|---:|---|---:|---:|
|1|ZywOo|83.649|—|11|kyousuke|51.278|↓1|
|2|donk|75.860|—|12|HeavyGod|49.908|↑3|
|3|m0NESY|69.018|—|13|b1t|49.710|↑1|
|4|KSCERATO|67.246|↑1|14|latto|49.639|↑4|
|5|molodoy|64.605|↓1|15|makazze|49.547|↑1|
|6|flameZ|61.082|↑1|16|Spinx|49.233|↓5|
|7|ropz|59.881|↓1|17|Wicadia|48.877|↓5|
|8|w0nderful|56.297|↑1|18|xertioN|47.690|↓1|
|9|sh1ro|54.896|↓1|19|YEKINDAR|45.163|—|
|10|NiKo|51.560|↑3|20|xfl0ud|43.964|↑1|

## 4.6 的变化

- 采用 HLTV 公布的五档和档内顺序，香港升入精英。档内间距、分项数值与 2 站 20 图的无奖观察线由项目设定。
- 换用 83 张同季统计表及 22 条具名奖项评语。停用年度校正 H，调整高峰上限和荣誉曲线。主权重保持 31/23/13/14/11/4/4。
- NiKo 领先 kyousuke 0.282 分。xfl0ud 领先 dem0n 0.395 分，torzsi 从第 20 降至第 24。20 组指定试算中前五顺序不变，入选次数不代表概率。
- 对照 4.5 固定 H，2025 回放入围命中同为 19/20，官方前 20 平均绝对名次误差从 2.75 降至 1.75 位。该年参与参数设计，仍需独立赛季检验。

[模型评估和公式](docs/MODEL_4_6.md) · [参数](config/season_4_6.json) · [赛历](data/reference/official_tiers_2026.json) · [评分代码](htpm/scoring_4_6.py) · [回放](output/forecast_4_6/replay_2025.json)

<details>
<summary>查看 4.5 正式榜和更新记录</summary>

**4.5 数据截至 2026 年 12 月 17 日。** 新加坡 Major 正赛计入 molodoy 的 MVP 和 9 位正式 EVP，按同日数据重算年度校正 H。24 站共 303 名出场选手，186 人达到排名门槛。HTPM 是独立预测项目，官方年榜由 HLTV 发布。

**[186 人完整榜单与前 30 名理由](output/forecast_4_5/formal/08b48174be1a9859/ranking.md)** · [24 站权重](output/forecast_4_5/formal/08b48174be1a9859/events.md) · [同日新旧版对照 CSV](output/forecast_4_5/formal/08b48174be1a9859/comparison.csv) · [逐人分项 JSON](output/forecast_4_5/formal/08b48174be1a9859/scores.json)

| 排名 | 选手 | 得分 | 排名 | 选手 | 得分 |
|---:|---|---:|---:|---|---:|
| 1 | ZywOo | 84.815 | 6 | ropz | 65.347 |
| 2 | donk | 79.763 | 7 | flameZ | 64.423 |
| 3 | m0NESY | 74.392 | 8 | sh1ro | 62.000 |
| 4 | molodoy | 72.118 | 9 | w0nderful | 61.677 |
| 5 | KSCERATO | 69.949 | 10 | kyousuke | 54.813 |

## 4.5 的变化

- **五档份额**按 Major 30%、超级精英 15%、精英 27%、大型 23%、中型 5% 分配，用于整站表现和关键阶段的分档部分。克卢日升入精英，香港保留大型档。
- **同档内的赛事强度**由实际参赛阵容、赛制、场地算出的系数和 @BLUM. 的归一化参考权重各占一半。履历档位系数向 1 收缩 25%，降低档位对荣誉和高峰的叠加影响。
- **与 12 月 13 日暂行榜相比**，前十及 TOP20 成员不变，七人换位。torzsi 第 20，领先 xfl0ud 1.883 分。Krimbo 新入榜第 34。正赛仅含第三阶段与淘汰赛。
- **2025 赛季回放**只检验可跨赛季复用的参数。固定 H 时，新旧规则均命中 19/20，平均绝对名次误差从 2.90 降至 2.75 位。该赛季参与过模型设计，尚需独立赛季检验。

[完整方法、回放对照与年度校正](docs/MODEL_4_5.md) · [参数](config/season_4_5.json) · [赛事融合代码](htpm/fusion.py) · [新加坡数据](data/2026/singapore_20261217) · [2025 回放](output/forecast_4_5/replay_2025.json)

</details>

## 离线复算

在包含本次 4.6 文件的仓库根目录运行。复算与测试仅使用 Python 标准库。快照的验证环境为 Windows CPython 3.9.13，其他 Python 版本的浮点求和可能带来末位差异。

```powershell
$env:PYTHONHASHSEED='0'
$env:PYTHONUTF8='1'
python -B -m htpm validate
python -B -m htpm build
python -B -m htpm replay
python -B -m unittest discover -s tests
```

省略 `--model` 运行 4.6。验证命令复算快照 `fe90af4ab4824d5c` 的全榜、分项、权重、对照表、回放和交互报告。[4.6 入口](output/forecast_4_6/latest.md)。Python 可直接调用 `htpm.calculate()`。`python -B -m htpm validate --model 4.5` 可复核 [4.5 正式榜](output/forecast_4_5/latest.md) `08b48174be1a9859`。单独赛后包导入使用 `--model 4.5 --input DIR`。

历史版本仍可显式选择。例如 `python -B -m htpm validate --model 4.4.3` 核对 11 月 17 日的 23 站冻结快照 `36985ce4e8239e62`。历史 [4.4.3 全榜](output/forecast_4_4_3/latest.md)、[长图](output/model_cards/HTPM-4.4.3-ranking.png)和[与 3.5 的对照](docs/COMPARE_3_5_4_4_3.md)保留。旧版 4.3 的在线导入需显式使用 `--model 4.3`。

### 复现 4.6 长图

[绘图脚本](analysis/render_ranking_4_6.py)只读取正式快照和对照表，核对 194 人的名次和得分。制图另外使用 Pillow 11.3.0 以及 Windows 的 Noto Sans SC 可变字体、Segoe UI、Bahnschrift 和 Impact。以下第二条命令可单独执行，检查仓库原图与本机重绘是否逐像素一致，字体文件或渲染库版本不同可能影响结果。

```powershell
python -B -m analysis.render_ranking_4_6
python -B -m analysis.render_ranking_4_6 --check
```

## 版本与验证记录

| 版本 | 可核对的主要变化 |
|---|---|
| [4.6](docs/MODEL_4_6.md) | 对齐 24 站官方次序与 HLTV 实测，调整奖项及高峰，停用 H，新增逐步归因和交互试算。 |
| [4.5](docs/MODEL_4_5.md) | 24 站五档融合，克卢日升档，新加坡正赛计入 1 MVP、9 EVP，年度校正同期重算。 |
| [4.4.3](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/model/htpm-4.4-verified/docs/MODEL_4_4_3.md) | 沃斯堡两张六进四地图移出季后赛筛选，10 人分数、5 人名次变化。 |
| [4.4.2](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/docs/MODEL_4_4_2.md) | 按鹿特丹编辑年终评语限制本站计入 P 的峰值。 |
| [4.4.1](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/docs/MODEL_4_4_1.md) | 统一两站履历倍率，区分整站观测和逐图样本，社区阶段表转作对照。 |
| [4.4](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/docs/MODEL_4_4.md) | 冻结 23 站、修正赛段、区分互斥 VRS 对手档与未知对手。 |
| [4.3](docs/MODEL_4_3.md) | 引入逐站阵容与赛制系数、明确 VP；移除直接团队得分。 |
| [4.2](docs/MODEL_4_2.md) | 引入双 Major 口径及赛后导入。 |
| [4.1](docs/MODEL_4_1.md) / [4.1.1](docs/MODEL_4_1_1.md) | 逐图阶段与峰值模型，以及首轮赛事履历修订。 |
| [3.5](docs/MODEL_AGGREGATE.md) | 六模块汇总模型，保留候选、资格与来源审计。 |

2025 赛季回放中，3.5 对官方 Top 20 的入选命中为 19/20，平均绝对名次误差 1.50 位。4.3 的同季回放另有记录。4.4.3 已验证的是 2026 冻结快照的可复算性，仓库尚无它在独立赛季的准确率结果。[3.5 回放](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/output/replay_3_5_2025/scores.json) · [4.3 回放](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/output/forecast_4_3/replay_2025.json)

## 数据来源与许可

HLTV 提供奖项顺位、评语和统计来源，Valve 发布月度 VRS，逐图技术统计来自注明出处的赛事档案。各站与逐人记录留存来源、范围及适用日期。原创代码与文档适用 MIT；上游逐图数据及改编数据适用 CC BY-SA 4.0。[数据口径](docs/DATA.md) · [数据来源及再分发条件](DATA-LICENSE.md) · [MIT 许可](LICENSE)
