# 软件安装与首次运行

## 训练工作站

准备 Linux 工作站、支持 CUDA 的 NVIDIA GPU、适配的显卡驱动、Git 和 uv。项目使用 Python 3.12，依赖版本记录在 uv.lock。

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
uv run python -c "import torch; print(torch.cuda.is_available())"
uv run unirex train velocity --num-envs 64 --iterations 5
```

GPU 检查应输出 True。短程训练输出保存在 runs/。随附的 VelStand 基准权重可直接用于仿真回放，完整训练、回放和导出命令见[训练手册](../unirex_rl/README.md)。

## Radxa 部署

首次装机请按[安装与调试指南](radxa-bringup.zh-CN.md)完成系统烧录、接线、标定与手柄测试。

在板端安装提供 venv 的 Python 3、Git 和蓝牙工具，启用连接 IMU 的 I²C 总线。使用 radxa 账户并按下列目录安装，以匹配随附的 systemd 服务。

```bash
git clone https://github.com/Qiaozhi012/UniRex.git ~/Unirex
cd ~/Unirex/unirex_deploy
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check
```

私有仓库需要使用具有读取权限的 GitHub 凭据。离线检查通过后，连接总线与 IMU，确认运行账户可以访问串口、I²C 和手柄输入设备。支撑机身，在模型 q=0 参考姿态逐轴标定本机零位。策略包中的示例标定来自开发样机。各策略包应使用与自身关节坐标匹配的标定。

```bash
.venv/bin/python scripts/run_unirex_radxa.py
```

上述入口默认执行板端检查。核对关节反馈、安装方向和标定后，再启用固定站姿或手柄控制。标定命令、手柄配对后的输入诊断及服务安装见[部署手册](../unirex_deploy/README.md)。
