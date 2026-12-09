from __future__ import annotations
from typing import Any, Dict, List


def adapt_for_binary_defect_classifier(sample: Dict[str, Any]) -> Dict[str, Any]:
    """
    vision_inspection 샘플을
    binary classifier 입력 형식으로 바꾸는 예시
    """
    step = sample["step"]
    objects = sample.get("objects", [])

    label = 0
    if objects and objects[0].get("is_defective") is True:
        label = 1

    return {
        "task_type": sample["task_type"],
        "image_paths": step["observation"]["image_paths"],
        "label": label,
        "metadata": {
            "sample_id": sample["sample_id"],
            "lighting": [
                {
                    "name": l["name"],
                    "type": l["light_type"],
                    "intensity": l.get("intensity"),
                }
                for l in sample.get("lights", [])
            ],
            "ambient_light_lux": (
                sample.get("environment", {}) or {}
            ).get("ambient_light_lux"),
        },
    }


def adapt_for_il_policy(sample: Dict[str, Any]) -> Dict[str, Any]:
    """
    pick_and_place 샘플을
    imitation learning용 (obs, action)으로 변환
    """
    step = sample["step"]
    obs = step["observation"]
    act = step["action"]

    return {
        "obs": {
            "image_paths": obs.get("image_paths", []),
            "joint_positions": obs.get("joint_positions"),
            "ee_pose": obs.get("ee_pose"),
            "object_pose_3d": obs.get("object_pose_3d"),
            "gripper_open_ratio": obs.get("gripper_open_ratio"),
        },
        "action": {
            "action_type": act.get("action_type"),
            "joint_position_cmd": act.get("joint_position_cmd"),
            "ee_pose_cmd": act.get("ee_pose_cmd"),
            "gripper_cmd": act.get("gripper_cmd"),
        },
        "meta": {
            "policy_source": act.get("policy_source"),
            "sample_id": sample["sample_id"],
            "episode_id": sample["episode_id"],
        },
    }


def adapt_for_rl_transition(sample: Dict[str, Any]) -> Dict[str, Any]:
    """
    RL transition 예시
    단일 step만 담았으므로 next_obs는 비워 둠
    """
    step = sample["step"]
    obs = step["observation"]
    act = step["action"]
    out = step["outcome"]

    return {
        "obs": {
            "joint_positions": obs.get("joint_positions"),
            "ee_pose": obs.get("ee_pose"),
            "object_pose_3d": obs.get("object_pose_3d"),
        },
        "action": {
            "action_type": act.get("action_type"),
            "joint_position_cmd": act.get("joint_position_cmd"),
            "ee_pose_cmd": act.get("ee_pose_cmd"),
            "gripper_cmd": act.get("gripper_cmd"),
        },
        "reward": out.get("reward", 0.0),
        "done": out.get("result") == "success",
        "info": out.get("metrics", {}),
    }