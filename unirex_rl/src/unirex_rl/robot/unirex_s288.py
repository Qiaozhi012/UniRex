"""UniRex-specific initial state and limits, editable in joint_profile.json."""

import json
import math
import os
from pathlib import Path

import mujoco

MODEL_DIR = Path(os.environ.get(
    "UNIREX_MODEL_DIR", str(Path(__file__).parent / "unirex")
)).resolve()
PROFILE_PATH = MODEL_DIR / "joint_profile.json"


def load_hardware_mapping():
    """Return named motor IDs without assuming an encoder sign or zero offset."""
    mapping = json.loads((MODEL_DIR / "hardware_mapping.json").read_text())["joint_to_motor_id"]
    active = {name for name, joint in load_profile()["joints"].items()
              if joint.get("enabled", True)}
    if set(mapping) != active:
        raise ValueError("UniRex hardware mapping must cover exactly the active joints")
    ids = list(mapping.values())
    if any(type(motor_id) is not int or motor_id < 0 for motor_id in ids):
        raise ValueError("UniRex motor IDs must be nonnegative integers")
    if len(ids) != len(set(ids)):
        raise ValueError("UniRex hardware mapping contains duplicate motor IDs")
    return mapping


def load_profile():
    profile = json.loads(PROFILE_PATH.read_text())
    rotation = profile.get("base_quaternion_wxyz", [1, 0, 0, 0])
    if (len(rotation) != 4 or not all(math.isfinite(x) for x in rotation)
            or abs(sum(x*x for x in rotation) - 1) > 1e-6):
        raise ValueError("UniRex base quaternion must be finite and normalized")
    for name, values in profile["joints"].items():
        lower, upper = values["range_rad"]
        home = values["home_rad"]
        if not all(math.isfinite(v) for v in (lower, upper, home)):
            raise ValueError(f"Non-finite UniRex joint settings: {name}")
        if not lower < upper or not lower <= home <= upper:
            raise ValueError(f"UniRex home outside joint range: {name}")
        # Keep the imported URDF range as provenance. Explicit user-specified
        # travel may replace that provisional export range for a joint.
        allowed_lower, allowed_upper = values.get(
            "limit_override_rad", values["source_range_rad"]
        )
        if (not all(math.isfinite(v) for v in (allowed_lower, allowed_upper))
                or not allowed_lower < allowed_upper):
            raise ValueError(f"Invalid UniRex allowed joint range: {name}")
        if lower < allowed_lower or upper > allowed_upper:
            raise ValueError(f"UniRex training range exceeds source/override range: {name}")
    return profile


def get_spec():
    profile = load_profile()
    source = MODEL_DIR / "robot_unirex_s288_full.xml"
    if not source.is_file():
        source = MODEL_DIR / "robot_unirex_s288.xml"
    spec = mujoco.MjSpec.from_file(str(source))
    hinges = {j.name: j for j in spec.joints
              if j.type == mujoco.mjtJoint.mjJNT_HINGE}
    active = {name: values for name, values in profile["joints"].items()
              if values.get("enabled", True)}
    for name, joint in list(hinges.items()):
        if name in profile["joints"] and not profile["joints"][name].get("enabled", True):
            if profile["joints"][name]["home_rad"] != 0:
                raise ValueError(f"Fixed UniRex joint must have zero HOME: {name}")
            spec.delete(joint)
            del hinges[name]
    coupled = profile.get("tail_coupling", {})
    backlash = {f"passive_{n}_backlash" for n in active} if profile.get("duck_backlash") else set()
    if hinges.keys() != active.keys() | coupled.keys() | backlash:
        raise ValueError("UniRex profile joints do not match the MJCF")
    for name, joint in hinges.items():
        if name in coupled or name in backlash:
            continue
        joint.limited = True
        joint.range = profile["joints"][name]["range_rad"]
    spec.body("trunk_base").pos = profile["base_position_m"]
    rotation = profile.get("base_quaternion_wxyz", [1, 0, 0, 0])
    spec.body("trunk_base").quat = rotation
    # EntityCfg builds the runtime keyframe from the same profile. Keep the
    # standalone MJCF home key synchronized when loading it through this API.
    key = spec.key("home")
    key.qpos = [*profile["base_position_m"], *rotation,
                *(0.0 if name in backlash else coupled[name] * active["tail_yaw"]["home_rad"] if name in coupled
                  else active[name]["home_rad"] for name in hinges)]
    return spec


