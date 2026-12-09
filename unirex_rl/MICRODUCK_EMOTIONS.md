# Microduck 情绪动作回放

第一阶段在 MuJoCo 中使用 UniRex VelStand 的随附检查点 `checkpoints/velstand/model_3999.pt`。回放前校验 SHA-256，只加载 actor 和训练时的观测归一化。回放使用当前 UniRex 的 772 g 模型、S288 U1 + M6 和项目默认的偏置背隙，保留 63D 观测、14D 动作、Action Scale 1.0、S288 PD 参数、执行器时延及尾巴相位。每段独立初始化 MuJoCo 环境，从固定站姿预站稳 1.2 秒。关闭随机推倒、随机物理参数和观测扰动，以便比较情绪动作。

## 官方资产和源码

[官方快照](assets/microduck-emotions/README.md) 包含 14 份关键帧、17 个 WAV、14 个配音演示视频，以及 metadata、方法说明和参考工具。共 54 个文件，逐文件 SHA-256 与下载快照一致，31 个 LFS 媒体对象通过完整性校验，WAV 和 MP4 均已解码检查。数据集版本为 `b9b49d9fa06c73b7a1948f2bf7a31f5ad0e42e67`，使用 Apache-2.0。播放器源码核对至 `446663130b50546f39ee62727afca09386724c36`。 [官方数据集](https://huggingface.co/datasets/pollen-robotics/microduck-emotions/tree/b9b49d9fa06c73b7a1948f2bf7a31f5ad0e42e67) · [官方播放器](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/robotd/src/emotion.rs) · [声音和 Sit 调度](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/robotd/src/main.rs#L3240) · [官方命令槽位](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/duck-control/src/obs.rs#L305)

## 坐标与限幅

以下正方向来自两台机器在各自站姿下的 MJCF 铰链轴计算。+X 前、+Y 左、+Z 上。头颈命令均相对各自策略的 HOME，保持动作角度的单位和幅度，换算时无需叠加两台机器的 HOME 差值。部署配置中独立的编码器零位换算继续由板端控制栈处理。 [Microduck Alpha MJCF](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/kinematics/assets/alpha/robot_walk.xml) · [Microduck HOME](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/duck-control/src/model.rs#L29) · [UniRex VelStand 配置](src/unirex_rl/tasks/velstand_play.py) · [UniRex 板端配置](../unirex_deploy/scripts/models/velstand/robot_config.json)

| 官方字段 | 坐标核对与 UniRex 命令 | UniRex 限幅 |
| --- | --- | --- |
| `neck` | Microduck −Y → UniRex +Y，取反。HOME +0.3491 → −0.1396 rad | −0.4361 … +0.9776 rad，VelStand 最后训练阶段范围 |
| `head_pitch` | 两侧 +Y，正值低头，直接映射。HOME +0.3491 → +0.1920 rad | ±0.50 rad，沿用真机 VelStand 手柄范围 |
| `head_yaw` | Microduck +Z，UniRex 朝 +Z 且向前倾约 4°，直接映射。两侧 HOME 0 | ±0.70 rad，沿用真机 VelStand 手柄范围 |
| `head_roll` | 忽略，VelStand 的第 4 个头部命令占位恒为 0 | 0 |
| `body_z` | 向上为正，保留原始米制偏移。Microduck MJCF 站高基准 0.120 m，UniRex 跟踪基准 0.143 m、仿真出生高度 0.1461 m | −0.025 … +0.010 m |
| `body_pitch` | 两侧低头为正，直接写入机身 pitch | ±12° |
| `body_roll` | 官方回放沿用零值。UniRex Enhanced 在独立的机身 roll 字段写入小幅侧倾 | ±12° |
| `twist` | 官方 daemon 播放情绪时固定为 0，当前数据的各帧亦均为零 | 0 |
| `mouth` | 同一时间轴线性插值，以独立的 0–1 开度记录。当前 VelStand MJCF 固定嘴部，视频的嘴部外观沿用该模型 | 0 … 1 |

播放器按 JSON 的实际 `t` 间距运行。当前快照的相邻关键帧通常相隔 0.1 秒，`fps=30` 标注来自演示渲染。动作在 50 Hz 策略周期按原时间采样，逐轴限幅，最后一个关键帧以后归零。WAV 从动作第 0 秒开始，沿用原音频的内置空白，默认选择第一音轨。用官方演示 MP4 的音轨与源 WAV 做相关性比对，12 个可回放常规动作的偏移均为 0。数据里的 `sad` JSON 最后时间为 8.2 秒，metadata 标作 7.5 秒，回放采用 JSON 时间。 `mmh` 的姿势只用到头部侧倾，因此 UniRex 版保留声音和 VelStand 自身待机动作。

Microduck 参考渲染器记录的训练范围为高度 −0.025 … +0.010 m 和机身 pitch 约 ±0.26 rad。其手柄层头部默认满杆范围为 ±2.5 rad，目标速率上限为 10 rad/s。官方情绪播放器直接提交关键帧中的头姿，手柄参数只在手柄路径生效。UniRex 采用上表中的策略和真机输入边界。 [Microduck 手柄范围](https://github.com/pollen-robotics/microduck/blob/446663130b50546f39ee62727afca09386724c36/robotd-params/src/pad_axes.rs#L248) · [参考渲染器](assets/microduck-emotions/tools/lib.py)

## 特殊控制模式

| 动作 | 官方动作 | 第一阶段结果 |
| --- | --- | --- |
| `devastated` | 0.30 秒切 Sit，继续播放头部并保持坐姿 | 拒绝。VelStand 无 Sit 命令。现有 SitStand 由板端受保护的控制器用独立策略、动作范围和坐标切换 |
| `play_dead` | 起始 Sit，1.80 秒起使用直接关节目标、关闭头部舵机和定制增益 | 拒绝。VelStand 接口仅支持策略命令 |
| Relax、Soften | 官方参考渲染器可撤力或降增益，发布版情绪播放器也未实现这些 JSON 标志 | 启动前检查，检测到就拒绝整段 |

工作区的真机入口现将 11 rad/s 传入 S288 驱动。原代码对 VelStand 和恢复测试先设 11，再覆盖为无限值，本次移除了关节速度的覆盖。机身 IMU 角速度是独立参数。回放入口仅连接 MuJoCo，板端未部署或上电验证。仿真的 S288 曲线在 10.9 rad/s 扭矩降至零。回放逐 5 ms 子步记录转子侧等效速度及转子与背隙叠加后的关节输出速度，分别统计超过 10 和 11 rad/s 的子步数。每个策略周期检查转子侧是否超过 11 rad/s，并用 VelStand 的 40° 倾斜或 0.108 m 躯干高度判据检查跌倒。触发后结束该段并保留日志。 [现有 SitStand 控制](../unirex_deploy/scripts/unirex_ground_pick.py) · [真机速度阈值](../unirex_deploy/scripts/deploy_unirex_s288_real.py#L266)

## 运行

[2026 年 12 月 9 日的回放结果](runs/microduck_emotions_20261209/REPORT.md) 收录全库验证统计，并索引带声视频与关节日志。

在 `unirex_rl/` 下使用现有 Python 环境，工作站需可用的 EGL 和 FFmpeg。

```bash
.venv/bin/python -m unirex_rl.emotion_replay \
  excited angry curious laugh sad yes no --output runs/emotions_priority
.venv/bin/python -m unirex_rl.emotion_replay --output runs/emotions_all
.venv/bin/python -m unirex_rl.emotion_replay no --sound-variant 2 --output runs/emotions_no_b
```

省略动作名会先处理 7 个优先动作，再处理库内其余动作。每段输出带原声的 MP4、5 ms 关节状态 NPZ 和 20 ms 指令与姿态 CSV。`summary.json` 包括相对限幅后命令的 RMSE、各关节速度峰值、机身高度、倾角、跌倒及拦截结果。CSV 同时记录限幅前后的命令，并给出指令和步末测量的各自时间。RMSE 采用头颈的输出角相对 HOME，以及躯干相对跟踪基准的高度和世界坐标系 pitch。负时间的数据属于站稳预滚，单独以动作时段统计速度可排除站稳瞬态。

## 机身指令测试与 UniRex Enhanced

VelStand Actor 的零基索引 55–60 依次为 `[x, y, z, roll, pitch, yaw]`。Roll 和 pitch 使用弧度，按机身在世界坐标系的绝对角度评价。高度使用米，并加上相对地面的 0.143 m 目标高度。回放将原始单位送进 Actor，由检查点保存的归一化器执行 `(x - mean) / (std + 0.01)`。该检查点的 z、roll、pitch 标准差分别为 0.00309 m、0.03702 rad、0.03703 rad。回放日志记录并逐周期核对 Actor 的实际指令槽位。现有板端 VelStand 入口的机身命令为零，机身测试与增强回放使用独立的仿真入口。 [训练配置](src/unirex_rl/tasks/velstand_train.py) · [奖励实现](src/unirex_rl/tasks/unirex_velstand_v7_terms.py) · [板端输入](../unirex_deploy/scripts/s288_control_loop.py#L757)

训练在站立段每 2–5 秒采样一次机身目标。初始范围为 z −12.5 到 +5 mm、roll/pitch ±6°，第 7200 个环境步扩展至 z −25 到 +10 mm、roll/pitch ±12°。机身奖励权重为 2，对高度、侧倾和俯仰使用等权高斯项，尺度为 10 mm 和 5°，仅在站立样本启用。蒸馏在带机身指令时停用行走锚定，纯倾角样本使用站立教师，带高度的样本由 PPO 学习。 [采样及奖励配置](src/unirex_rl/tasks/velstand_train.py) · [蒸馏分流](src/unirex_rl/tasks/unirex_velstand_distill.py)

```bash
.venv/bin/python -m unirex_rl.body_tracking --output runs/body_tracking
.venv/bin/python -m unirex_rl.emotion_replay excited angry laugh curious sad \
  --output runs/emotions_original
.venv/bin/python -m unirex_rl.emotion_replay --dataset assets/unirex-enhanced-emotions \
  --output runs/emotions_enhanced
.venv/bin/python -m unirex_rl.emotion_compare --original runs/emotions_original \
  --enhanced runs/emotions_enhanced --output runs/emotions_comparison
```

增强库保留官方关键帧时刻和 WAV，沿用 63D VelStand。增强曲线显式记录 z、pitch 和 roll，`curious` 用两个机身倾斜与小幅头偏航的段落补偿部分侧倾表现。头部 roll 的占位恒为零。仿真回放通过正常动作处理、执行器和背隙模型逐步执行。

### 选择最新训练的 VelStand 权重

原有测试与视频使用随项目提供的 `checkpoints/velstand/model_3999.pt`，SHA-256 前缀为 `0b45c8ed`。本地最新完成的 VelStand run 是 12 月 5 日的 772 g 偏置背隙训练，其最终权重为 `model_4999.pt`，SHA-256 前缀为 `4a3c3c63`。两条回放入口都支持 `--checkpoint`，并优先读取所选 run 保存的机器人模型。生成的 `summary.json` 记录实际 checkpoint、完整哈希和模型目录。 [最新权重](runs/velstand_biased_backlash_772g_4096_20261205_015209_379370/model_4999.pt) · [训练清单](runs/velstand_biased_backlash_772g_4096_20261205_015209_379370/manifest.json)

```bash
checkpoint=runs/velstand_biased_backlash_772g_4096_20261205_015209_379370/model_4999.pt
.venv/bin/python -m unirex_rl.body_tracking --checkpoint "$checkpoint" \
  --output runs/body_tracking_4999
.venv/bin/python -m unirex_rl.emotion_replay --checkpoint "$checkpoint" \
  --output runs/emotions_original_4999
.venv/bin/python -m unirex_rl.emotion_replay --checkpoint "$checkpoint" \
  --dataset assets/unirex-enhanced-emotions --output runs/emotions_enhanced_4999
```

同一 772 g 仿真条件下，`model_4999.pt` 的 0.5 Hz 单轴俯仰跟踪从 21% 提高到 31%，MAE 从 7.74° 降至 4.87°。原先在 4.20 s 触发倾角保护的 ±3.44° 侧倾正弦，此轮完整运行。高度仍是主要短板，−8 mm 阶跃的末段变化由 −0.21 mm 变为 −0.67 mm，6 mm 高度正弦的实测基波幅度约 0.03 mm。 [新旧跟踪曲线](runs/velstand_body_tracking_4999_20261209/tracking_3999_vs_4999.png)

新版五段 Enhanced 均完成，动作期所有关节速度峰值为 7.82 rad/s，含站稳预滚为 9.25 rad/s。 [新版统计](runs/unirex_enhanced_4999_20261209/summary.json) · [excited](runs/unirex_emotion_comparison_4999_20261209/excited.mp4) · [angry](runs/unirex_emotion_comparison_4999_20261209/angry.mp4) · [laugh](runs/unirex_emotion_comparison_4999_20261209/laugh.mp4) · [curious](runs/unirex_emotion_comparison_4999_20261209/curious.mp4) · [sad](runs/unirex_emotion_comparison_4999_20261209/sad.mp4)

新版九组机身测试全部完成。原版库的 12 个兼容动作均完整回放，两个带特殊模式的动作由现有入口拦截。所有复测使用 seed 42。 [新版机身跟踪统计](runs/velstand_body_tracking_4999_20261209/tracking.json) · [新版原版动作逐段统计](runs/microduck_original_4999_20261209/summary.json)

### 机身跟踪实测

以下测试使用 `model_3999.pt`。静态测试每个阶跃保持 2.2 秒。表中的幅度是末 0.6 秒均值相对阶跃前均值的变化。延迟取连续 5 个周期达到该变化一半的首次时刻，对响应过小或方向不一致的样本留空。MAE 是原单位下的绝对指令误差，含姿态偏置。速度取动作期所有关节 5 ms 采样峰值，按转子侧和输出侧分列。

| 轴 | 正向指令 → 实测变化 | 正向 MAE / 延迟 | 负向指令 → 实测变化 | 负向 MAE / 延迟 | 峰值 rad/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 俯仰 | +5.73° → +0.52° | 6.28° / — | −5.73° → −11.74° | 7.57° / 120 ms | 6.02 / 6.02 |
| 侧倾 | +4.58° → +2.92° | 1.04° / 60 ms | −4.58° → −5.34° | 0.47° / 80 ms | 6.11 / 6.11 |
| 高度 | +8 mm → −0.08 mm | 5.78 mm / — | −8 mm → −0.21 mm | 9.91 mm / — | 1.19 / 1.19 |

动态测试频率为 0.5 Hz，以最后两个完整周期拟合实测基波。幅度较弱或拟合质量低时，延迟留空。侧倾大幅实验在 4.20 s 达到 42.6° 综合倾角并触发原回放保护，表中的误差和峰峰值只统计终止前的有效采样。

| 输入轴 | 指令 → 实测基波幅度 | MAE | 延迟 | 峰值 rad/s |
| --- | ---: | ---: | ---: | ---: |
| 俯仰 | 4.58° → 0.96° | 7.74° | — | 4.15 / 4.15 |
| 侧倾 | 3.44° → 提前停止，实测峰峰值 9.60° | 1.34° | — | 9.96 / 9.68 |
| 侧倾减幅 | 2.01° → 0.11° | 1.35° | — | 1.47 / 1.47 |
| 高度 | 6 mm → 0.01 mm | 4.01 mm | — | 0.43 / 0.43 |

联合输入头颈三轴和机身三轴时，两组幅度均完成回放。较大组的机身俯仰、侧倾和高度基波增益分别为 60%、43% 和 11%，相位延迟约 213、416 和 703 ms，动作期峰值 4.47 rad/s。头俯仰、偏航的基波增益为 75%、41%，分别约滞后 440、263 ms。较小组的机身响应衰减更明显。测试范围内，侧倾阶跃有清晰响应，单轴高度跟踪较弱，联合输入的增益也随指令幅度变化。 [跟踪曲线](runs/velstand_body_tracking_20261209/tracking.png) · [主测试完整统计](runs/velstand_body_tracking_20261209/tracking.json) · [小幅复测统计](runs/velstand_body_tracking_low_amplitude_20261209/tracking.json)

### 五段三栏对比

视频从左到右为官方数据集的 MuJoCo 演示、首轮完整的 UniRex 原版移植、UniRex Enhanced。两栏 UniRex 使用相同机身和相机配置。三个画面从动作触发时刻对齐，使用一条官方 WAV。MP4 边界的显示尾帧按官方演示时长补齐。表中的实测峰峰值采用 seed 42、动作期样本。最右列取增强版 seeds 42 和 43 中动作期转子侧与输出侧的最高速度。

| 三栏视频 | 高度峰峰值 mm | 俯仰峰峰值 ° | 侧倾峰峰值 ° | 增强版峰值 rad/s |
| --- | ---: | ---: | ---: | ---: |
| [excited](runs/unirex_emotion_comparison_20261209/excited.mp4) | 3.88 → 4.41 | 5.74 → 8.80 | 1.01 → 3.26 | 5.23 |
| [angry](runs/unirex_emotion_comparison_20261209/angry.mp4) | 2.88 → 3.23 | 7.00 → 7.33 | 1.53 → 3.71 | 7.76 |
| [laugh](runs/unirex_emotion_comparison_20261209/laugh.mp4) | 3.62 → 4.48 | 7.27 → 10.37 | 1.15 → 3.77 | 3.92 |
| [curious](runs/unirex_emotion_comparison_20261209/curious.mp4) | 1.84 → 2.33 | 8.14 → 10.24 | 0.73 → 3.64 | 4.34 |
| [sad](runs/unirex_emotion_comparison_20261209/sad.mp4) | 2.40 → 3.20 | 9.85 → 10.03 | 0.94 → 2.41 | 1.90 |

画面对照中，`excited` 和 `laugh` 的身段起伏更明显，`curious` 加入了两侧的躯干与头部配合，`angry` 和 `sad` 仍是较克制的侧倾。高度变化多在几毫米范围。原鸭的嘴部开合和独立头部侧倾给画面带来更强的动态，UniRex 当前模型保留固定嘴部，补偿动作主要体现在躯干。

增强版五段在两个种子下均完成且未跌倒，动作期所有关节均低于 10 rad/s。Seed 42 含预站稳的全程峰值为 9.25 rad/s。Seed 43 的输出侧峰值 10.008 rad/s 出现在动作开始前 1.175 秒的站稳过程，五段均观察到同一右膝瞬态。较强的 `sad` 候选在一次复跑中漂移约 29 cm，输出侧达到 10.66 rad/s，已换成表中的缓和版。另一次原版 `excited` 复跑出现 39.1° 倾角和 10.74 rad/s 的输出侧峰值，三栏视频使用整组首轮对照，便于观察稳定回放时的姿态差异。真机 S288 停机保护继续使用 11 rad/s。 [独立增强库](assets/unirex-enhanced-emotions/metadata.jsonl) · [增强版 seed 42](runs/unirex_emotion_enhanced_20261209/summary.json) · [增强版 seed 43](runs/unirex_emotion_enhanced_seed43_20261209/summary.json) · [原版复跑](runs/unirex_emotion_original_control_20261209/summary.json)
