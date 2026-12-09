#!/usr/bin/env python3
"""Read and display gamepad inputs only. This script never opens motor devices."""

from __future__ import annotations

import time

from unirex_gamepad import VelStandGamepad


def main() -> int:
    gamepad = VelStandGamepad(mode="idle")
    print("Read-only gamepad diagnostic. Move each stick and trigger, then test LB+RB.", flush=True)
    previous = None
    last_print = 0.0
    try:
        while True:
            state = gamepad.reader.poll()
            now = time.monotonic()
            if state is None:
                if previous is not None:
                    print("Gamepad disconnected.", flush=True)
                gamepad.mode = "idle"
                gamepad.reset_chord()
                previous = None
                time.sleep(0.1)
                continue
            rounded = tuple(round(state[key], 2) for key in ("lx", "ly", "rx", "ry", "lt", "rt"))
            rounded += (int(state["lb"]), int(state["rb"]))
            if rounded != previous and now - last_print >= 0.05:
                print(
                    "lx={:+.2f} ly={:+.2f} rx={:+.2f} ry={:+.2f} LT={:.2f} RT={:.2f} LB={} RB={}".format(*rounded),
                    flush=True,
                )
                previous = rounded
                last_print = now
            if gamepad.update_chord(state, now):
                gamepad.mode = "active" if gamepad.mode == "idle" else "idle"
                print(f"Simulated state now {gamepad.mode}. Release LB and RB before the next hold.", flush=True)
            time.sleep(0.01)
    except KeyboardInterrupt:
        return 0
    finally:
        gamepad.close()


if __name__ == "__main__":
    raise SystemExit(main())