def get_home_frame():
    # Import lazily: mjlab discovers task packages during its own import.
    from mjlab.entity import EntityCfg

    profile = load_profile()
    joint_pos = {name: values["home_rad"] for name, values in profile["joints"].items()
                 if values.get("enabled", True)}
    for name, ratio in profile.get("tail_coupling", {}).items():
        joint_pos[name] = ratio * joint_pos["tail_yaw"]
    return EntityCfg.InitialStateCfg(
        pos=tuple(profile["base_position_m"]),
        rot=tuple(profile.get("base_quaternion_wxyz", [1, 0, 0, 0])),
        joint_pos=joint_pos,
        joint_vel={".*": 0.0},
    )


SUPPORT_BODIES = (
    "trunk_base", "battery_npf550", "neck_pitch", "head_pitch", "head_roll",
    "link_mouth_pitch", "tail_segment_3_link", "tail_segment_4_link",
    "link_left_hip_roll", "link_right_hip_roll", "link_left_hip_pitch",
    "link_right_hip_pitch", "link_left_knee", "link_right_knee",
)
def get_unirex_standup_spec():
    """Give the CAD support surfaces terrain contact during recovery."""
    spec = get_spec()
    collision = load_profile().get("recovery_collision")
    for side in ("left", "right"):
        spec.geom(f"{side}_foot_collision").contype = 1 if collision else 2
    if collision:
        trunk = spec.body("trunk_base")
        for name, filename in collision["trunk_meshes"].items():
            spec.add_mesh(name=name, file=filename, maxhullvert=64)
            trunk.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_MESH,
                           meshname=name, group=3, contype=1, conaffinity=1)
        for first, second in collision.get("assembly_excludes", ()):
            spec.add_exclude(bodyname1=first, bodyname2=second)
    for name in SUPPORT_BODIES:
        if collision and name in ("trunk_base", "battery_npf550"):
            continue
        body = spec.body(name)
        if body is None:
            continue
        for geom in list(body.geoms):
            if not geom.meshname or geom.contype or geom.conaffinity:
                continue
            # The textured mesh is for display. Build contacts from the source STL.
            mesh = spec.mesh(geom.meshname.removesuffix("_paint"))
            collision_name = (f"recovery_{geom.name.removesuffix('_visual')}_collision"
                              if collision else f"recovery_{geom.name}")
            spec.add_mesh(name=collision_name, file=mesh.file, scale=mesh.scale,
                          maxhullvert=48)
            body.add_geom(name=collision_name, type=mujoco.mjtGeom.mjGEOM_MESH,
                          meshname=collision_name, pos=geom.pos, quat=geom.quat,
                          group=3, contype=1 if collision else 0, conaffinity=1, condim=3,
                          friction=[0.8, 0.005, 0.0001])
    return spec




def get_unirex_sitstand_spec():
    spec = get_unirex_standup_spec()
    for side in ("left", "right"):
        spec.joint(f"{side}_hip_pitch").range = (-math.radians(160), math.radians(160))
    return spec


def get_unirex_ground_pick_spec():
    spec = get_unirex_standup_spec()
    spec.body("link_mouth_pitch").add_site(
        name="mouth_tip", pos=load_profile().get("mouth_tip_local_m", (0.0482, 0.0722, -0.0265)),
        quat=(math.sqrt(0.5), 0., 0., math.sqrt(0.5)), size=(0.003, 0., 0.), group=3,
    )
    for foot in ("left_foot", "right_foot"):
        spec.site(foot).quat = (math.sqrt(0.5), -math.sqrt(0.5), 0., 0.)
    return spec
