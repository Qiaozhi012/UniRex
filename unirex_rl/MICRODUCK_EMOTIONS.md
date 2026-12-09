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

## 仿真回放

在训练目录中运行以下命令。

```bash
.venv/bin/python -m unirex_rl.emotion_replay \
  excited angry curious laugh sad yes no --output runs/emotions_priority
.venv/bin/python -m unirex_rl.emotion_replay --output runs/emotions_all
.venv/bin/python -m unirex_rl.emotion_replay no --sound-variant 2 --output runs/emotions_no_b
```

省略动作名会先处理 7 个优先动作，再处理库内其余动作。每段输出带原声的 MP4、5 ms 关节状态 NPZ 和 20 ms 指令与姿态 CSV。`summary.json` 包括相对限幅后命令的 RMSE、各关节速度峰值、机身高度、倾角、跌倒及拦截结果。CSV 同时记录限幅前后的命令，并给出指令和步末测量的各自时间。RMSE 采用头颈的输出角相对 HOME，以及躯干相对跟踪基准的高度和世界坐标系 pitch。负时间的数据属于站稳预滚，单独以动作时段统计速度可排除站稳瞬态。
