# UniRex 实机调试指南

本文介绍如何在 Radxa ZERO 3W 上安装 UniRex 运行环境，完成硬件通信检查、关节标定、站姿验证和蓝牙手柄测试。使用仓库随附的 VelStand 预训练策略，板端无需安装 PyTorch 或 CUDA。

[系统烧录](#os) · [无屏联网](#headless) · [SSH 登录](#first-ssh) · [硬件连接](#wiring) · [软件安装](#install) · [通信检查](#comm) · [关节标定](#zero) · [站姿验证](#home) · [手柄控制](#gamepad) · [故障排查](#trouble)

> [!WARNING]
> 接线前断开电源。标定及首次站姿测试时，使用支架固定机身，使双脚离地，确保各关节有足够的运动空间。行走测试时使用防跌保护装置，并确保可以立即切断舵机电源。禁止同时运行多个舵机控制程序。

<a id="os"></a>
## 1. 烧录系统与首次 SSH 登录

使用 microSD 卡时，可以在电脑上预先配置 Wi-Fi 和 SSH，无需接显示器或键盘。已烧录 eMMC 或需要在桌面联网时，按 [1.3 有屏配置](#desktop) 操作。已经可以通过 SSH 登录的读者可直接做[系统检查](#first-check)。

### 1.1 准备与烧录

| 项目 | 要求 |
|---|---|
| 主控板与供电 | Radxa ZERO 3W，使用 [USB-C 1（USB 2.0 OTG）](https://docs.radxa.com/en/zero/zero3/getting-started/preparation) 供电，仅支持 5 V，建议电源额定输出至少 2 A |
| 存储介质 | 推荐 32 GB 或更大的 microSD 卡和读卡器，也可使用带 eMMC 的板型 |
| 系统镜像 | 从 [Radxa 资源中心](https://docs.radxa.com/en/zero/zero3/download) 下载 ZERO 3W 的 Debian 12 arm64 镜像并解压。本节无屏流程实测使用 `radxa-zero3_bookworm_kde_b1.img` |
| 开发电脑与网络 | 准备 [balenaEtcher](https://etcher.balena.io/) 或 Rufus。电脑和主控板应接入同一可信局域网，设备之间允许互访 |

**烧录会清除目标介质上的数据。** 先备份并核对设备容量，再选择一种方式。

- **microSD 卡**。将卡通过读卡器连接到电脑。在 balenaEtcher 中依次选择 **Flash from file**、**Select target** 和 **Flash!**。等待校验完成。无屏配置需要在首次启动前编辑卡上的文件，请先留在电脑上。若烧录工具已弹出卡片，重新插入读卡器。参见 [microSD 烧录图解](https://docs.radxa.com/en/zero/zero3/getting-started/install-os)。
- **板载 eMMC**。移除 microSD 卡并断电，按住板背的 Maskrom 键，通过 USB 数据线将 USB-C 1（OTG）连接至电脑。识别到 Maskrom 设备后松开按键，按 [eMMC 烧录说明](https://docs.radxa.com/en/zero/zero3/low-level-dev/install-os-on-emmc) 加载对应的 Loader 并写入镜像。完成后断开数据线，转到 [1.3](#desktop)。

<a id="headless"></a>
### 1.2 无屏配置 Wi-Fi 和 SSH

在**开发电脑**上打开 microSD 卡。实测镜像包含 `config`（初始化配置）、`efi`（启动）和 `rootfs`（Debian 系统）三个分区。Ubuntu 上可用 `lsblk -o NAME,LABEL,SIZE,MOUNTPOINTS` 查看实际挂载位置。

1. 对于上述实测镜像，打开 `config` 分区中的 `config.txt`，Ubuntu 上常见路径为 `/media/<用户名>/config/config.txt`。保留原内容，在末尾分两行追加以下命令。其他镜像若按[官方无屏指南](https://docs.radxa.com/zero/zero/radxa-os/headless)使用 `before.txt` 做首次初始化，请按卡内[配置示例](https://github.com/radxa-pkg/rsetup/blob/main/config/before.txt)编辑该文件，避免在两处重复配置。
2. 将 `WIFI_NAME` 和 `WIFI_PASSWORD` 替换为实际网络名称和密码。先启用 SSH，再连接 Wi-Fi。

```text
enable_service ssh
connect_wi-fi WIFI_NAME WIFI_PASSWORD
```

> [!IMPORTANT]
> 实测镜像中的 `rsetup 0.4.16` 按空白字符拆分参数，会把引号当作名称或密码的一部分。**不要加引号**。名称或密码含空格时，改用桌面或串口配置网络。配置文件含明文密码，请勿上传或分享。

保存文件，安全弹出整张卡。主控板断电时插卡，接通 USB-C 1 电源，首次启动等待约 2～3 分钟，然后直接进入 [1.4](#first-ssh)。

<a id="desktop"></a>
### 1.3 有屏配置（可选）

断电时接好显示器和键盘，使用 microSD 卡时先插卡。通过 USB-C 1 上电，登录桌面并连接 Wi-Fi。实测镜像的初始用户名和密码均为 `radxa`。在**主控板终端**启用 SSH 并查看 IP 地址。

```bash
sudo systemctl enable --now ssh
hostname -I
```

<a id="first-ssh"></a>
### 1.4 查找主控板并登录

在**开发电脑**的终端执行以下命令。批量配置时，建议每次只给一块使用默认主机名的新板上电。

```bash
ssh radxa@radxa-zero3.local
```

如果局域网不支持 mDNS，或提示无法解析主机名，请在路由器的 DHCP 客户端列表中查找 `radxa-zero3`。也可在 Ubuntu 电脑上用 `ip -br addr` 确认电脑连接的网段，向网络管理员核对主控板的租约。将下面的示例地址替换为主控板的实际 IPv4 地址。

```bash
ssh radxa@192.168.1.100
```

首次连接时核对主机指纹，确认连接的是自己的主控板。上述镜像的默认用户名和初始密码均为 `radxa`。登录后立即在**主控板**上执行 `passwd` 修改密码。输入密码时终端不会显示字符。

<a id="first-check"></a>
### 1.5 检查初始化结果

在 **SSH 会话**中执行以下命令。

```bash
hostname
ip -br addr
cat /etc/os-release
uname -m
free -h
lsblk
df -h
systemctl is-active ssh
systemctl is-enabled ssh
```

确认主控板已获得局域网地址，系统为 Debian 12（Bookworm），架构为 `aarch64`。最后两条命令应依次输出 `active` 和 `enabled`，表示 SSH 正在运行且开机自启。实测 1 GB 板卡显示约 973 MiB 内存，标称 32 GB 的卡显示约 29.1 GiB，其他容量的设备以实际输出为准。

检查通过后，执行 `sudo poweroff`，等待关机后断电，继续[连接硬件](#wiring)。如果无法登录，先按[首次启动排查](#boot-help)检查。

<a id="wiring"></a>
## 2. 连接硬件

关闭主控板并断开所有电源，完成以下接线后再给主控板上电。

按照[硬件清单](https://github.com/Qiaozhi012/UniRex/blob/HEAD/docs/hardware.md)完成装配。使用[宇树舵机调试助手](https://support.unitree.com/home/zh/J288-S288%20Servo/Quick_Start) 为 15 个 S288 舵机分配唯一 ID。将宇树单总线串口转 USB 模块连接至主控板的 USB Host 接口。

| 舵机 ID | 对应关节（按 ID 升序） |
|---|---|
| 0 | 嘴部 |
| 1、2、3 | 头部偏航、头部俯仰、颈部俯仰 |
| 4 | 尾部偏航 |
| 5–9 | 左髋偏航、左髋侧摆、左髋俯仰、左膝、左踝 |
| 10–14 | 右髋偏航、右髋侧摆、右髋俯仰、右膝、右踝 |

IMU 采用 I²C 接口。下表按 [ZERO 3W 40 针排针的物理编号](https://docs.radxa.com/en/zero/zero3/hardware-design/hardware-interface) 列出接线。接线前确认模块支持 3.3 V 供电及逻辑电平。

| IMU | 主控板引脚 | 功能 |
|---|---|---|
| VCC | Pin 1 | 3.3 V |
| GND | Pin 6 | 地 |
| SDA | Pin 27 | I2C4_SDA_M0 |
| SCL | Pin 28 | I2C4_SCL_M0 |

<a id="install"></a>
## 3. 安装运行环境

以下命令均在主控板上以 `radxa` 用户执行。安装期间保持舵机电源关闭。

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip bluez i2c-tools psmisc
sudo usermod -aG dialout,i2c,input "$USER"
sudo rsetup
```

在 **Overlays → Manage overlays** 中按空格选中 **Enable I2C4-M0**，保存并退出。执行 `sudo reboot`，重启后重新登录。参见 [Radxa 设备树设置](https://docs.radxa.com/en/template/tcm/os-config/rsetup/devicetree)。

```bash
git clone https://github.com/Qiaozhi012/UniRex.git ~/Unirex
cd ~/Unirex/unirex_deploy
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check
```

看到 `Verified` 后继续。此步骤仅检查策略包和推理环境。**每次重新登录后，先执行以下命令。**

```bash
cd ~/Unirex/unirex_deploy
source .venv/bin/activate
export BUNDLE="$PWD/scripts/models/velstand"
```

<a id="comm"></a>
## 4. 检查通信

### 4.1 串口与 IMU

```bash
id -nG
ls -l /dev/serial/by-id/ /dev/ttyACM* /dev/i2c-4
python scripts/run_unirex_radxa.py --bundle "$BUNDLE"
```

| 检查项 | 通过条件 |
|---|---|
| 用户权限 | 包含 `dialout`、`i2c`、`input` |
| 通信模块 | `serial_present` 为 `true`。默认端口为 `/dev/ttyACM0` |
| IMU | `imu_candidates` 仅包含一个设备，总线为 4，地址为 `0x6a` 或 `0x6b` |
| 电机控制 | `motor_io` 为 `false`，检查过程不驱动舵机 |

检查 IMU 安装方向。保持舵机断电，将机身水平放置。下例使用总线 4、地址 `0x6A`，请按检测结果调整。启动时保持静止，出现提示后再转动机身。

```bash
python - <<'PY'
import sys, time
sys.path.insert(0, "scripts")
from unirex_imu_mounting import load_mounting
from robot_control.imu.mounted_lsm6dsv16x import MountedLSM6DSV16X

imu = MountedLSM6DSV16X(bus=4, address=0x6A, **load_mounting())
try:
    imu.start()
    print("请依次转动机身，按 Ctrl+C 退出")
    while True:
        s = imu.latest()
        print("重力方向", s.projected_gravity.round(2),
              "角速度 XYZ", s.angular_velocity_rad_s.round(2))
        time.sleep(0.1)
except KeyboardInterrupt:
    pass
finally:
    imu.close()
PY
```

水平静止时，重力方向应接近 `[0, 0, -1]`，角速度应接近零。依次抬高机身左侧、向前俯身、向左转动机身，运动时对应的 X、Y、Z 角速度应分别为正。若轴向不符，检查安装方向及 `scripts/unirex_imu_mounting.json`，校正后重新测试。

### 4.2 舵机反馈

固定机身后接通舵机电源。若已安装手柄服务，先退出运动控制，再执行 `sudo systemctl stop unirex-gamepad.service`。执行 `sudo fuser -v /dev/ttyACM0`，确认无进程占用串口。

以下命令向各舵机发送零增益、零力矩请求，读取编码器和电压。舵机在此过程中不提供支撑力。

```bash
python - <<'PY'
import sys
sys.path.insert(0, "scripts")
from s288_calibration_io import UnitreeMotorSDK, require_state

bus = UnitreeMotorSDK(list(range(15)), "/dev/ttyACM0",
                      timeout=0.03, position_target_source="rotor")
try:
    for mid in range(15):
        state = require_state(bus, mid)
        print(f"ID {mid:02d}  Rotor={state.pos_rad:+.4f} rad  U={state.voltage:.1f} V")
finally:
    bus.close()
PY
```

确认 ID 0–14 均有反馈且无故障提示。若读取中断，先检查报错 ID 对应的供电、线序及编号。

<a id="zero"></a>
## 5. 标定关节

### 5.1 设置机械零位

![UniRex 机械零位正视图、侧视图和斜视图](images/UniRex_board_zero.png)

按图将机身调至水平，头颈和尾部居中，双腿自然伸直。以机器人自身方向区分左右。标定基准为机械零位 `q = 0`，不要按 HOME 站姿采集，也不要为使脚底贴地而预先内收髋关节。

> [!IMPORTANT]
> 每台机器人必须独立标定。首次标定前，先移出策略包中的示例文件，防止程序沿用已有方向。下列备份命令仅在首次标定时执行一次。重新标定单个分组时保留当前文件。

```bash
if [ -f "$BUNDLE/calibration.json" ]; then
  mv "$BUNDLE/calibration.json" "$BUNDLE/calibration.$(date +%Y%m%d-%H%M%S).bak"
fi
```

### 5.2 分组采集零点

依次执行以下四条命令。每次仅需调整当前分组，确认姿态后按 Enter，保持静止约 2 秒。等待保存完成后再进行下一组。

```bash
# 头颈（ID 1–3）
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" --group head

# 左腿（ID 5–9）
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" --group left

# 右腿（ID 10–14）
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" --group right

# 尾部（ID 4）
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" --output "$BUNDLE/calibration.json" --group tail
```

四组数据合并保存至 `scripts/models/velstand/calibration.json`。完成后应显示 `All 14 homes are captured`。嘴部舵机 ID 0 单独标定，不参与站姿控制。

### 5.3 校验关节方向

此步骤会逐个驱动关节。保持机身固定，为正反两个方向预留运动空间。测试膝关节前略微屈膝，避免触及机械限位。

```bash
python scripts/calibrate_unirex_s288.py --config "$BUNDLE/robot_config.json" \
  --output "$BUNDLE/calibration.json" --calibrate-directions --group all
```

核对提示的 ID 和关节名称后，按 Enter 执行小幅点动。按下表判断关节相对于上一级连杆的运动方向。

| ID | 模型正方向 |
|---|---|
| 1 | 头部向左转 |
| 2、3 | 头部、颈部向前下方俯 |
| 4 | 从上方观察，尾部逆时针转动 |
| 5、10 | 从上方观察，大腿绕髋部顺时针转动 |
| 6、11 | 脚向机器人左侧摆动 |
| 7、12 | 左大腿向后，右大腿向前 |
| 8、13 | 左小腿向前，右小腿向后 |
| 9、14 | 左脚尖下压，右脚尖上抬 |

与模型正方向一致输入 `y`，相反输入 `n`，保存已完成项并退出输入 `q`。若实际动作关节与提示的 ID 不符，立即按 Ctrl+C 停止，断电检查舵机编号。

<a id="home"></a>
## 6. 验证 HOME 站姿

先检查 14 个关节的零点和方向记录。

```bash
python scripts/stand_unirex_s288.py --config "$BUNDLE/robot_config.json" \
  --calibration "$BUNDLE/calibration.json" --check
```

检查通过后，保持双脚离地，执行以下命令。显式指定 VelStand 策略目录，确保站姿测试与后续手柄控制使用同一份标定。

```bash
python scripts/run_unirex_radxa.py --bundle "$BUNDLE" --home
```

机器人将在约 12 秒内平滑过渡至 HOME。日志由 `RAMP` 变为 `HOLD` 后，确认左右腿姿态对称、脚底基本水平，各关节无干涉或持续振动。HOME 仅保持固定姿态，不提供动态平衡。托稳机身，按 Ctrl+C 卸力，等待程序退出。

<a id="gamepad"></a>
## 7. 配对手柄并测试行走

### 7.1 蓝牙配对

将手柄切换到兼容 Xbox 的蓝牙配对模式。在主控板上启动蓝牙服务。

```bash
sudo systemctl enable --now bluetooth
bluetoothctl
```

在 `bluetoothctl` 中逐行执行。扫描到目标手柄后，将 `<MAC>` 替换为实际蓝牙地址。

```text
power on
agent on
default-agent
scan on
pair <MAC>
trust <MAC>
connect <MAC>
info <MAC>
scan off
quit
```

确认 `Paired`、`Trusted`、`Connected` 均为 `yes`。程序默认匹配 `Xbox Wireless Controller`。连接多台同名设备时，执行 `export UNIREX_GAMEPAD_ADDRESS="<MAC>"` 指定手柄。

### 7.2 验证输入

保持手柄控制服务停止，执行只读诊断。

```bash
python scripts/diagnose_unirex_gamepad.py
```

依次拨动摇杆、按压扳机和肩键，确认各通道独立变化且松开后回中。按下表测试 LB + RB，确认模拟状态能在 `idle` 和 `active` 间切换。按 Ctrl+C 退出。

### 7.3 启动运动控制

先检查手柄模式所需的策略包。未标定嘴部时，程序将禁用嘴部控制，仍可测试行走。

```bash
python scripts/deploy_unirex_s288_real.py --bundle "$BUNDLE" --gamepad --check
```

安装防跌保护装置，将机器人直立放置在平整、防滑的地面上，保持机身静止、摇杆回中。执行以下命令启动前台控制程序。

```bash
python scripts/unirex_gamepad_supervisor.py
```

| 操作 | 功能 |
|---|---|
| 松开 LB、RB 至少 0.25 秒，再同时按住约 0.15 秒 | 从待机进入 VelStand |
| 左摇杆上下 / 左右 | 前进、后退 / 转向 |
| 右摇杆上下 / 左右 | 头部俯仰 / 偏航 |
| 松开 LB、RB 至少 0.25 秒，再同时按住 1 秒 | 退出运动控制并卸力 |

首次测试先确认机器人能稳定站立，再轻推左摇杆低速前进，松开后确认停止行走。托稳机身后退出运动控制，确认返回 `idle`，再按 Ctrl+C 关闭前台程序。**摇杆回中仅清零运动指令，舵机仍处于受控状态。**

### 7.4 配置开机待命（可选）

前台测试通过并退出后执行。服务启动后进入待机状态，等待手柄指令。

```bash
sudo bash scripts/install_unirex_gamepad_service.sh
systemctl status unirex-gamepad.service --no-pager
```

服务不会继承终端的环境变量。如需绑定手柄，执行 `sudo systemctl edit unirex-gamepad.service`，写入以下内容并替换地址。

```ini
[Service]
Environment=UNIREX_GAMEPAD_ADDRESS=<MAC>
```

保存后在待机状态执行 `sudo systemctl restart unirex-gamepad.service`。再次标定或运行前台程序前，先退出运动控制，再执行 `sudo systemctl stop unirex-gamepad.service`。

<a id="trouble"></a>
## 8. 常见问题

<a id="boot-help"></a>
### 首次启动与 SSH

| 现象 | 处理方法 |
|---|---|
| 找不到主控板 IP | 检查供电、Wi-Fi 名称和密码，确认没有多余引号。检查路由器 DHCP 列表，确认电脑和主控板在同一局域网 |
| SSH 连接超时 | 核对当前 IP，确认主控板已联网，检查访客网络或客户端隔离是否阻止设备互访 |
| SSH 连接被拒绝 | 在主控板本地终端执行 `systemctl status ssh`，按 [1.3](#desktop) 启用服务 |
| SSH 密码错误 | 确认用户名为 `radxa`。已改过密码的板子应使用新密码 |
| 无法启动 | 核对镜像型号、烧录校验结果和供电，尝试查看启动日志 |

**离线查看日志**。如果主控板无法联网，先关机并断电，再取出 microSD 卡。在 Ubuntu 电脑上挂载 `rootfs` 分区，按实际挂载位置调整第一行。以下命令读取卡上最后一次启动的记录，需要该次启动已写入持久化日志。

```bash
ROOTFS="/media/$USER/rootfs"
sudo journalctl --directory="$ROOTFS/var/log/journal" \\
  -b 0 -u rsetup.service -u NetworkManager.service -u ssh.service
```

实测中曾出现 SSH 已监听 22 端口，但 Wi-Fi 连续连接失败 10 次的情况。日志显示 `rsetup` 把双引号也读进了网络名称。去掉 `config.txt` 中名称和密码两侧的引号后，安全弹出卡片，断电插卡再启动，Wi-Fi 和 SSH 均恢复正常。

### 实机调试

| 现象 | 处理方法 |
|---|---|
| 串口不存在或无访问权限 | 检查 USB 数据线、设备编号和 `dialout` 用户组。新增用户组后重新登录 |
| `imu_candidates` 为空 | 确认已启用 I2C4-M0 并重启。断电检查 Pin 27、Pin 28、供电和共地 |
| `Incomplete zero/direction` | 确认四组零点和方向已写入同一份 `calibration.json` |
| HOME 过渡时提示超限 | 卸力后检查初始姿态、零点及关节方向。禁止通过扩大限位继续测试 |
| 蓝牙已连接但无输入 | 检查手柄模式、设备名称、蓝牙地址和 `input` 用户组 |
| 手柄服务无法启动 | 执行 `journalctl -u unirex-gamepad.service -b -n 50 --no-pager`，检查安装目录和虚拟环境 |

更换舵机或重新装配关节后，应重新确认零点和方向。更新软件前，将本机标定文件备份至仓库以外的目录。
