# UniRex 软件安装

根据运行平台选择安装流程。使用预训练策略控制实机只需配置 Radxa。

## Radxa 部署

首次使用请按[实机调试指南](radxa-bringup.zh-CN.md)完成系统烧录、[无屏联网](radxa-bringup.zh-CN.md#headless)、[SSH 登录](radxa-bringup.zh-CN.md#first-ssh)、接线、软件安装、通信检查、关节标定和[手柄连接测试](radxa-bringup.zh-CN.md#gamepad)。试走通过后，可配置[上电自动启动与手柄回连](radxa-bringup.zh-CN.md#autostart)。已完成标定的设备可直接查阅[实机控制手册](../unirex_deploy/README.md)。

<a id="workstation"></a>
## 训练工作站

准备 Linux 工作站、支持 CUDA 的 NVIDIA GPU、匹配的显卡驱动、Git 和 uv。项目使用 Python 3.12，依赖版本记录在 [uv.lock](../unirex_rl/uv.lock)。

### 1. 安装依赖并检查 GPU

```bash
git clone https://github.com/Qiaozhi012/UniRex.git
cd UniRex/unirex_rl
uv sync --locked --python 3.12
uv run python -c "import torch; print(torch.cuda.is_available())"
```

输出应为 `True`。若输出为 `False`，请先检查显卡驱动及当前环境的 GPU 访问权限。

### 2. 回放预训练策略

```bash
uv run unirex play velstand --viewer viser
```

在浏览器打开终端显示的地址，确认仿真场景正常加载。退出回放后再执行训练检查。

### 3. 验证训练环境

```bash
uv run unirex train velocity --num-envs 64 --iterations 5
```

确认训练完成 5 轮并在 `runs/` 下生成运行目录。完整训练、回放和导出流程见[仿真与训练手册](../unirex_rl/README.md)。
