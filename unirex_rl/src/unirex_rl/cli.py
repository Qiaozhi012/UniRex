"""Train, play, or export one of the baseline UniRex policies."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parents[2]
POSTURE_TASKS = ("sitstand", "ground_pick")
TASK_NAMES = ("velocity", "velocity_outpos", "standup", "velstand", "ball_kick", *POSTURE_TASKS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("train", "play", "export"))
    parser.add_argument("task", choices=TASK_NAMES)
    parser.add_argument("--checkpoint", type=Path, help="Checkpoint to resume, play, or export")
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--velocity-teacher", type=Path)
    parser.add_argument("--standup-teacher", type=Path)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--num-envs", type=int)
    parser.add_argument("--iterations", type=int)
    backlash = parser.add_mutually_exclusive_group()
    backlash.add_argument("--transmission-dr", action="store_true",
                          help="Randomize passive drivetrain travel during Rotor Walking or VelStand training")
    backlash.add_argument("--biased-backlash", action="store_true",
                          help="Shift the passive stops by 2 degrees for Rotor Walking or VelStand")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--viewer", choices=("native", "viser"), default="native")
    args = parser.parse_args()
    if args.transmission_dr and (args.command != "train" or args.task not in ("velocity", "velstand")):
        parser.error("--transmission-dr requires train velocity or train velstand")
    if args.biased_backlash and (args.command not in ("train", "play") or args.task not in ("velocity", "velstand")):
        parser.error("--biased-backlash requires train or play with velocity or velstand")
    baseline = json.loads((PROJECT / "baseline.json").read_text())
    checkpoint = args.checkpoint
    if args.command != "train":
        if checkpoint is None:
            if args.task not in baseline:
                parser.error(f"{args.task} requires --checkpoint")
            checkpoint = PROJECT / baseline[args.task]["checkpoint"]
        checkpoint = checkpoint.resolve()
    if checkpoint is not None and not checkpoint.is_file():
        parser.error(f"Checkpoint does not exist: {checkpoint}")
    recorded_run = {}
    if checkpoint is not None:
        run_manifest = checkpoint.resolve().parent / "manifest.json"
        if run_manifest.is_file():
            recorded_run = json.loads(run_manifest.read_text())
    if checkpoint is not None and args.task in ("velocity", "velocity_outpos"):
        recorded_task = recorded_run.get("task_id")
        expected_task = "UniRex-Velocity-OutPos" if args.task == "velocity_outpos" else "UniRex-Velocity"
        if recorded_task and recorded_task != expected_task:
            parser.error(f"Checkpoint comes from {recorded_task}; expected {expected_task}")
        rotor_baseline = PROJECT / baseline["velocity"]["checkpoint"]
        if args.task == "velocity_outpos" and checkpoint.resolve() == rotor_baseline.resolve():
            parser.error("The bundled Walking checkpoint uses Rotor observations")
    model_name = "unirex"
    if args.task in POSTURE_TASKS and checkpoint is not None:
        model_name = f"unirex_{args.task}"
    default_model = Path(__file__).parent / "robot" / model_name
    if args.command == "train":
        stamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d_%H%M%S_%f")
        run_name = args.task
        if args.transmission_dr:
            run_name += "_transmission_dr"
        elif args.biased_backlash:
            run_name += "_biased_backlash"
        output = (args.output or PROJECT / "runs" / f"{run_name}_{stamp}").resolve()
        snapshot = checkpoint.resolve().parent / "params/unirex_model" if checkpoint else None
        source = (args.model_dir or (snapshot if snapshot and snapshot.is_dir() else default_model)).resolve()
        output.mkdir(parents=True, exist_ok=False)
        model_dir = output / "params/unirex_model"
        shutil.copytree(source, model_dir, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        snapshot = checkpoint.parent / "params/unirex_model"
        model_dir = (args.model_dir or (snapshot if snapshot.is_dir() else default_model)).resolve()
    os.environ["UNIREX_MODEL_DIR"] = str(model_dir)

    from .tasks import TASKS
    from .tasks.biased_backlash import set_biased_backlash
    from mjlab.tasks.registry import load_env_cfg, load_rl_cfg

    def resolve_backlash(cfg):
        if args.biased_backlash:
            enabled = True
        elif args.transmission_dr or "transmission_dr" in recorded_run:
            enabled = False
        else:
            enabled = "biased_backlash_positive" in cfg.events or bool(
                recorded_run.get("biased_backlash_offset_deg")
            )
        return set_biased_backlash(cfg, enabled)

    task_id = TASKS[args.task]
    if args.command == "play":
        from mjlab.scripts.play import PlayConfig, run_play
        import mjlab.scripts.play as play

        def replay_agent(task):
            agent = load_rl_cfg(task)
            if task == TASKS["velstand"]:
                agent.algorithm.bc_cfg = None
            return agent

        play.load_rl_cfg = replay_agent
        def replay_env(task, play=False):
            cfg = load_env_cfg(task, play=play)
            resolve_backlash(cfg)
            return cfg

        play.load_env_cfg = replay_env
        run_play(task_id, PlayConfig(checkpoint_file=str(checkpoint), device=args.device,
                                     num_envs=args.num_envs or 1, viewer=args.viewer))
        return

    from dataclasses import asdict
    import torch
    from mjlab.envs import ManagerBasedRlEnv
    from mjlab.rl import RslRlVecEnvWrapper
    from mjlab.tasks.registry import load_runner_cls
    from mjlab.utils.torch import configure_torch_backends

    configure_torch_backends()
    training = args.command == "train"
    cfg = load_env_cfg(task_id, play=not training)
    cfg.scene.num_envs = args.num_envs or (cfg.scene.num_envs if training else 1)
    agent = load_rl_cfg(task_id)
    agent.max_iterations = args.iterations or agent.max_iterations
    torch.manual_seed(agent.seed)
    manifest = {"task_id": task_id, "num_envs": cfg.scene.num_envs,
                "iterations": agent.max_iterations, "seed": agent.seed}
    offsets = resolve_backlash(cfg)
    if args.transmission_dr:
        from .tasks.transmission_dr import add_transmission_dr

        manifest["transmission_dr"] = add_transmission_dr(cfg)
        agent.experiment_name += "_transmission_dr"
    if offsets:
        manifest["biased_backlash_offset_deg"] = offsets
        agent.experiment_name += "_biased_backlash"
    if training and checkpoint is not None:
        agent.resume = True
        manifest["resume_checkpoint"] = str(checkpoint.resolve())
    if args.task == "velstand":
        if training:
            from hashlib import sha256
            teachers = {}
            for name, requested in (("velocity", args.velocity_teacher), ("standup", args.standup_teacher)):
                original = (requested or PROJECT / baseline[name]["checkpoint"]).resolve()
                copied = output / "params" / f"{name}_teacher.pt"
                shutil.copy2(original, copied)
                teachers[name] = copied
            agent.algorithm.bc_cfg.update(checkpoint_path=str(teachers["standup"]),
                                          anchor_checkpoint_path=str(teachers["velocity"]))
            manifest["teachers"] = {name: {"path": str(path.relative_to(output)),
                                          "sha256": sha256(path.read_bytes()).hexdigest()}
                                    for name, path in teachers.items()}
        else:
            agent.algorithm.bc_cfg = None
    if training:
        from mjlab.utils.os import dump_yaml
        dump_yaml(output / "params/env.yaml", cfg)
        dump_yaml(output / "params/agent.yaml", agent)
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"Training output: {output}", flush=True)

    raw = ManagerBasedRlEnv(cfg, device=args.device)
    env = RslRlVecEnvWrapper(raw, clip_actions=agent.clip_actions)
    try:
        assert env.get_observations()["actor"].shape[-1] == 63
        assert raw.action_manager.total_action_dim == 14
        runner = load_runner_cls(task_id)(env, asdict(agent), str(output) if training else None,
                                          device=args.device)
        if training:
            if checkpoint is not None:
                print(f"Resuming from: {checkpoint.resolve()}", flush=True)
                runner.load(str(checkpoint), map_location=args.device)
                runner.current_learning_iteration += 1
            elif args.task == "velstand":
                runner.load(str(teachers["velocity"]), map_location=args.device)
                raw.common_step_counter = runner.current_learning_iteration = 0
            runner.learn(num_learning_iterations=agent.max_iterations, init_at_random_ep_len=True)
        else:
            from .export import export_policy
            runner.load(str(checkpoint), load_cfg={"actor": True}, map_location=args.device)
            export_policy(runner, args.task, checkpoint, args.output, model_dir, args.calibration)
    finally:
        env.close()


if __name__ == "__main__":
    main()
