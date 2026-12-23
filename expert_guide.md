# 罚球动作盲评与验证 / Blinded expert assessment

先读[候选量表及评分规程](rubric.md)。本目录提供空表和离线分析工具。所有命令在项目根目录执行，使用 Python 3.9 或更新版本，无需第三方包。使用匿名编码，真实评分和身份对照表留在仓库之外。

Read the [candidate rubric](rubric.md) before collection. Run the commands from the project root. Python 3.9+ and the standard library suffice. Keep participant data and completed forms outside the repository. Commands below use a private sibling directory named `private`.

## 1. 评议条目 / Review item relevance

每名专家复制 [content_review.csv](content_review.csv)，在六行填同一个评议人编号。独立判断每项与罚球动作质量的相关性。1 表示无关，2 表示关联弱，3 表示相关，4 表示高度相关。在 comment 写明歧义、缺少的可见线索或建议改法。每轮评议另存文件。

Each reviewer scores all six items independently for relevance, from 1 (irrelevant) to 4 (highly relevant). Use comments for clarity, observability and suggested revisions. Analyze each review round separately.

```sh
python validate.py content --forms ../private/review1.csv ../private/review2.csv ../private/review3.csv --raters E01 E02 E03
```

`I_CVI` 为给 3 或 4 的人数占比。`S_CVI_Ave` 对六项取平均。`S_CVI_UA` 为全员认可的条目占比。三个示例编号只演示命令格式。报告专家人数、专长、逐项人数和修订原因。参考 [Polit & Beck, 2006](https://doi.org/10.1002/nur.20147) 与 [CVI 计算示例](https://pmc.ncbi.nlm.nih.gov/articles/PMC4484991/)。

## 2. 制作随机顺序空表 / Generate blank forms

在私人目录按 [manifest.csv](empty_manifest.csv) 建立清单。每次罚球一行，包括不同拍摄批次在内的 shot_id 均唯一，同一人跨批次沿用 player_id。使用与人名无关的编号，不要将球员号、投篮结果或实验条件编码进 shot_id。编号由 1 至 64 个英文字母、数字、下划线或短横线组成，字母或数字开头，区分大小写，保留 NA 表示缺失。

```sh
python validate.py prepare --manifest ../private/manifest.csv --raters A01 A02 A03 --out ../private/forms --seed 1841
```

程序为每位评分员生成不同随机顺序的 [ratings.csv](ratings.csv) 空表。分发时只提供各自的表、盲化片段和评分锚点。返回表的六项填整数 1 至 5 或大写 NA。含 NA 时必须写 reason。不要省略行或留空。已有离线评分系统导出同格式文件时可直接进入下一步。

Use one opaque shot ID per attempt and a stable anonymous player ID across sessions. Generate one file per rater with IDs only. Keep the manifest, outcomes and predictions hidden. Return integer ratings from 1 through 5 or literal NA with a reason. Preserve each row. Existing compatible forms can skip generation.

## 3. 核验独立评分 / Verify ratings and compare model scores

```sh
python validate.py ratings --manifest ../private/manifest.csv --raters A01 A02 A03 --forms ../private/forms/ratings_01.csv ../private/forms/ratings_02.csv ../private/forms/ratings_03.csv --predictions ../private/predictions.csv --bootstrap 2000 --seed 1841
```

可省略 `--predictions` 及其路径，先核对专家一致性。模型分须为独立测试球员的同一量表百分制结果，格式见 [predictions.csv](predictions.csv)。明确拒评填 NA。缺少的模型行单列计数并计入覆盖率分母。禁止把轨迹误差、命中概率或其他量纲直接填成动作评分。

CSV 文件使用 UTF-8，首行及列顺序与模板一致。每位指定专家对每球恰好一行。程序拒绝名单外的球号或评分员、重复、缺行、空分、非整数分项、模型分超界及非有限值。分析结果以 JSON 输出，可用重定向保存至私人目录。未定义的统计量显示 null。

| 输出字段 | 解读 |
|---|---|
| panel_complete, complete_over_all | 全员总分完整的球数及其占清单的比例 |
| na_by_item | 每个项目中 NA 的专家评分条数，分母为清单球数乘评分人数 |
| icc_A_1, icc_A_k | 同组专家对完整样本的双向绝对一致性 ICC，分别针对一人和 k 人均值 |
| model_over_all, matched_over_all, matched_over_complete | 模型出分占全部、双方齐全占全部、双方齐全占专家完整样本 |
| mae, rmse, mean_model_minus_panel | 匹配样本的逐球平均绝对误差、均方根误差和有方向的平均偏差，单位为百分制分值 |
| player_equal_mae, spearman | 先按人求 MAE 再对人等权平均，以及全部匹配球的 Spearman 秩相关。秩相同时取平均秩 |
| player_bootstrap | 按球员有放回重抽，保留同一球员所有投篮和评分列，给出第 2.5 与第 97.5 百分位 |

评分对象是投篮，参与分析的专家固定。跨评分员推广取决于真实抽样设计。ICC 参照 [Koo & Li, 2016，表 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/) 的双向绝对一致性公式，保留负估计。按球员重抽的区间仅反映球员抽样变化。程序在有效球员少于两人、点估计无定义或有效重抽不足 95% 时省略相应区间。球员很少时以逐人分析为主。以 `--bootstrap 0` 跳过重抽。

Supply all independent rating files using the exact UTF-8 headers. Omit `--predictions` to evaluate inter-rater agreement alone. Only held-out model scores on the same 0–100 scale belong in that file. Missing predictions and NA abstentions reduce coverage. The analysis reports two-way absolute agreement for single and panel-mean scores, pooled shot errors, equally weighted player MAE and pooled rank correlation. Percentile intervals resample whole players and condition on the observed panel. A small player count limits inference. Undefined estimates appear as null.

## 自测 / Tests

```sh
python -B -m unittest discover -s expert -p test_validate.py -v
```

测试临时生成的数字只用于校验公式与输入检查。Tests use temporary synthetic fixtures only.
