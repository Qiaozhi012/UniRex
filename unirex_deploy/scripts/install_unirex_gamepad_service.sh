#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/home/radxa/Unirex/unirex_deploy"
SERVICE_SOURCE="$PROJECT_DIR/systemd/unirex-gamepad.service"
BLUETOOTH_DROPIN_SOURCE="$PROJECT_DIR/systemd/bluetooth.service.d/10-radxa-uart.conf"

sudo install -m 0644 "$SERVICE_SOURCE" /etc/systemd/system/unirex-gamepad.service
sudo install -D -m 0644 "$BLUETOOTH_DROPIN_SOURCE" \
  /etc/systemd/system/bluetooth.service.d/10-radxa-uart.conf
sudo systemctl daemon-reload
sudo systemctl enable unirex-gamepad.service
sudo systemctl start bluetooth.service
sudo systemctl start unirex-gamepad.service
sudo systemctl status --no-pager unirex-gamepad.service
