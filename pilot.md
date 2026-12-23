# 盲评数据到模型验证

## 合并分析

可在仓库外新建私人目录，将生成的 `shots.csv`、`key.csv` 和 `local_features.csv` 复制到该目录。再建 `inbox` 子目录，每人一份网页导出的 `ratings_*.csv` 放入其中。运行 `python collect.py ../private`，将末尾路径换成实际私人目录。程序检查重复编号、漏评和无法观察的原因，再生成带时间的独立结果目录，含中文摘要及 JSON 指标。模型评估需要至少三名有完整数据的球员。请保留原先分配的评审名单并核对交回人数，便于识别整份缺交的情况。

## 研究顺序

1. 先审阅 [候选量表](rubric.md)，记录每项相关性、可观察性、专家修改意见和量表版本。保留最初记录和修订记录。
2. 给每位专家单独分配代号。各自打开同一版本的离线 HTML，独立完成 30 球。全员提交之前不显示球员、命中结果、模型输出或其他专家评分。对照表只留研究者。
3. 核对导出的 CSV。每球需有所有专家独立评分。任何条目无法观察必须填 NA 和原因。总分仅在条目完整时计算。先报告有效覆盖率、专家一致性及各条目缺测量。
4. 模型只用 6 个完整轨迹特征。按人留一，保留测试球员的全部样本。训练集内计算加权均值和标准差，每名球员权重之和为 1。用训练均值作为基线，岭回归以训练阶段专家均分为目标，截距不惩罚，固定惩罚系数为 1，预测截断到 0 至 100。模型不读取命中结果作为特征。
5. 试评分用途是识别不可观测的条目和检查分析流程。5 名球员无法支撑普遍评分规范。正式研究应在初评结束后锁定版本，按球员数量及评分精度规划样本，使用独立球员。对新增拍摄按所在机构要求处理研究审批、知情同意和影像授权。在同一机位条件下比较系统和评委，另设跨场地或跨设备测试。保留首次独立评分用于一致性检验。

## 运行示例

下列 E01 和 E02 代表两名真实且独立的评审编号，按实际代号、人数与文件替换。运行位置是项目根目录。先执行 README 中的复现实验，再把专家给回的原始 CSV 存在仓库外。

```sh
python validate.py ratings --manifest ../private_run/viewer/shots.csv --raters E01 E02 --forms ../private_run/ratings_E01.csv ../private_run/ratings_E02.csv
python fit_pilot.py --manifest ../private_run/viewer/shots.csv --key ../private_run/viewer/key.csv --features ../private_run/local_features.csv --raters E01 E02 --forms ../private_run/ratings_E01.csv ../private_run/ratings_E02.csv --out ../private_run/predictions
python validate.py ratings --manifest ../private_run/viewer/shots.csv --raters E01 E02 --forms ../private_run/ratings_E01.csv ../private_run/ratings_E02.csv --predictions ../private_run/predictions/ridge.csv
python validate.py ratings --manifest ../private_run/viewer/shots.csv --raters E01 E02 --forms ../private_run/ratings_E01.csv ../private_run/ratings_E02.csv --predictions ../private_run/predictions/training_mean.csv
```

请保留两种模型的全部结果。按人重抽样的区间仅描述现有配对记录，未对每次重抽样重新训练，在 5 个受试者的试评中仅作探索。相似度指数、专家总分与模型预测值分别存放。禁止将任一算法结果当作专家原始评分。独立评分前，仓库只有空表和计算程序。
