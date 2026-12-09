"""Replay the official Microduck emotion library in UniRex MuJoCo VelStand."""

import argparse
import csv
from dataclasses import asdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import wave

import numpy as np

from .emotions import Emotion, HEAD_JOINTS, PRIORITY, TRACKED_AXES

PROJECT = Path(__file__).resolve().parents[2]
SPEED_REVIEW = 10.
SPEED_STOP = 11.
WARMUP_S = 1.2


def dump_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def configure_replay(cfg, seed):
    cfg.seed = seed
    cfg.scene.num_envs = 1
    cfg.auto_reset = False
    cfg.curriculum.clear()
    # Fixed home and nominal dynamics for comparing clips with the same seed.
    # Keep the initialized S288 friction fields, action history and biased stops.
    keep = {"expand_bam_friction_fields", "reset_action_history", "reset_base", "reset_robot_joints"}
    cfg.events = {
        name: event for name, event in cfg.events.items()
        if name in keep or name.startswith("biased_backlash_")
    }
    cfg.events["reset_base"].params["pose_range"] = {}
    cfg.observations["actor"].enable_corruption = False
    for command in cfg.commands.values():
        command.resampling_time_range = (1e6, 1e6)
    cfg.viewer.height, cfg.viewer.width = 480, 640
    cfg.viewer.distance, cfg.viewer.azimuth, cfg.viewer.elevation = .66, 145., -14.


def encode_video(raw, qpos, qvel, sound, destination):
    import mujoco
    from mjlab.viewer.offscreen_renderer import OffscreenRenderer

    renderer = OffscreenRenderer(raw.sim.mj_model, raw.cfg.viewer, raw.scene)
    renderer.initialize()
    data = mujoco.MjData(raw.sim.mj_model)
    temporary = destination.with_suffix(".part.mp4")
    fps = round(1 / raw.step_dt)
    ffmpeg = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{raw.cfg.viewer.width}x{raw.cfg.viewer.height}", "-r", str(fps),
        "-i", "pipe:0", "-i", str(sound), "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-threads", "2", "-pix_fmt", "yuv420p", "-crf", "19",
        "-c:a", "aac", "-af", "apad", "-shortest", "-movflags", "+faststart", str(temporary),
    ]
    try:
        with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as encoder:
            for q, qd in zip(qpos, qvel, strict=True):
                data.qpos[:] = q
                data.qvel[:] = qd
                mujoco.mj_forward(raw.sim.mj_model, data)
                renderer.renderer.update_scene(data, camera=renderer._cam)
                encoder.stdin.write(renderer.render().tobytes())
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError(f"ffmpeg failed for {destination}")
        temporary.replace(destination)
    finally:
        renderer.close()
        temporary.unlink(missing_ok=True)


def pose_measurement(robot, nominal_height, origin_z, head_output, head_home):
    x, y, z = robot.data.root_link_pos_w[0].cpu().numpy()
    w, qx, qy, qz = robot.data.root_link_quat_w[0].cpu().numpy()
    angles = np.array([
        np.arctan2(2 * (w*qx + qy*qz), 1 - 2 * (qx*qx + qy*qy)),
        np.arcsin(np.clip(2 * (w*qy - qz*qx), -1, 1)),
        np.arctan2(2 * (w*qz + qx*qy), 1 - 2 * (qy*qy + qz*qz)),
    ])
    tilt = np.degrees(np.arccos(np.clip(1 - 2 * (qx*qx + qy*qy), -1, 1)))
    height = z - origin_z
    tracked = np.r_[head_output - head_home, height - nominal_height, angles[1], angles[0]]
    return np.array([x, y, height]), angles, float(tilt), tracked


