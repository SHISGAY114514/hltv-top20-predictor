# HTPM · Counter-Strike 2 年度选手排名预测

**默认版本为 HTPM 4.5，发布于 2026 年 12 月 15 日。** 这份预测保留 12 月 13 日新加坡 Major 结束、MVP 已公布、EVP 待公布的时间点。24 站共 303 名出场选手，185 人达到排名门槛。HTPM 是独立预测项目，官方年榜由 HLTV 发布。

**[185 人完整榜单与前 30 名理由](output/forecast_4_5/provisional/ff1f11db27284ec5/ranking.md)** · [24 站权重](output/forecast_4_5/provisional/ff1f11db27284ec5/events.md) · [同日新旧版对照 CSV](output/forecast_4_5/provisional/ff1f11db27284ec5/comparison.csv) · [逐人分项 JSON](output/forecast_4_5/provisional/ff1f11db27284ec5/scores.json)

| 排名 | 选手 | 得分 | 排名 | 选手 | 得分 |
|---:|---|---:|---:|---|---:|
| 1 | ZywOo | 84.410 | 6 | ropz | 65.563 |
| 2 | donk | 79.001 | 7 | flameZ | 64.568 |
| 3 | m0NESY | 74.512 | 8 | sh1ro | 61.686 |
| 4 | molodoy | 72.382 | 9 | w0nderful | 57.711 |
| 5 | KSCERATO | 67.016 | 10 | kyousuke | 54.674 |

## 4.5 的变化

- **五档份额**按 Major 30%、超级精英 15%、精英 27%、大型 23%、中型 5% 分配，用于整站表现和关键阶段的分档部分。克卢日升入精英，香港保留大型档。
- **同档内的赛事强度**由实际参赛阵容、赛制、场地算出的系数和 @BLUM. 的归一化参考权重各占一半。履历档位系数向 1 收缩 25%，降低档位对荣誉和高峰的叠加影响。
- **对比同一时间点**，4.5 与沿用 4.4.3 规则的赛后重算入围者相同，前十顺序相同，前二十有七人换位。第 20 名 torzsi 领先 tN1R 2.471 分。两组都沿用 11 月 17 日已经计算的个人校正 H。
- **2025 赛季回放**只检验可跨赛季复用的参数。固定 H 时，新旧规则均命中 19/20，平均绝对名次误差从 2.90 降至 2.75 位。该赛季参与过模型设计，尚需独立赛季检验。

[完整方法、回放对照与 EVP 补录](docs/MODEL_4_5.md) · [参数](config/season_4_5.json) · [赛事融合代码](htpm/fusion.py) · [新加坡数据](data/2026/singapore_20261213) · [2025 回放](output/forecast_4_5/replay_2025.json)

## 离线复算

主分支包含代码、输入和发布结果。复算与测试仅使用 Python 标准库。逐字节快照的验证环境为 Windows CPython 3.9.13，其他 Python 版本的浮点求和可能带来末位差异。

```powershell
git clone https://github.com/SHISGAY114514/hltv-top20-predictor.git
cd hltv-top20-predictor
$env:PYTHONHASHSEED='0'
$env:PYTHONUTF8='1'
python -B -m htpm validate
python -B -m htpm build
python -B -m htpm replay
python -B -m unittest discover -s tests
```

省略 `--model` 运行 4.5。验证命令会复算并检查快照 `ff1f11db27284ec5` 的全榜、分项、权重和对照表。构建入口为 [output/forecast_4_5/latest.md](output/forecast_4_5/latest.md)。Python 可直接调用 `htpm.calculate()`。

历史版本仍可显式选择。例如 `python -B -m htpm validate --model 4.4.3` 核对 11 月 17 日的 23 站冻结快照 `36985ce4e8239e62`。历史 [4.4.3 全榜](output/forecast_4_4_3/latest.md)、[长图](output/model_cards/HTPM-4.4.3-ranking.png)和[与 3.5 的对照](docs/COMPARE_3_5_4_4_3.md)保留。旧版 4.3 的在线导入需显式使用 `--model 4.3`。

## 版本与验证记录

| 版本 | 可核对的主要变化 |
|---|---|
| [4.5](docs/MODEL_4_5.md) | 24 站五档融合，克卢日升档，纳入新加坡 MVP，EVP 待公布。 |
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
