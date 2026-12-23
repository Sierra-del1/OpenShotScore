# OpenShotScore 罚球骨架试评页

这是一份供专家**试用候选量表**的离线工具。它显示完整轨迹的正面与侧面投影，隐藏球员编号、命中与落点、算法分数及其他人的评分。骨架来自公开数据，观察对象为三维姿态估计结果。骨架的可辨性与真实录像不同，不能把本次试评当作对实拍视频评分效度的验证。

## 给评审者

1. 双击 `OpenShotScore.html`，使用桌面版浏览器。输入分配给自己的匿名评审代号并点击“开始 / 继续”。不需要安装程序、登录或上传文件。
2. 每条先按正常速度看一遍，再慢放或拖动时间条逐帧观察。正面图左边是球员右侧，侧面图的投篮方向向右。橙色短线标出球腕分离参考帧，真实离手时刻由画面判断。
3. 点击项目名称查看该项 1、3、5 分的行为标准。2、4 分分别介于相邻示例之间。无法观察则选 NA，并在评议说明中写明项目和原因。可重复点击取消选择。请独立评议，勿推测命中或填写姓名。
4. 评分保存于当前设备、浏览器配置和本地文件地址下。文件移动、无痕窗口或浏览器设置均会影响存储，请在离开前“备份进度”。下次使用同编号进入或通过“恢复进度”载入备份 JSON。
5. 填完全部 30 条后点击“导出 CSV”。仅向研究负责人交回 CSV 原件。备份 JSON 自行保管，勿与其他评审者共享。

## 给研究者

从项目根目录执行生成器。需要 Python 3.9+、NumPy、原始 SPL 存档，以及主试验生成的 `manifest.csv`、`cache.npy` 和 `trials.csv.gz`。生成文件夹必须在仓库外。默认在源文件夹中查找 `spl.zip`，也可用 `--archive` 指定。

```sh
python build.py --source ../data --archive ../data/spl.zip --out ../private/viewer
```

请先确认[专家规程](rubric.md)，记录候选量表版本、评分员代号、回放条件和样本清单。**仅将 HTML 提供给评分员**，由研究者单独留存以下两个 CSV：

- `shots.csv` 包含 shot_id、player_id，供一致性核验。
- `key.csv` 另含 row_id、trial、anchor，用于与运动学特征按试次匹配。row_id 和 anchor 从 0 起算。

同一评审编号会重建同一播放顺序。各评审者使用不同编号和独立浏览器配置或设备。代号只区分本机保存空间，无身份认证或加密功能。网页不含运动员代码和结果字段，但人体特征及公开轨迹仍有重识别风险。勿在同一设备由他人输入已有编号。

导出的每行顺序为 `shot_id,rater_id,balance,legs,arm,coordination,release,follow,reason`。收齐独立评分后按[验证说明](expert_guide.md)核对。下列文件名仅说明用法，未提供任何评分。

```sh
python validate.py ratings --manifest ../private/viewer/shots.csv --raters A01 A02 --forms ../private/ratings_A01.csv ../private/ratings_A02.csv --bootstrap 0
```

## 抽样与显示方式

- 选取 60 Hz、球腕距离阈值 0.32 m 的 457 次合格罚球，以原始试次号按人升序排列。跳过每人前 20 次个体基线，随后从 357 次投篮中按人无放回抽 6 次。Python 随机种子为 20261221。打乱后统一编码为 FT001 至 FT030。各评审编号决定第二次顺序打乱，投篮代码不变。
- 每条从参考帧前 72 帧至后 36 帧，含首尾共 109 帧，跨度 1.8 秒。球腕分离参考帧之后从数据中直接剔除球的轨迹。采用完整人体轨迹，不向评审者呈现模拟遮挡或补点结果。
- 核对源文件 SHA-256、缓存与原始数据中的关节点以及数值完整性。利用原始 ZIP 补充头、足与手部标志，共 69 个人体标志点。每条轨迹以髋中点在整个片段的水平坐标中位数为固定原点，统一朝向，坐标按毫米四舍五入。双视图按相同比例显示，同一片段内比例恒定。球、头部图形与连线仅供辨认。未对姿势打分或根据投篮结果筛选。
- 30 条试评取自 5 名已用于开发的球员。不同投篮不等于独立球员。本批用于检验条目清晰度和观察条件，正式验证应另设独立球员。
- 网页与备份按数据集摘要隔离。若修改量表或重启试验，另设评审代号和独立目录，保留原始文件。代号区分大小写，长度 1–64，以英文或数字开头，后续可用英文、数字、下划线、短横线。NA 为保留值。

## Attribution

Source recordings are from [MLSE Sport Performance Lab, SPL Open Data](https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/d510cc472f80efa867def667f6b3d806085cc94d). The file contains a sampled, truncated, translated and quantized adaptation of marker trajectories under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Read the [additional exclusions in the source licence](https://github.com/Sport-Performance-Lab/SPL-Open-Data/blob/d510cc472f80efa867def667f6b3d806085cc94d/LICENSE) before use. The data provider does not endorse this tool.
