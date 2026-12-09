"""Characterize frozen VelStand body commands in MuJoCo."""

import argparse
from collections.abc import Callable
from pathlib import Path

import numpy as np

from .emotion_replay import dump_json, run_clips
from .emotions import Emotion, TRACKED_AXES

AXES = ("body_pitch", "body_roll", "body_z")
STEP = dict(zip(AXES, (0.10, 0.08, 0.008), strict=True))
SINE = dict(zip(AXES, (0.08, 0.06, 0.006), strict=True))
STEP_STARTS = (0.8, 3.8)
STEP_HOLD = 2.2
SINE_START = 0.8
FREQUENCY = 0.5
SINE_END = SINE_START + 3 / FREQUENCY
SAMPLE_DT = 0.02


def experiment(name: str, duration: float, command: Callable[[np.ndarray], dict]) -> Emotion:
    t = np.arange(round(duration / SAMPLE_DT) + 1) * SAMPLE_DT
    values = np.zeros((len(t), len(TRACKED_AXES) + 1))
    for axis, series in command(t).items():
        values[:, TRACKED_AXES.index(axis)] = series
    return Emotion(name, t, values, (), {}, 0., duration)


def stepped(t, amplitude):
    positive, negative = [
        (t >= start - 1e-9) & (t < start + STEP_HOLD - 1e-9) for start in STEP_STARTS
    ]
    return amplitude * (positive.astype(float) - negative)


def oscillation(t):
    phase = 2 * np.pi * FREQUENCY * (t - SINE_START)
    envelope = ((t >= SINE_START) & (t <= SINE_END)).astype(float)
    return phase, envelope


def sinusoidal_axis(t, axis, amplitude):
    phase, envelope = oscillation(t)
    return {axis: amplitude * np.sin(phase) * envelope}


def experiments():
    for axis in AXES:
        yield experiment(axis + "_step", 6.4, lambda t: {axis: stepped(t, STEP[axis])})
        yield experiment(axis + "_sine", 7.2, lambda t: sinusoidal_axis(t, axis, SINE[axis]))
    yield experiment("body_roll_small_sine", 7.2, lambda t: sinusoidal_axis(t, "body_roll", 0.035))

    def combined(t, gain=1.):
        phase, envelope = oscillation(t)
        return {
            "body_pitch": gain * 0.065 * np.sin(phase) * envelope,
            "body_roll": gain * 0.045 * np.sin(phase + np.pi/4) * envelope,
            "body_z": -gain * 0.004 * (1 - np.cos(phase)) * envelope,
            "neck_pitch": gain * 0.12 * np.sin(phase) * envelope,
            "head_pitch": gain * 0.18 * np.sin(phase - np.pi/4) * envelope,
            "head_yaw": gain * 0.23 * np.sin(phase + np.pi/4) * envelope,
        }

    yield experiment("head_and_body_sine", 7.2, combined)
    yield experiment("head_and_body_small_sine", 7.2, lambda t: combined(t, .65))


def score_step(command_time, measurement_time, command, measured, axis):
    rows = []
    for onset, sign in zip(STEP_STARTS, (1, -1), strict=True):
        pre = (measurement_time >= onset - 0.3) & (measurement_time <= onset + 1e-9)
        cycle = (command_time >= onset - 1e-9) & (command_time < onset + STEP_HOLD - 1e-9)
        plateau = (measurement_time > onset + STEP_HOLD - 0.6) & (measurement_time <= onset + STEP_HOLD)
        if not pre.any() or not cycle.any() or plateau.sum() < 25:
            continue
        baseline = np.mean(measured[pre])
        response = np.mean(measured[plateau]) - baseline
        threshold = max(abs(response) * .5, STEP[axis] * .1)
        above = sign * (measured[cycle] - baseline) >= threshold
        sustained = np.flatnonzero(np.convolve(above.astype(int), np.ones(5, dtype=int), mode="valid") == 5)
        delay = None
        if sign * response >= STEP[axis] * .1 and sustained.size:
            delay = measurement_time[cycle][sustained[0]] - onset
        rows.append({
            "command": sign * STEP[axis], "baseline": float(baseline),
            "settled": float(baseline + response), "settled_delta": float(response),
            "mae": float(np.mean(np.abs(measured[cycle] - command[cycle]))),
            "delay_s": None if delay is None else float(delay),
        })
    return rows


def fit_harmonic(t, signal):
    omega = 2 * np.pi * FREQUENCY
    basis = np.column_stack((np.sin(omega * t), np.cos(omega * t), np.ones_like(t), t - t.mean()))
    coef = np.linalg.lstsq(basis, signal, rcond=None)[0]
    residual = np.sum((signal - basis @ coef)**2)
    trend_residual = np.sum((signal - np.polyval(np.polyfit(t, signal, 1), t))**2)
    r2 = 1 - residual / trend_residual if trend_residual > 1e-12 else 0.
    return np.hypot(*coef[:2]), np.arctan2(coef[1], coef[0]), r2


def score_sine(command_time, measurement_time, command, measured):
    # Fit the last two full cycles, allowing the intercept and slow drift to
    # differ from the sinusoid. Align each signal to its own clock.
    fit = (command_time >= SINE_START + 1/FREQUENCY - 1e-9) & (command_time < SINE_END - 1e-9)
    if fit.sum() < round(2 / FREQUENCY / SAMPLE_DT):
        return None
    u, phi_u, _ = fit_harmonic(command_time[fit], command[fit])
    y, phi_y, r2 = fit_harmonic(measurement_time[fit], measured[fit])
    phase = (phi_u - phi_y + np.pi) % (2*np.pi) - np.pi
    measurable = r2 >= .25 and y >= .1 * u
    return {
        "command_amplitude": float(u), "measured_amplitude": float(y),
        "gain": float(y/u), "harmonic_r2": float(r2),
        "mae": float(np.mean(np.abs(measured[fit] - command[fit]))),
        "delay_s": float(phase / (2*np.pi*FREQUENCY)) if measurable else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, help="VelStand PT checkpoint. Default uses baseline.json.")
    parser.add_argument("cases", nargs="*", help="Optional test names. Default runs all tests.")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    library = {clip.name: clip for clip in experiments()}
    if set(args.cases) - library.keys() or len(args.cases) != len(set(args.cases)):
        parser.error(f"Select unique cases from {', '.join(library)}")
    clips = [library[name] for name in args.cases] if args.cases else list(library.values())
    try:
        summary = run_clips(clips, args.output, args.device, args.seed,
                            checkpoint=args.checkpoint, render_video=False)
    except ValueError as error:
        parser.error(str(error))
    scores = {}
    for clip in clips:
        with np.load(args.output / f"{clip.name}.npz") as log:
            t, mt = log["policy_t_s"], log["measurement_t_s"]
            axes = TRACKED_AXES if clip.name.startswith("head_and_body") else (
                clip.name.rsplit("_", 1)[0].removesuffix("_small"),
            )
            for axis in axes:
                j = TRACKED_AXES.index(axis)
                tag = scores.setdefault(clip.name, {})
                if clip.name.endswith("_step"):
                    tag[axis] = score_step(t, mt, log["command"][:, j], log["measured"][:, j], axis)
                else:
                    tag[axis] = score_sine(t, mt, log["command"][:, j], log["measured"][:, j])
        entry = summary["clips"][clip.name]
        scores[clip.name]["safety"] = {k: entry[k] for k in (
            "status", "stop", "fell", "peak_body_tilt_deg", "rotor_speed", "output_speed",
        )}
    dump_json(args.output / "tracking.json", scores)


if __name__ == "__main__":
    main()
