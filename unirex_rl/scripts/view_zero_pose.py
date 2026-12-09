#!/usr/bin/env python3
"""Preview the board q=0 geometry, the MuJoCo zero, or Walking HOME."""

import argparse
import json
import math
from pathlib import Path
import time

import mujoco
import numpy as np

from unirex_rl.robot.unirex_s288 import MODEL_DIR, get_spec, load_profile


POSES = ("board-zero", "sim-zero", "home")
VIEWS = {"Front": (180, -3), "Side": (90, -3), "Three-quarter": (140, -15)}


def build_model(candidate_path=None):
    spec = get_spec()
    if candidate_path is not None:
        candidate = json.loads(candidate_path.read_text())
        model = spec.compile()
        qpos = model.key("home").qpos.copy()
        root = int(model.joint("trunk_base_freejoint").qposadr[0])
        qpos[root:root + 3] = candidate["base_position_m"]
        qpos[root + 3:root + 7] = candidate["base_quaternion_wxyz"]
        for name, angle in candidate["joint_home_rad"].items():
            joint = model.joint(name)
            if not model.jnt_limited[joint.id] or not joint.range[0] <= angle <= joint.range[1]:
                raise ValueError(f"Candidate HOME outside joint range: {name}")
            qpos[int(joint.qposadr[0])] = angle
        spec.add_key(name="candidate", qpos=qpos)
    spec.worldbody.add_geom(
        name="preview_floor", type=mujoco.mjtGeom.mjGEOM_PLANE,
        size=[1, 1, .05], rgba=[.22, .25, .30, 1], contype=0, conaffinity=0,
    )
    spec.worldbody.add_light(pos=[.5, .5, .8], dir=[-.5, -.5, -.8],
                             diffuse=[.75, .75, .75])
    spec.visual.global_.offwidth = 720
    spec.visual.global_.offheight = 540
    return spec.compile()


def set_pose(model, data, pose, active, shift):
    mujoco.mj_resetData(model, data)
    if pose in ("home", "candidate"):
        mujoco.mj_resetDataKeyframe(model, data, model.key(pose).id)
        if pose == "candidate":
            mujoco.mj_forward(model, data)
            return
    else:
        # Use a level trunk as the visual reference for both zero poses.
        trunk = model.joint("trunk_base_freejoint").qposadr[0]
        data.qpos[trunk + 3:trunk + 7] = [1, 0, 0, 0]
        if pose == "board-zero":
            # Export uses q_board = q_sim + shift.
            for name in active:
                data.joint(name).qpos[0] = -shift.get(name, 0.0)
    mujoco.mj_forward(model, data)

    # Move the whole robot vertically so the lowest sole sits on the preview plane.
    lowest = []
    for side in ("left", "right"):
        geom = model.geom(f"{side}_foot_collision")
        mesh = model.mesh(int(geom.dataid[0]))
        start, count = int(mesh.vertadr[0]), int(mesh.vertnum[0])
        rotation_z = data.geom_xmat[geom.id].reshape(3, 3)[2]
        lowest.append((model.mesh_vert[start:start + count] @ rotation_z).min()
                      + data.geom_xpos[geom.id, 2])
    trunk = model.joint("trunk_base_freejoint").qposadr[0]
    data.qpos[trunk + 2] += .0002 - min(lowest)
    mujoco.mj_forward(model, data)


def print_pose(data, pose, active, shift):
    print(f"\n{pose:>24} {'MuJoCo (deg)':>14} {'Board (deg)':>14}", flush=True)
    for name in active:
        angle = data.joint(name).qpos[0]
        print(f"{name:>24} {math.degrees(angle):14.3f} {math.degrees(angle + shift.get(name, 0.0)):14.3f}")
    print(flush=True)


