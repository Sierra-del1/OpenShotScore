# OpenShotScore 罚球动作候选量表 v0.1

**评议用草案。** 每行评一次罚球，观察球员从准备下沉到球刚离手后的动作。只评画面实际显示的动作。球进没进、关键点重建误差、运动员名气和其他人打了几分均不参与判断。

## 评分员用表

先正常速度看一遍，再按统一条件慢放或逐帧回看。左手投篮按投篮侧镜像理解。对照每项的三个示例，取最符合的一档。介于相邻示例之间，分别给 2 分或 4 分。个人站姿或举球节奏不同不单独扣分。

| 观察项目 | 1 分 | 3 分 | 5 分 |
|---|---|---|---|
| 身体平衡 balance | 躯干明显侧倒或迈步救稳 | 躯干短暂侧移后回正 | 躯干平稳上升，无纠正步 |
| 下肢屈伸 legs | 起身时明显停顿或二次下沉 | 屈伸过渡略有顿挫 | 屈膝后连续伸展 |
| 投篮臂路径 arm | 伸肘时前臂明显横摆 | 有侧偏后回到投篮方向 | 前臂沿投篮方向稳定伸展 |
| 上下肢协调 coordination | 下肢起伸与投篮臂上举明显脱节 | 衔接短暂迟滞 | 起身与上举连续衔接 |
| 球手分离 release | 球离手前明显停球或变向 | 离手前有小幅修正 | 球随手上行并顺畅离手 |
| 随挥 follow | 球刚离手即明显回拉或横撤 | 随挥可见但很快收臂 | 离手后前臂沿投篮方向自然延伸并短暂保持 |

**看不清时选 NA。** 例如，手被球遮挡、镜头未拍到随挥、骨架未显示球或视角不足以辨别前臂横摆。将相应项目和原因写入 `reason`，其余能观察到的项目照常评分。录像或骨架均不能直接显示肌肉力量、关节力矩或真实重心。只看骨架时，不能分辨球手相对运动就将 release 记为 NA。

**避免重复扣分。** legs 只评膝部自身动作，coordination 看腿与臂的衔接。arm 看前臂轨迹，release 看球离手前的路径，follow 看球离手后的前臂动作。保持时间只比较同样长度的完整片段。

## 组织者工作顺序

1. **评议条目。** 先收集每位专家的独立相关性评议，另记清晰程度、画面可辨性和权重建议。用正式测试以外的球员试评，修订后保存版本号、日期和变更记录。在查看正式测试结果前固定量表、取舍条件、权重和分析方案。
2. **准备样本。** 正式研究按球员隔离开发集和测试集，同人跨日期录像一并分组。每球只分配一个不含身份、结果或条件信息的编号。相同投篮的同步角度组成一条记录。原始录像与骨架演示分开分析。用原画面或未经模拟遮挡的完整骨架作为评分材料，勿把待测算法修复的结果当作独立参照。
3. **独立盲评。** 固定画幅、机位、回放选项和随挥观察时长，保留投篮方向提示。遮去命中结果、模型输出、身份和其他专家的评分。专家按各自随机顺序独立完成同一批动作。若做重测，另排顺序，保留新旧两套记录，分别分析。
4. **锁定原始评分。** 核对编号、缺项和缺失原因，保留专家原始文件。先计算专家间一致性，再按球匹配冻结的模型输出。报告有效投篮数、独立球员数、缺失率与误差。争议裁定另存，不覆盖初次记录。

### 候选计分规则

六项按表中顺序分配 15、15、20、20、20、10 分。每名专家的总分为各项 `权重 × (评分 − 1) / 4` 之和，范围 0 至 100。任何一项为 NA，该专家当次总分即缺失。只有全体指定专家总分齐全时才取其算术平均作为该球参照。权重是研究设计选择，条目相关性和评分一致性均不能单独证明权重合理。

## Candidate free-throw rubric v0.1

Rate one free throw from the preparatory dip through early follow-through. Watch once at normal speed, then use the agreed replay settings. Mirror the descriptions for left-handed shooters. Assign 2 or 4 for performances between the adjacent anchors. Allow individual stance and tempo. Ignore the outcome, identity and algorithm output.

| Item | 1 | 3 | 5 |
|---|---|---|---|
| Balance | Pronounced lateral lean or a recovery step | Brief sideways drift followed by realignment | Steady rise without a recovery step |
| Leg motion | Clear stop or a second dip during the rise | Slight hesitation between knee flexion and extension | Continuous extension after flexion |
| Shooting-arm path | Marked lateral forearm sweep during extension | Lateral deviation followed by realignment | Forearm extends steadily in the shooting direction |
| Coordination | A clear break between the rise and arm lift | A brief delay at the transition | Leg extension and arm lift flow together |
| Release | Ball stops or changes direction abruptly just before release | Small adjustment before separation | Ball rises with the hand and separates smoothly |
| Follow-through | Immediate arm recoil or sideways withdrawal | Visible but short continuation | Arm continues toward the target and briefly holds its direction |

Enter NA and a reason for each unobservable item. Rate what remains visible. Separate leg motion from leg–arm timing and distinguish the ball path before separation from the arm path afterward. Do not infer forces, torques or the body's center of mass from the display.

Obtain independent relevance reviews, pilot on separate players, then freeze the protocol and weights before testing. Assign one anonymous ID per attempt across synchronized views. Keep all sessions of a player in one partition. Analyze video and skeleton-only presentations separately. Hide identities, outcomes and predictions. Have each rater independently review the same intact attempts in randomized order. Preserve original ratings before adjudication.

The proposed weights in table order are 15, 15, 20, 20, 20 and 10. A rater's score sums `weight × (rating − 1) / 4` across all six items. A missing item withholds that total. The reference is the mean of a complete panel only. This protocol evaluates observable technique. It does not establish a validated performance standard.

### 设计参考 / Design reference

[Nunes et al., Motriz, 2012](https://www.scielo.br/j/motriz/a/pv9k5DYNQnbPfy7Kh4nbD4y/?format=pdf) 提供罚球动作清单及专家重复观察的先例。本项目的六项文字、分档及权重为新拟方案。The six items, anchors and weights are proposals specific to this project.
