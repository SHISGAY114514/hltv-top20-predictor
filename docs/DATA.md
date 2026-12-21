# 数据维护与候选池

## 4.6 全赛季统计

[2026](../data/2026/hltv_4_6.json) 与 [2025](../data/2025/hltv_4_6.json) 以 HLTV 数字 ID 记录选手，各有 72 张逐站表和 11 张合并表。预期链接由 [统计模块](../htpm/official_4_6.py) 根据当季赛历生成。单站、淘汰赛与胜图表各自独立。胜图表的 maps 存空值，按实打回合收缩。详见 [模型说明](MODEL_4_6.md)。

原始可见表格的离线整理工具为 [import_hltv_4_6.py](../analysis/import_hltv_4_6.py)。在仓库根目录执行 `python -B -m analysis.import_hltv_4_6 --help` 查看参数，输入结构见模块头。发布版已带规范化数值，无需联网。新抓取应写入单独路径，先核对 ID、口径、奖项和差异，再建立新版本，避免改写正式快照。

## 4.5 赛后输入

12 月 17 日 [正式数据包](../data/2026/singapore_20261217) 为 4.5 最终基线，有 186 人达标。下列 12 月 13 日版本保留用于检查奖项公布前的结果。

4.5 读取 4.4.3 的冻结输入和[新加坡赛后数据包](../data/2026/singapore_20261213)，并从[版本配置](../config/season_4_5.json)读取 24 项赛事的参考百分比。2026-12-13 的默认预测覆盖 303 名参赛者、185 名合格选手。MVP 已计入，EVP 保留为空。后续奖项可用副本单独导入，详见[版本说明](MODEL_4_5.md)。

## 4.4.3 冻结数据

截至 2026-11-17，23 项主赛事的逐图档案覆盖 301 名选手，其中 177 人取得排名资格。正式 MVP/EVP 或至少两站合计 20 图可入榜。逐图记录决定阶段、场馆和对手样本数。对只有部分地图且收录范围相符的站次，模型可补用整站 Rating 评价整站表现。只有来源明确的 VP 进入履历，社区阶段表用于敏感性检查。快照 `36985ce4e8239e62` 保存本站权重、逐人分项及来源。[逐人数据](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/output/forecast_4_4_3/snapshot/36985ce4e8239e62/scores.json) · [逐站系数](https://github.com/SHISGAY114514/hltv-top20-predictor/blob/32eca4c96118324034ab15f5cb85377b6dc0cb55/output/forecast_4_4_3/snapshot/36985ce4e8239e62/events.md) · [3.5 与 4.4.3 对照](COMPARE_3_5_4_4_3.md)

## 3.5 汇总输入

人工维护事实位于data/2026，证据位于data/reference；参数位于config。output/current全部可由构建重建，不手工修改。

## 新候选人

MVP/EVP档案中的每个player_id自动成为正式候选人，名单不依赖完整统计或样本资格。新获奖者无需手工加进另一份名单。无奖项观察选手放入config/watchlist.json，需有原始统计支持，当前观察池非穷尽。

新增选手统计必须采集年度Rating/图数、Top5/10/20/30/50累计Rating/图数、完整逐赛事记录及来源。全部逐赛事图数必须等于年度图数。缺失组使用null且地图数为0，不能将未知Rating填0。缺少完整统计者保留在candidates.json并标pending_collection，不进入评分输入。

新一轮统计应统一截止日期、Rating版本及筛选口径；不能把11月16日新抓取的全年数值冒充11月15日旧快照。本次58人统一采集于2026-11-17，均已补齐。每人的retrieved_on必须与快照日期一致，否则拒绝构建。

## 奖项与分级

每名选手每场最多一项MVP或EVP。EVP顺位目录包含完整官方序列及URL，MVP单列、池外选手保留位置；与原档案成员不一致则拒绝构建。新增赛事需要补入奖章/分级目录。荣誉积分来自现行参数，不保存另一套手工分数。

## 输出

candidates.json是全体候选与观察人员；input.json仅含可评分者；scores.json包含已评估人员及资格判断，3.5 快照已覆盖全部58人；未达门槛者无名次。evaluation.json/html/md提供逐人理由与相邻名次贡献差。config.json是解析分级和顺位后的配置，源参数为config/model.json。manifest.json记录来源哈希与人数。candidates.html展示全池，report.html明确显示待补人数，bounty.html对照四种荣誉系数。