def replay(env, policy, emotion, sound, output, seed, *, render_video=True):
    import torch

    raw = env.unwrapped
    robot = raw.scene["robot"]
    nominal_height = raw.cfg.rewards["body_pose_tracking"].params["nominal_height"]
    origin_z = raw.scene.env_origins[0, 2].item()
    fall_cfg = raw.cfg.terminations["fallen_too_long"].params
    names = [n for n in robot.joint_names if not n.startswith("passive_")]
    rotor = [robot.joint_names.index(n) for n in names]
    backlash = [robot.joint_names.index(f"passive_{n}_backlash") for n in names]
    head = [names.index(n) for n in HEAD_JOINTS]
    head_home = robot.data.default_joint_pos[0, [rotor[i] for i in head]].cpu().numpy()

    audio_s = 0.
    if sound is not None:
        with wave.open(str(sound)) as wav:
            audio_s = wav.getnframes() / wav.getframerate()
    motion_end = float(emotion.timestamps[-1])
    dt = raw.step_dt
    n_ticks = max(math.floor((motion_end + 1e-9) / dt) + 1, math.ceil(audio_s / dt))
    warmup_ticks = round(WARMUP_S / dt)
    frames = [emotion.sample(k * dt) for k in range(-warmup_ticks, n_ticks + 1)]
    next_frame = frames[0]

    # Schedule before the normal observation pass. This leaves policy observation
    # ordering, action history, delays and normalization on their standard paths.
    command_manager = raw.command_manager
    compute_commands = command_manager.compute

    def apply_timeline(dt):
        compute_commands(dt)
        for name, value in next_frame.commands().items():
            term = command_manager.get_command(name)
            term[0].copy_(torch.as_tensor(value, dtype=term.dtype, device=term.device))

    substep = raw.metrics_manager.compute_substep
    samples = []

    def capture_substep():
        substep()
        q, qd = robot.data.joint_pos[0], robot.data.joint_vel[0]
        samples.append(torch.stack((q[rotor], q[rotor] + q[backlash],
                                    qd[rotor], qd[rotor] + qd[backlash])))

    raw.metrics_manager.compute_substep = capture_substep
    command_manager.compute = apply_timeline
    policy_log, physics_log, actor_commands, video_q, video_qd = [], [], [], [], []
    stop = None
    try:
        env.seed(seed)
        obs, _ = env.reset()
        with torch.no_grad():
            for i, frame in enumerate(frames[:-1]):
                t = (i - warmup_ticks) * dt
                next_frame = frames[i + 1]
                if render_video and t >= 0.:
                    video_q.append(raw.sim.data.qpos[0].cpu().numpy().copy())
                    video_qd.append(raw.sim.data.qvel[0].cpu().numpy().copy())
                samples.clear()
                actor_commands.append(obs["actor"][0, 48:61].clone())
                obs, _, done, _ = env.step(policy(obs))
                states = torch.stack(samples).cpu().numpy()
                position, rpy, tilt, tracked = pose_measurement(
                    robot, nominal_height, origin_z, states[-1, 1, head], head_home
                )
                fallen = tilt > fall_cfg["gate_tilt_above_deg"] or position[2] < fall_cfg["gate_z_below"]
                policy_log.append((t, frame, position, rpy, tilt, tracked, fallen))
                physics_log.extend(states)
                if not np.isfinite(states).all() or not np.isfinite(tracked).all() or bool(done.item()):
                    stop = "simulation_termination"
                elif np.abs(states[:, 2]).max() > SPEED_STOP:
                    stop = "rotor_speed_over_11_rad_s"
                elif fallen:
                    stop = "fall_threshold"
                if stop:
                    break
    finally:
        command_manager.compute = compute_commands
        raw.metrics_manager.compute_substep = substep

    times = np.array([row[0] for row in policy_log])
    playing = (times >= 0.) & (times <= motion_end + 1e-9)
    requested = np.stack([row[1].requested for row in policy_log])
    limited = np.stack([row[1].limited for row in policy_log])
    actor_commands = torch.stack(actor_commands).cpu().numpy()
    expected_commands = np.stack([
        np.concatenate(tuple(row[1].commands().values())) for row in policy_log
    ])
    np.testing.assert_allclose(actor_commands, expected_commands, atol=1e-7, rtol=0,
                               err_msg=f"{emotion.name}: Actor commands differ from the timeline")
    position = np.stack([row[2] for row in policy_log])
    rpy = np.stack([row[3] for row in policy_log])
    tilt = np.array([row[4] for row in policy_log])
    tracked = np.stack([row[5] for row in policy_log])
    fallen = np.array([row[6] for row in policy_log])
    mouth = np.array([row[1].mouth for row in policy_log])
    physics = np.stack(physics_log)
    rotor_q, output_q, rotor_qdot, output_qdot = physics.transpose(1, 0, 2)
    substep_times = times.repeat(raw.cfg.decimation) + np.tile(
        np.arange(1, raw.cfg.decimation + 1) * raw.physics_dt, len(times)
    )
    stem = output / emotion.name
    np.savez_compressed(
        stem.with_suffix(".npz"), joint_names=names, physics_t_s=substep_times,
        rotor_q_rad=rotor_q, output_q_rad=output_q, rotor_qdot_rad_s=rotor_qdot,
        output_qdot_rad_s=output_qdot, policy_t_s=times, measurement_t_s=times + dt,
        axes=TRACKED_AXES, requested=requested, command=limited, measured=tracked,
        actor_commands=actor_commands,
        body_xyz_m=position, body_rpy_rad=rpy, body_tilt_deg=tilt, fallen=fallen, mouth=mouth,
    )
    with stem.with_suffix(".csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "command_t_s", "measurement_t_s",
            *(f"{prefix}_{axis}" for prefix in ("requested", "command", "measured") for axis in TRACKED_AXES),
            "body_x_m", "body_y_m", "body_height_m", "body_roll_rad", "body_pitch_rad",
            "body_yaw_rad", "body_tilt_deg", "fallen", "mouth_fraction",
        ])
        for i, t in enumerate(times):
            writer.writerow([t, t + dt, *requested[i], *limited[i], *tracked[i],
                             *position[i], *rpy[i], tilt[i], int(fallen[i]), mouth[i]])

    def speed_summary(speed):
        peak_by_joint = np.max(np.where(np.isfinite(speed), np.abs(speed), 0.), axis=0)
        joint = int(peak_by_joint.argmax())
        return {
            "peak_rad_s": float(peak_by_joint[joint]),
            "peak_joint": names[joint],
            "peak_by_joint_rad_s": dict(zip(names, peak_by_joint.tolist(), strict=True)),
            "substeps_over_10": int((np.abs(speed).max(axis=1) > SPEED_REVIEW).sum()),
            "substeps_over_11": int((np.abs(speed).max(axis=1) > SPEED_STOP).sum()),
        }

    valid = playing & np.isfinite(tracked).all(axis=1)
    errors = tracked[valid] - limited[valid]
    rmse = dict(zip(TRACKED_AXES, np.sqrt((errors**2).mean(axis=0)).tolist(), strict=True)) if len(errors) else None
    active_substeps = times.repeat(raw.cfg.decimation) >= 0
    result = {
        "status": "stopped" if stop else "completed", "stop": stop,
        "stop_at_s": float(times[-1] + dt) if stop else None,
        "sound": sound.name if sound else None, "audio_start_s": 0., "audio_duration_s": audio_s,
        "actor_command_max_abs_error": float(np.max(np.abs(actor_commands - expected_commands))),
        "motion_last_keyframe_s": motion_end, "metadata_duration_s": emotion.metadata_duration,
        "head_roll_ignored_peak_rad": emotion.head_roll_peak,
        "clipped_ticks": dict(zip(TRACKED_AXES,
                                  np.count_nonzero(requested != limited, axis=0).tolist(), strict=True)),
        "tracking_rmse": rmse,
        "rotor_speed": speed_summary(rotor_qdot),
        "output_speed": speed_summary(output_qdot),
        "motion_rotor_speed": speed_summary(rotor_qdot[active_substeps]) if active_substeps.any() else None,
        "motion_output_speed": speed_summary(output_qdot[active_substeps]) if active_substeps.any() else None,
        "peak_body_tilt_deg": float(np.nanmax(tilt)),
        "min_body_height_m": float(np.nanmin(position[:, 2])),
        "max_body_height_m": float(np.nanmax(position[:, 2])),
        "pitch_range_deg": np.degrees([np.nanmin(rpy[:, 1]), np.nanmax(rpy[:, 1])]).tolist(),
        "roll_range_deg": np.degrees([np.nanmin(rpy[:, 0]), np.nanmax(rpy[:, 0])]).tolist(),
        "fell": bool(fallen.any()),
        "first_fall_s": float(times[fallen][0] + dt) if fallen.any() else None,
    }
    if video_q:
        destination = stem.with_suffix(".mp4")
        encode_video(raw, video_q, video_qd, sound, destination)
        result["video"] = destination.name
    return result


