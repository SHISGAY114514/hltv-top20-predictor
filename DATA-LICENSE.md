# 数据来源与许可

| 内容 | 出处与改动 | 许可与署名 |
|---|---|---|
| 4.6 统计、档序及评语 | [2026](data/2026/hltv_4_6.json) 与 [2025](data/2025/hltv_4_6.json) 分别收录 83 张 HLTV 公开筛选表的数值和来源。另有 [年度档序](data/reference/official_tiers_2026.json) 与 [颁奖报道摘要](data/reference/award_grades_2026.json)。 | 原统计、报道和品牌归 HLTV 及相应权利人。取数范围、清洗代码、中文概括和模型转换由 HTPM 记录，项目代码许可不替代第三方授权。 |
| 4.5 新加坡正式奖项 | [12 月 17 日数据包](data/2026/singapore_20261217) 记录最终 9 位 EVP、赛程及 59 名候选的年度数据。 | 保留各表原始链接，相关第三方权益归各权利人。 |
| 4.5 新加坡主赛事数据 | [赛程及逐场来源](data/2026/singapore_20261213/matches.csv)列出 HLTV 比赛链接与 Dust2.us 统计链接。[奖项来源](data/2026/singapore_20261213/event.json)记录 MVP 公告。 | 逐场汇总数据保留原来源标注，相关第三方权益归各权利人。 |
| 4.5 同档参考百分比 | @BLUM.《2026 加权个人荣誉积分》赛事权重列，经 HTPM 重新分档、归一化并与实测强度融合。 | 参考值归原作者，未收录原图和图中选手评分。 |
| 2025 和 2026 的 stage_maps.csv.gz | 从 ektarr 的 Counter-Strike Pro Matches 选取主赛、匹配选手和赛前排名，标记比赛阶段与场地。香港决赛另据 HLTV 公开记分板补录。上游归档的 SHA-256 与逐站取舍保存在仓库内。 | 上游数据及此处改编的逐图数据按 CC BY-SA 4.0 分享。再分发时请标注作者 ektarr、数据集来源、HTPM 的改动及同一许可。 |
| HLTV 比赛、正式荣誉与排名 | 数据按赛季、选手或赛事保存，JSON 内记录统计页、比赛页或颁奖文章的来源。外部官方图片通过证据条目中的 source 地址查阅。 | 来源为 HLTV。其原文、图像、品牌及其他第三方权益归原权利人。 |
| VRS 月度快照 | 选取 Valve 全球地区排名前十及阵容，用于匹配赛前对手强度。 | 来源为 Valve 的公开排名仓库。 |
| 社区分组统计 | MartisLaw 发表于完美世界竞技平台的统计曾用于部分 2026 版本的分组校正。4.4.3 中该表仅用于敏感性比较，正式总分中 R 为零。原文地址、范围和截止日保存在 published_stage_ratings.json。 | 来源为 MartisLaw 与原发布平台。 |

[ektarr 数据集](https://www.kaggle.com/datasets/ektarr/counter-strike-pro-matches) · [CC BY-SA 4.0 许可全文](https://creativecommons.org/licenses/by-sa/4.0/legalcode) · [逐站采集审计](data/reference/stage_collection_audit.json) · [Valve 排名仓库](https://github.com/ValveSoftware/counter-strike_regional_standings) · [MartisLaw 原文](https://news.wmpvp.com/community-pcDetail.html?id=392821231)

输出中的来源快照和比赛数据保留其原有归属。项目 MIT 许可适用于发布者拥有权利的原创部分。
