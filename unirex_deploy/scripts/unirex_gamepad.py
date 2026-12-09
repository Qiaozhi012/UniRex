"""Linux evdev reader and command mapping for the Xbox-compatible gamepad."""

from __future__ import annotations

import fcntl
import glob
import os
import select
import struct
import time
from pathlib import Path


DEVICE_NAME = "Xbox Wireless Controller"
CONTROLLER_ADDRESS = os.environ.get("UNIREX_GAMEPAD_ADDRESS", "").strip().upper()
EV_SYN = 0x00
SYN_DROPPED = 3
EV_KEY = 0x01
EV_ABS = 0x03
BTN_A, BTN_B, BTN_TL, BTN_TR = 304, 305, 310, 311
ABS_X, ABS_Y, ABS_Z, ABS_RX, ABS_RY, ABS_RZ = range(6)
ABS_GAS, ABS_BRAKE = 9, 10
DEADZONE = 0.08
RELEASE_SECONDS = 0.25
ENTRY_HOLD_SECONDS = 0.15
EXIT_HOLD_SECONDS = 1.0
EVENT = struct.Struct("@llHHi")
ABS_INFO = struct.Struct("@iiiiii")


def _eviocgabs(code: int) -> int:
    return (2 << 30) | (ABS_INFO.size << 16) | (ord("E") << 8) | (0x40 + code)


def _eviocgbit(event_type: int, size: int) -> int:
    return (2 << 30) | (size << 16) | (ord("E") << 8) | (0x20 + event_type)


def _supported_abs_codes(fd: int) -> set[int]:
    data = bytearray(8)
    fcntl.ioctl(fd, _eviocgbit(EV_ABS, len(data)), data, True)
    bitmap = int.from_bytes(data, byteorder="little")
    return {code for code in range(64) if bitmap & (1 << code)}


def _read_buttons(fd: int) -> dict[int, bool]:
    size = BTN_TR // 8 + 1
    data = bytearray(size)
    capability = bytearray(size)
    fcntl.ioctl(fd, _eviocgbit(EV_KEY, size), capability, True)
    request = (2 << 30) | (size << 16) | (ord("E") << 8) | 0x18
    fcntl.ioctl(fd, request, data, True)
    buttons = {}
    for code in (BTN_TL, BTN_TR, BTN_A, BTN_B):
        byte, bit = divmod(code, 8)
        if code in (BTN_TL, BTN_TR) and not capability[byte] & (1 << bit):
            raise RuntimeError(f"Gamepad is missing shoulder button {code}")
        buttons[code] = bool(data[byte] & (1 << bit))
    return buttons


def _read_axis(fd: int, code: int) -> tuple[int, int, int]:
    data = bytearray(ABS_INFO.size)
    fcntl.ioctl(fd, _eviocgabs(code), data, True)
    value, minimum, maximum, _, _, _ = ABS_INFO.unpack(data)
    if minimum >= maximum:
        raise RuntimeError(f"Gamepad axis {code} has an invalid range")
    return value, minimum, maximum


class GamepadReader:
    def __init__(self) -> None:
        self.fd: int | None = None
        self.axes: dict[int, tuple[int, int]] = {}
        self.axis_map: dict[str, int] = {}
        self.values: dict[int, int] = {}
        self.buttons: dict[int, bool] = {}

    @property
    def connected(self) -> bool:
        return self.fd is not None

    def open(self) -> bool:
        if self.fd is not None:
            return True
        for path in glob.glob("/dev/input/event*"):
            device = Path("/sys/class/input") / Path(path).name / "device"
            fd = None
            try:
                if (device / "name").read_text().strip() != DEVICE_NAME:
                    continue
                if CONTROLLER_ADDRESS and (device / "uniq").read_text().strip().upper() != CONTROLLER_ADDRESS:
                    continue
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                supported = _supported_abs_codes(fd)
                right_x, right_y, left_trigger, right_trigger = (
                    (ABS_RX, ABS_RY, ABS_Z, ABS_RZ)
                    if {ABS_RX, ABS_RY}.issubset(supported)
                    else (ABS_Z, ABS_RZ, ABS_BRAKE, ABS_GAS)
                )
                axis_map = {
                    "lx": ABS_X, "ly": ABS_Y, "rx": right_x, "ry": right_y,
                    "lt": left_trigger, "rt": right_trigger,
                }
                if not set(axis_map.values()).issubset(supported):
                    raise RuntimeError(f"Unsupported Xbox axis layout: {sorted(supported)}")
                samples = {code: _read_axis(fd, code) for code in axis_map.values()}
                axes = {code: (lo, hi) for code, (_, lo, hi) in samples.items()}
                values = {code: value for code, (value, _, _) in samples.items()}
                buttons = _read_buttons(fd)
            except (OSError, RuntimeError):
                try:
                    if fd is not None:
                        os.close(fd)
                except OSError:
                    pass
                continue
            self.fd, self.axes, self.axis_map = fd, axes, axis_map
            self.values = values
            self.buttons = buttons
            print(f"Gamepad connected: {DEVICE_NAME} ({path}), axes={axis_map}", flush=True)
            return True
        return False

    def poll(self) -> dict[str, float | bool] | None:
        if not self.open():
            return None
        assert self.fd is not None
        try:
            while select.select([self.fd], [], [], 0)[0]:
                data = os.read(self.fd, EVENT.size * 32)
                if not data:
                    raise OSError("gamepad disconnected")
                for offset in range(0, len(data) - EVENT.size + 1, EVENT.size):
                    _, _, event_type, code, value = EVENT.unpack_from(data, offset)
                    if event_type == EV_SYN and code == SYN_DROPPED:
                        raise OSError("gamepad event queue overflow")
                    if event_type == EV_ABS and code in self.axes:
                        self.values[code] = value
                    elif event_type == EV_KEY and code in self.buttons:
                        self.buttons[code] = bool(value)
        except OSError as exc:
            print(f"Gamepad input lost ({exc}).", flush=True)
            self.close()
            return None
        return {
            "lx": self._stick(self.axis_map["lx"], invert=False),
            "ly": self._stick(self.axis_map["ly"], invert=True),
            "rx": self._stick(self.axis_map["rx"], invert=False),
            "ry": self._stick(self.axis_map["ry"], invert=True),
            "lt": self._trigger(self.axis_map["lt"]),
            "rt": self._trigger(self.axis_map["rt"]),
            "lb": self.buttons[BTN_TL],
            "rb": self.buttons[BTN_TR],
            "a": self.buttons[BTN_A],
            "b": self.buttons[BTN_B],
        }

    def _stick(self, code: int, *, invert: bool) -> float:
        minimum, maximum = self.axes[code]
        center = (minimum + maximum) / 2
        half_range = (maximum - minimum) / 2
        value = (self.values[code] - center) / half_range
        value = max(-1.0, min(1.0, value))
        if invert:
            value = -value
        if abs(value) <= DEADZONE:
            return 0.0
        return (value - (DEADZONE if value > 0 else -DEADZONE)) / (1 - DEADZONE)

    def _trigger(self, code: int) -> float:
        minimum, maximum = self.axes[code]
        value = (self.values[code] - minimum) / (maximum - minimum)
        return max(0.0, min(1.0, value))

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
        self.fd = None
        self.axes.clear()
        self.axis_map.clear()
        self.values.clear()
        self.buttons.clear()