def draw_com(scene, model, data, midpoint):
    com = data.subtree_com[model.body("trunk_base").id]
    markers = (
        (com, .006, [.12, .9, 1., 1.]),
        ([*com[:2], .009], .003, [.12, .9, 1., 1.]),
        ([*midpoint, .003], .004, [1., .63, .12, 1.]),
    )
    for position, radius, color in markers:
        if scene.ngeom >= scene.maxgeom:
            break
        mujoco.mjv_initGeom(scene.geoms[scene.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE,
                            np.full(3, radius), np.asarray(position), np.eye(3).ravel(),
                            np.asarray(color, dtype=np.float32))
        scene.ngeom += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose", choices=(*POSES, "candidate"), default="board-zero")
    parser.add_argument("--candidate", type=Path, help="Load an independent candidate HOME JSON")
    parser.add_argument("--show-com", action="store_true",
                        help="Mark the candidate's measured COM projection and sole midpoint")
    parser.add_argument("--png", type=Path, help="Render a PNG with front, side and oblique views")
    args = parser.parse_args()
    if args.pose == "candidate" and args.candidate is None:
        parser.error("--pose candidate requires --candidate")
    midpoint = None
    if args.show_com:
        if args.candidate is None:
            parser.error("--show-com requires --candidate")
        midpoint = json.loads(args.candidate.read_text()).get("com_balance", {}).get("sole_midpoint_xy_m")
        if midpoint is None:
            parser.error("--show-com requires a sole midpoint in the candidate JSON")
        print("Cyan: whole-robot COM and floor projection. Amber: midpoint of the sole centroids.", flush=True)
    poses = (*POSES, "candidate") if args.candidate is not None else POSES
    active = [name for name, joint in load_profile()["joints"].items()
              if joint.get("enabled", True)]
    shift = json.loads((MODEL_DIR / "deployment_coordinates.json").read_text())
    model = build_model(args.candidate)
    data = mujoco.MjData(model)
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [0.0, 0.0, .14]
    camera.distance = .54
    camera.azimuth, camera.elevation = VIEWS["Three-quarter"]

    set_pose(model, data, args.pose, active, shift)
    print_pose(data, args.pose, active, shift)
    if args.png:
        import matplotlib.pyplot as plt

        option = mujoco.MjvOption()
        option.geomgroup[3] = 0
        with mujoco.Renderer(model, height=540, width=720) as renderer:
            fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), layout="constrained")
            for ax, (name, angles) in zip(axes, VIEWS.items(), strict=True):
                camera.azimuth, camera.elevation = angles
                renderer.update_scene(data, camera, scene_option=option)
                if args.pose == "candidate" and midpoint is not None:
                    draw_com(renderer.scene, model, data, midpoint)
                ax.imshow(renderer.render())
                ax.set_title(name)
                ax.axis("off")
            title = {"board-zero": "UniRex board calibration q = 0",
                     "sim-zero": "UniRex MuJoCo q = 0",
                     "home": "UniRex Walking HOME",
                     "candidate": "UniRex candidate HOME"}
            fig.suptitle(title[args.pose])
            fig.savefig(args.png, dpi=160)
            plt.close(fig)
        return

    from mujoco import viewer

    selected = args.pose

    def select_pose(key):
        nonlocal selected
        if ord("1") <= key < ord("1") + len(poses):
            selected = poses[key - ord("1")]

    print("1: board q=0   2: MuJoCo q=0   3: Walking HOME"
          + ("   4: Candidate HOME" if args.candidate else ""), flush=True)
    with viewer.launch_passive(model, data, key_callback=select_pose) as window:
        with window.lock():
            window.cam.lookat[:] = camera.lookat
            window.cam.distance = camera.distance
            window.cam.azimuth = camera.azimuth
            window.cam.elevation = camera.elevation
            window.opt.geomgroup[3] = 0
            if args.pose == "candidate" and midpoint is not None:
                draw_com(window.user_scn, model, data, midpoint)
        shown = args.pose
        while window.is_running():
            requested = selected
            if requested != shown:
                with window.lock():
                    set_pose(model, data, requested, active, shift)
                    if midpoint is not None:
                        window.user_scn.ngeom = 0
                        if requested == "candidate":
                            draw_com(window.user_scn, model, data, midpoint)
                print_pose(data, requested, active, shift)
                shown = requested
            window.sync()
            time.sleep(.02)


if __name__ == "__main__":
    main()