def run_clips(clips, output, device, seed, *, checkpoint=None, sound_variant=1, render_video=True):
    playable = [clip for clip in clips if not clip.unsupported]
    for clip in playable:
        if not clip.sounds and not render_video:
            continue
        if not 1 <= sound_variant <= len(clip.sounds):
            raise ValueError(f"{clip.name} has {len(clip.sounds)} audio variants")
        if not clip.sounds[sound_variant - 1].is_file():
            raise ValueError(f"{clip.name}: missing WAV")
    if playable and render_video and not shutil.which("ffmpeg"):
        raise ValueError("ffmpeg is required to save synced video")
    baseline = json.loads((PROJECT / "baseline.json").read_text())["velstand"]
    baseline_path = (PROJECT / baseline["checkpoint"]).resolve()
    checkpoint = baseline_path if checkpoint is None else checkpoint.resolve()
    if not checkpoint.is_file():
        raise ValueError(f"VelStand checkpoint does not exist: {checkpoint}")
    digest = sha256(checkpoint.read_bytes()).hexdigest()
    if checkpoint == baseline_path and digest != baseline["sha256"]:
        raise ValueError("VelStand checkpoint hash differs from baseline.json")
    manifest_path = checkpoint.parent / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    if manifest.get("task_id", "UniRex-VelStand-v7") != "UniRex-VelStand-v7":
        raise ValueError(f"Expected VelStand checkpoint, got {manifest['task_id']}")
    snapshot = checkpoint.parent / "params/unirex_model"
    model_dir = snapshot if snapshot.is_dir() else Path(__file__).parent / "robot/unirex"

    output.mkdir(parents=True, exist_ok=False)
    summary = {
        "checkpoint": str(checkpoint.relative_to(PROJECT) if checkpoint.is_relative_to(PROJECT) else checkpoint),
        "checkpoint_sha256": digest, "model_dir": str(model_dir), "seed": seed,
        "speed_review_rad_s": SPEED_REVIEW, "rotor_stop_rad_s": SPEED_STOP,
        "clips": {clip.name: {"status": "blocked", "unsupported_at_s": clip.unsupported}
                  for clip in clips if clip.unsupported},
    }
    report = output / "summary.json"
    dump_json(report, summary)
    for clip in clips:
        if clip.unsupported:
            print(f"{clip.name}: blocked {clip.unsupported}", flush=True)
    if not playable:
        return summary

    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ["UNIREX_MODEL_DIR"] = str(model_dir)
    import torch
    from mjlab.envs import ManagerBasedRlEnv
    from mjlab.rl import RslRlVecEnvWrapper
    from mjlab.tasks.registry import load_env_cfg, load_rl_cfg, load_runner_cls
    from unirex_rl.robot.unirex_s288 import MODEL_DIR
    from unirex_rl.tasks import TASKS
    from unirex_rl.tasks.biased_backlash import set_biased_backlash

    if MODEL_DIR != model_dir:
        raise ValueError("Robot configuration was already loaded from a different model directory")

    task = TASKS["velstand"]
    agent = load_rl_cfg(task)
    agent.algorithm.bc_cfg = None
    for clip in playable:
        print(f"{clip.name}: replaying", flush=True)
        torch.manual_seed(seed)
        cfg = load_env_cfg(task, play=True)
        if manifest.get("biased_backlash_offset_deg"):
            set_biased_backlash(cfg, True)
        configure_replay(cfg, seed)
        raw = ManagerBasedRlEnv(cfg, device=device)
        try:
            env = RslRlVecEnvWrapper(raw, clip_actions=agent.clip_actions)
            if env.get_observations()["actor"].shape[-1] != 63 or env.num_actions != 14:
                raise RuntimeError("Expected the frozen 63-observation / 14-action VelStand policy")
            runner = load_runner_cls(task)(env, asdict(agent), None, device=device)
            runner.load(str(checkpoint), load_cfg={"actor": True}, map_location=device)
            policy = runner.get_inference_policy(device=device)
            summary.update(policy_dt_s=raw.step_dt, physics_dt_s=raw.physics_dt,
                           nominal_body_height_m=cfg.rewards["body_pose_tracking"].params["nominal_height"])
            sound = clip.sounds[sound_variant - 1] if clip.sounds else None
            result = replay(env, policy, clip, sound, output, seed, render_video=render_video)
        finally:
            raw.close()
        summary["clips"][clip.name] = result
        dump_json(report, summary)
        print(f"{clip.name}: {result['status']}, peak rotor {result['rotor_speed']['peak_rad_s']:.2f} rad/s",
              flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Emotion names in playback order. Default runs the full library.")
    parser.add_argument("--dataset", type=Path, default=PROJECT / "assets/microduck-emotions")
    parser.add_argument("--output", type=Path, required=True, help="New directory for MP4, NPZ, CSV and summary")
    parser.add_argument("--checkpoint", type=Path, help="VelStand PT checkpoint. Default uses baseline.json.")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--sound-variant", type=int, default=1, help="1-based index in metadata sounds")
    parser.add_argument("--no-video", action="store_true", help="Save logs and summary only")
    args = parser.parse_args()
    rows = [json.loads(line) for line in (args.dataset / "metadata.jsonl").read_text().splitlines()]
    library = {row["name"]: Emotion.load(args.dataset, row) for row in rows}
    selection = args.names or sorted(library, key=lambda name: PRIORITY.index(name) if name in PRIORITY else len(PRIORITY))
    if set(selection) - library.keys() or len(selection) != len(set(selection)):
        parser.error(f"Select unique emotion names from {', '.join(library)}")
    try:
        run_clips([library[name] for name in selection], args.output, args.device, args.seed,
                  checkpoint=args.checkpoint, sound_variant=args.sound_variant, render_video=not args.no_video)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