class VelStandGamepad:
    """Gamepad command source. Holding LB+RB exits through KeyboardInterrupt."""

    def __init__(self, *, mode: str) -> None:
        if mode not in ("idle", "active"):
            raise ValueError("mode must be idle or active")
        self.reader = GamepadReader()
        self.mode = mode
        self.reset_chord()
        self.vx = self.wz = 0.0
        self.head = [0.0] * 4
        self.mouth = None
        self.ground_pick_requested = False
        self.ground_pick_held = True
        self.sitstand_requested = False
        self.sitstand_held = True

    def reset_chord(self) -> None:
        self.release_since: float | None = None
        self.combo_since: float | None = None
        self.armed = False

    def update_chord(self, state: dict[str, float | bool], now: float) -> bool:
        lb, rb = state["lb"], state["rb"]
        if not self.armed:
            if lb or rb:
                self.release_since = None
            elif self.release_since is None:
                self.release_since = now
            elif now - self.release_since >= RELEASE_SECONDS:
                self.armed = True
                print(f"{self.mode}: LB and RB released and armed", flush=True)
            return False
        if not (lb and rb):
            self.combo_since = None
        elif self.combo_since is None:
            self.combo_since = now
            print(f"{self.mode}: LB+RB pressed", flush=True)
        elif now - self.combo_since >= (ENTRY_HOLD_SECONDS if self.mode == "idle" else EXIT_HOLD_SECONDS):
            self.reset_chord()
            print(f"{self.mode}: LB+RB hold accepted", flush=True)
            return True
        return False

    def poll(self):
        state = self.reader.poll()
        if state is None:
            self.reset_chord()
            self.vx = self.wz = 0.0
            self.head[:] = [0.0] * 4
            self.mouth = None
            if self.mode == "active":
                print("Gamepad input unavailable; stopping VelStand.", flush=True)
                raise KeyboardInterrupt
            return None

        if self.update_chord(state, time.monotonic()):
            if self.mode == "idle":
                return "start"
            raise KeyboardInterrupt

        chord = state["lb"] and state.get("b", False)
        self.ground_pick_requested = (
            self.mode == "active" and self.armed and chord and not state.get("a", False)
            and not state["rb"] and not self.ground_pick_held
        )
        self.ground_pick_held = chord
        sitstand_chord = state["lb"] and state.get("a", False)
        self.sitstand_requested = (
            self.mode == "active" and self.armed and sitstand_chord
            and not state["rb"] and not state.get("b", False) and not self.sitstand_held
        )
        self.sitstand_held = sitstand_chord
        forward_stick = state["ly"]
        self.vx = (0.21 if forward_stick >= 0.0 else 0.28) * forward_stick
        self.wz = -0.7 * state["lx"]
        self.head[1] = 0.5 * state["ry"]
        self.head[2] = -0.7 * state["rx"]
        if self.mode == "active" and self.armed:
            self.mouth = state["rt"]
        return self

    @property
    def vy(self) -> float:
        return 0.0

    def start(self) -> None:
        if not self.reader.open():
            raise RuntimeError("Paired gamepad input is unavailable")
        print("Release LB and RB, then hold both for 1 s to exit VelStand.", flush=True)

    def close(self) -> None:
        self.reader.close()
        self.reset_chord()
