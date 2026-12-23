# OpenShotScore

**Basketball free throws · reconstruction, movement repeatability and blinded review**

OpenShotScore asks how a missing elbow trajectory affects three measurements that a coach might inspect. It also includes a six-item rubric for an independent study of technique quality. The files here contain code, empty forms and aggregate results. Participant-level data, ratings and the manuscript stay outside this repository.

## 实验结论

在 5 名球员的 457 次合格罚球上，每球模拟 9 种右肘坐标缺失，每种算法共 4,113 个片段。每人的前 20 次罚球单独用于建立个人参照，因此个人相似度的比较只包含后续 357 球的 3,213 个片段。命中记录不参与拟合。

| 重建方法 | 膝肘顺序改变次数 | 直接颠倒次数 | 伸肘峰值偏移 ≥ 50 ms | 相似度平均绝对变化（分） |
|---|---:|---:|---:|---:|
| 线性插值 | 458 | 203 | 464 | 5.959 |
| PCHIP | 217 | 35 | 82 | 3.582 |
| 自然三次样条 | 96 | 6 | 33 | 2.145 |
| 仅肩部校正 | 97 | 4 | 15 | 1.986 |
| 仅腕部校正 | 101 | 4 | 21 | 2.389 |
| 肩腕联合校正 | 96 | 1 | 8 | 2.083 |

顺序按伸膝先、同帧、伸肘先三类判断。肩腕联合校正的空间误差最低。仅用肩部时相似度变化最小。以上比较均相对于完整记录。同一动作重复出现 9 次，不能视为 9 名独立运动员。

**解读限制。** 个人相似度描述一次动作与本人基线的接近程度，不能据此评判技术优劣。首批 30 球仅供专家试评。请保留原始评分，不得将机器指标填入专家栏。评分者一致性、人与模型的一致程度和跨队泛化均须用实测数据评估。

## Reproduce

Use Python 3.12. Download the [pinned repository ZIP](https://codeload.github.com/Sport-Performance-Lab/SPL-Open-Data/zip/d510cc472f80efa867def667f6b3d806085cc94d) as `../spl.zip`. Run from this folder with an unused output path. No automatic upload or network request is performed by the pipeline.

```sh
python -m pip install -r requirements.txt
python reproduce.py --archive ../spl.zip --work ../private_run
python -m unittest discover -v
```

The script checks the archive revision and 583-file inventory, re-extracts coordinates, refits six methods, regenerates the seven summary tables and checks them against this version. The new working folder contains a private manifest, the features, the blinded HTML and the separate linkage key. Only the self-contained HTML goes to reviewers. The browser sends no assessments to a server.

## Project guide

- [Timing, tie sensitivity and review coverage](order.md) explains the comparisons in `order_*.csv`.
- [Features, calibration and errors](profile.md) explains `profile_*.csv`.
- [中英评分量表](rubric.md)列出六项动作的 1、3、5 分标准和无法观察的处理方式。
- [双视角独立盲评](viewer_guide.md)介绍样本抽取、备份与导出。
- [专家数据核对与统计](expert_guide.md)包括内容效度、ICC、覆盖率和按球员重抽样。
- [独立评分后的模型实验](pilot.md)说明如何将专家记录与训练集均值、岭回归比较。

## Data credit

Maple Leaf Sports & Entertainment, Sport Performance Lab. [SPL Open Data](https://github.com/Sport-Performance-Lab/SPL-Open-Data), basketball free throws, sessions of 28 August 2024 and 18 December 2025, revision `d510cc472f80efa867def667f6b3d806085cc94d`. The 125 earlier shots come from one returning participant. [Source terms](SPL_LICENSE.txt) include [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and additional exclusions specified by the provider. Adaptations include unit conversion, segmentation, artificial gaps, reconstruction, grouping, aggregate tables and motion projections. The adapted data and visualizations carry the source terms. The provider has not endorsed the methods.

## Research context

The [free-throw checklist study](https://www.scielo.br/j/motriz/a/pv9k5DYNQnbPfy7Kh4nbD4y/?format=pdf) illustrates independent observation. [Sun, iScience](https://doi.org/10.1016/j.isci.2026.117915) describes multimodal shooting assessment. [Koo and Li](https://doi.org/10.1016/j.jcm.2016.02.012) discuss reporting ICC model, measurement unit and agreement definition. This project uses its own candidate rubric and computes its own results.
