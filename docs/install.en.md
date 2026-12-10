# Installation and First Run

[简体中文](install.md)

## Training workstation

Use Linux with a CUDA-capable NVIDIA GPU and a compatible driver. Install Git and uv. From the repository root:

```bash
cd unirex_rl
uv sync --locked --python 3.12
uv run --locked python -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)"
uv run --locked unirex train velocity --num-envs 64 --iterations 5
```

Training outputs are saved under runs/. See the [training guide](training.md) for replay, export, and baseline checkpoint selection.

## Radxa

Install Python with venv support, Git and Bluetooth tools. Enable the I²C bus connected to the IMU and grant the runtime account access to the serial, I²C and input devices. The bundled systemd service expects the repository at /home/radxa/Unirex.

```bash
cd ~/Unirex/unirex_deploy
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/deploy_unirex_s288_real.py --bundle scripts/models/velstand --check
```

Refer to the [deployment guide](deployment.md) for staged hardware acceptance and calibrate the servos against their mechanical q=0 references. The sample calibration ships for offline checks. Run `.venv/bin/python scripts/run_unirex_radxa.py` to check installed sensors and inference timing before enabling motion.
