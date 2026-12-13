# 初步探索分析：Steam 游戏关注度与玩家口碑

原始文件：`archive/games_march2025_cleaned.csv`。清洗后分析文件：`results/games_analysis_ready.csv`。共读取 **89,618** 条游戏记录。清洗规则和受影响行数见 `cleaning_audit.json`。

## 口径与样本

- 评论关注度：`num_reviews_total`，统计有效非负值 **53,199** 条，并以 `log(1 + 评论数)` 作为偏态分布下的分析尺度。
- 玩家口碑：用 `positive / (positive + negative)` 重算好评比例。共有 **72,563** 条可计算，评论总数至少 100 的口碑分析样本为 **20,162**。100 条是本轮探索的临时门槛，不是客观标准。
- 高关注度标签：在每个发行年份内取评论量前 10% 作为探索性分组。它只用于描述，不等同于商业成功。
- 数据源不含真实销量、收入或利润，本分析只讨论 Steam 可观测的关注度与口碑。

## 数据质量快照

- `num_reviews_total` 无效或缺失：**36,419** 条。
- 无法从正负面评论重算口碑：**17,055** 条。
- 有口碑且评论至少 100 的游戏中，高关注度组有 **4,709** 条。
- 注意：高关注度按年份分组仅在发行年份样本数至少 20 时计算。

## 数值特征与结果的 Spearman 相关

相关系数描述单调关联，不作因果解释。口碑结果限于至少 100 条正负面评论的游戏。

| 特征 | 结果 | n | Spearman ρ |
|---|---|---:|---:|
| Years since release | log(1 + total reviews) | 53,199 | 0.184 |
| Years since release | Positive review share | 20,162 | -0.219 |
| Current listed price | log(1 + total reviews) | 53,199 | 0.197 |
| Current listed price | Positive review share | 20,162 | 0.085 |
| Supported language count | log(1 + total reviews) | 53,131 | 0.290 |
| Supported language count | Positive review share | 20,147 | 0.034 |
| Supported platform count | log(1 + total reviews) | 53,199 | 0.103 |
| Supported platform count | Positive review share | 20,162 | 0.119 |
| Achievement count | log(1 + total reviews) | 53,199 | 0.280 |
| Achievement count | Positive review share | 20,162 | 0.082 |
| DLC count | log(1 + total reviews) | 53,199 | 0.325 |
| DLC count | Positive review share | 20,162 | 0.087 |
| Median lifetime playtime | log(1 + total reviews) | 7,765 | 0.352 |
| Median lifetime playtime | Positive review share | 6,976 | 0.111 |
| Estimated owners midpoint | log(1 + total reviews) | 53,199 | 0.513 |
| Estimated owners midpoint | Positive review share | 20,162 | -0.018 |

## 常见类型概览

| 类型 | 游戏数 | 中位 log 评论量 | 中位好评比例* | 好评样本数* |
|---|---:|---:|---:|---:|
| Indie | 63,189 | 3.93 | 83.1% | 13,659 |
| Casual | 38,699 | 3.76 | 84.1% | 6,300 |
| Action | 36,842 | 4.01 | 80.9% | 8,573 |
| Adventure | 35,452 | 4.08 | 83.2% | 8,759 |
| Simulation | 18,570 | 4.23 | 80.5% | 4,969 |
| Strategy | 17,366 | 4.19 | 79.6% | 4,505 |
| RPG | 16,342 | 4.43 | 81.1% | 4,726 |
| Early Access | 9,113 | 3.89 | 79.2% | 1,581 |
| Free To Play | 8,867 | 4.23 | 79.0% | 1,829 |
| Sports | 3,939 | 3.81 | 79.4% | 851 |
| Racing | 3,301 | 3.85 | 80.6% | 702 |
| Massively Multiplayer | 2,123 | 4.83 | 68.4% | 724 |
| Utilities | 856 | 4.95 | 77.9% | 155 |
| Design & Illustration | 494 | 4.50 | 81.0% | 105 |
| Violent | 429 | 3.61 | 74.7% | 78 |

*好评统计只纳入正负评论合计至少 100 的游戏；类型可多选，因此各类型数量不相加为总数。*

## 解释边界与下一步

这版是单变量探索。发行时长会影响累计评论量，类型、价格和平台也可能彼此相关，因此不能把表中的相关系数解释为独立影响。下一步应针对高关注度结果与口碑结果分别拟合多变量模型，并进行发行年份控制、替代评论门槛检查，以及 2024 年快照的可选复核。字段 `reviews` 尚未纳入，需先抽查其内容结构，再判断是否能可靠做评论文本主题分析。

相关结果明细见 `feature_associations.csv`，类型汇总见 `genre_summary.csv`。
