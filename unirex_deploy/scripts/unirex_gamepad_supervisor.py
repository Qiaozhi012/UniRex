#!/usr/bin/env python3
"""Wait for LB+RB and supervise the real-robot VelStand process."""

from __future__ import annotations

import signal
import subprocess
import sys
import time
from pathlib import Path

from unirex_gamepad import CONTROLLER_ADDRESS, VelStandGamepad


ROOT = Path(__file__).resolve().parent


def run() -> int:
    gamepad = VelStandGamepad(mode="idle")
    child: subprocess.Popen | None = None
    connect_process: subprocess.Popen | None = None
    last_connection_attempt = 0.0
    stopping = False

    def stop(signum, frame) -> None:
        nonlocal stopping
        stopping = True
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    print("UniRex gamepad state machine ready. Idle mode has no active policy output.", flush=True)
    print("Hold LB+RB briefly to enter VelStand. Hold again for 1 s to return to zero torque.", flush=True)

    try:
        while not stopping:
            now = time.monotonic()
            if connect_process is not None and connect_process.poll() is not None:
                connect_process = None
            if CONTROLLER_ADDRESS and not gamepad.reader.connected and connect_process is None and now - last_connection_attempt >= 15.0:
                try:
                    connect_process = subprocess.Popen(
                        ["timeout", "--kill-after=1s", "10s",
                         "bluetoothctl", "--timeout", "8", "connect", CONTROLLER_ADDRESS],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except OSError:
                    connect_process = None
                last_connection_attempt = now
            result = gamepad.poll()
            if result == "start" and not stopping:
                gamepad.close()
                print("Starting VelStand from gamepad chord.", flush=True)
                child = subprocess.Popen([
                    sys.executable,
                    str(ROOT / "run_unirex_radxa.py"),
                    "--run",
                    "--gamepad",
                ])
                if stopping:
                    child.send_signal(signal.SIGINT)
                status = child.wait()
                child = None
                print(f"VelStand process exited with status {status}. Returning to idle.", flush=True)
            time.sleep(0.02)
    finally:
        gamepad.close()
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=5)
        if connect_process is not None and connect_process.poll() is None:
            connect_process.terminate()
            connect_process.wait(timeout=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
