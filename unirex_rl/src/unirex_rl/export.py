"""Export a normalized UniRex ONNX deployment bundle."""

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from tensordict import TensorDict
from mjlab.rl.exporter_utils import attach_metadata_to_onnx

from .robot.unirex_s288 import load_hardware_mapping, load_profile
from .tasks import TASKS


def export_policy(runner, task, checkpoint, output, model_dir, calibration=None):
    output = Path(output or checkpoint.parent / f"{task}_bundle").resolve()
    output.mkdir(parents=True, exist_ok=False)
    env = runner.env.unwrapped
    robot = env.scene["robot"]
    action = env.action_manager.get_term("joint_pos")
    order = list(action.target_names)
    profile = load_profile()
    shift = json.loads((model_dir / "deployment_coordinates.json").read_text())
    home = {name: profile["joints"][name]["home_rad"] for name in order}
    limits = {name: [bound + shift.get(name, 0.) for bound in profile["joints"][name]["range_rad"]]
              for name in order}
    tail = profile["tail_swing"]
    contract = {"version": "unirex_tail_phase_v1", "actor_width": 63,
                "joint_names": list(robot.joint_names), "policy_dt_s": env.step_dt,
                **{name: tail[name] for name in ("frequency_hz", "amplitude_rad",
                         "position_std_rad", "velocity_std_rad_s", "reward_weight")}}
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    config = {
        "schema_version": 1, "robot": "unirex_s288", "joint_order": order,
        "joint_to_motor_id": load_hardware_mapping(),
        "home_rad": {name: value + shift.get(name, 0.) for name, value in home.items()},
        "joint_limits_rad": limits, "observation_size": 63,
        "observation_names": ",".join(env.observation_manager.active_terms["actor"]),
        "policy_dt_s": env.step_dt, "action_scale": 1., "position_source": "rotor",
        "tail_frequency_hz": contract["frequency_hz"], "tail_contract": contract,
        "model_profile_sha256": digest(model_dir / "joint_profile.json"),
        "tail_coupling": profile["tail_coupling"], "deployment_coordinate_shift_rad": shift,
        "training_home_rad": home,
        "actuator": {"model": "m6", "training_model": "M6 + U1",
                     "kp_sdk": 15 / 1280000, "kd_sdk": 0., "gear_ratio": 288.35,
                     "effort_limit_nm": .6, "training_effort_limit_nm": .572,
                     "fit_sha256": digest(model_dir / "actuator_params.json")},
    }
    observation_contract = "unirex_tail_phase_63d_v1"
    if task == "velocity_outpos":
        observation_contract = "unirex_outpos_tail_phase_63d_v2"
        config.update(observation_contract=observation_contract,
                      policy_position_source="outpos", policy_velocity_source="outpos_difference",
                      policy_velocity_delay_steps=1)
    config_path = output / "robot_config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n")

    policy = runner.get_inference_policy(device=env.device)
    samples = torch.randn(16, 63, device=env.device) * .1
    samples[:, 3:6] = torch.tensor([0., 0., -1.], device=env.device)
    phase = torch.linspace(0., 2 * torch.pi, 16, device=env.device)
    samples[:, -2:] = torch.stack((phase.sin(), phase.cos()), dim=-1)
    previous_precision = torch.backends.cuda.matmul.fp32_precision
    torch.backends.cuda.matmul.fp32_precision = "ieee"
    try:
        with torch.inference_mode():
            expected = policy(TensorDict({"actor": samples}, batch_size=[16])).cpu().numpy()
    finally:
        torch.backends.cuda.matmul.fp32_precision = previous_precision
    runner.export_policy_to_onnx(str(output))
    policy_path = output / "policy.onnx"
    metadata = {"unirex_observation_contract": observation_contract,
                "unirex_tail_contract": json.dumps(contract), "action_scale": "1.0",
                "joint_names": ",".join(order),
                "unirex_config_sha256": digest(config_path), "unirex_policy_task": TASKS[task]}
    attach_metadata_to_onnx(str(policy_path), metadata)
    session = ort.InferenceSession(str(policy_path), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    actual = np.concatenate([session.run(None, {input_name: row[None]})[0]
                             for row in samples.cpu().numpy()])
    np.testing.assert_allclose(actual, expected, atol=2e-4, rtol=2e-4)

    manifest = {
        "robot": "unirex_s288", "contract": observation_contract,
        "checkpoint": checkpoint.name, "checkpoint_sha256": digest(checkpoint),
        "policy_file": policy_path.name, "onnx_sha256": digest(policy_path),
        "config_file": config_path.name, "config_sha256": digest(config_path),
        "policy_task": TASKS[task], "normalization": "embedded",
        "torch_onnx_max_abs_error": float(np.max(np.abs(actual - expected))),
    }
    if calibration:
        calibration_doc = json.loads(calibration.read_text())
        if (calibration_doc["robot"] != "unirex_s288"
                or {item["joint_name"]: item["motor_id"] for item in calibration_doc["joints"]}
                != config["joint_to_motor_id"]):
            raise ValueError("Calibration does not match the UniRex motor mapping")
        if task == "velocity_outpos":
            for item in calibration_doc["joints"]:
                if not np.isfinite(item.get("outpos_home_rad", np.nan)):
                    raise ValueError(f"Missing OutPos q=0 calibration for {item['joint_name']}")
        calibration_path = output / "calibration.json"
        calibration_path.write_bytes(calibration.read_bytes())
        manifest.update(calibration_file=calibration_path.name, calibration_sha256=digest(calibration_path))
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {output}")
