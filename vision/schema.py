from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Literal, Optional, Union
from datetime import datetime
import json
import uuid


TaskType = Literal[
    "vision_inspection",
    "pick_and_place",
    "grasping",
    "imitation_learning",
    "reinforcement_learning",
    "tracking",
    "custom",
]

ResultType = Literal["success", "failure", "unknown"]
SplitType = Literal["train", "val", "test", "unassigned"]


def utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@dataclass
class Pose2D:
    x: float
    y: float
    theta: Optional[float] = None


@dataclass
class Pose3D:
    x: float
    y: float
    z: float
    roll: Optional[float] = None
    pitch: Optional[float] = None
    yaw: Optional[float] = None


@dataclass
class BoundingBox2D:
    x: float
    y: float
    width: float
    height: float
    label: Optional[str] = None
    confidence: Optional[float] = None


@dataclass
class CameraInfo:
    camera_id: str
    name: str
    mount_position: Literal["top", "side", "front", "rear", "custom"]
    resolution: List[int]  # [width, height]
    fps: Optional[float] = None
    intrinsics: Optional[Dict[str, Any]] = None
    extrinsics: Optional[Dict[str, Any]] = None


@dataclass
class LightInfo:
    light_id: str
    name: str
    light_type: Literal["led", "ambient", "ring", "bar", "spot", "custom"]
    position: Optional[str] = None
    intensity: Optional[float] = None
    color_temperature_kelvin: Optional[int] = None
    is_on: Optional[bool] = None


@dataclass
class RobotInfo:
    robot_id: str
    name: str
    robot_type: Literal["arm", "delta", "agv", "gantry", "custom"]
    dof: Optional[int] = None
    actuator_type: Optional[str] = None
    end_effector: Optional[str] = None
    payload_kg: Optional[float] = None
    controller: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class ObjectInfo:
    object_id: str
    category: str
    instance_name: Optional[str] = None
    material: Optional[str] = None
    dimensions_mm: Optional[List[float]] = None  # [w, h, d]
    mass_g: Optional[float] = None
    color: Optional[str] = None
    defect_type: Optional[str] = None
    defect_description: Optional[str] = None
    is_defective: Optional[bool] = None


@dataclass
class EnvironmentInfo:
    site_name: str
    workspace_name: Optional[str] = None
    temperature_c: Optional[float] = None
    humidity_percent: Optional[float] = None
    ambient_light_lux: Optional[float] = None
    surface_type: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class Observation:
    timestamp: str
    image_paths: List[str] = field(default_factory=list)
    depth_paths: List[str] = field(default_factory=list)
    pointcloud_paths: List[str] = field(default_factory=list)

    joint_positions: Optional[List[float]] = None
    joint_velocities: Optional[List[float]] = None
    joint_torques: Optional[List[float]] = None

    ee_pose: Optional[Pose3D] = None
    object_pose_2d: Optional[Pose2D] = None
    object_pose_3d: Optional[Pose3D] = None
    detections_2d: List[BoundingBox2D] = field(default_factory=list)

    force_sensor: Optional[Dict[str, float]] = None
    tactile_sensor: Optional[Dict[str, Any]] = None
    imu: Optional[Dict[str, float]] = None

    gripper_open_ratio: Optional[float] = None
    custom: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Action:
    timestamp: str
    action_type: Literal[
        "joint_position",
        "joint_velocity",
        "joint_torque",
        "ee_pose",
        "gripper",
        "discrete",
        "none",
        "custom",
    ]

    joint_position_cmd: Optional[List[float]] = None
    joint_velocity_cmd: Optional[List[float]] = None
    joint_torque_cmd: Optional[List[float]] = None
    ee_pose_cmd: Optional[Pose3D] = None
    gripper_cmd: Optional[float] = None
    discrete_cmd: Optional[str] = None

    policy_source: Optional[Literal["human", "ik", "il", "rl", "script", "custom"]] = None
    custom: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Outcome:
    timestamp: str
    result: ResultType = "unknown"
    reward: Optional[float] = None
    task_score: Optional[float] = None
    quality_score: Optional[float] = None
    defect_detected: Optional[bool] = None
    predicted_label: Optional[str] = None
    ground_truth_label: Optional[str] = None
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Annotation:
    annotator: str
    timestamp: str
    labels: Dict[str, Any] = field(default_factory=dict)
    comments: Optional[str] = None


@dataclass
class EpisodeStep:
    step_index: int
    observation: Observation
    action: Action
    outcome: Outcome


@dataclass
class PhysicalAISample:
    schema_version: str
    sample_id: str
    episode_id: str
    task_type: TaskType
    split: SplitType

    created_at: str
    dataset_name: str
    dataset_source: str

    robot: Optional[RobotInfo] = None
    cameras: List[CameraInfo] = field(default_factory=list)
    lights: List[LightInfo] = field(default_factory=list)
    environment: Optional[EnvironmentInfo] = None
    objects: List[ObjectInfo] = field(default_factory=list)

    step: Optional[EpisodeStep] = None
    annotations: List[Annotation] = field(default_factory=list)

    tags: List[str] = field(default_factory=list)
    custom: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


def save_sample(sample: PhysicalAISample, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(sample.to_json())


def load_sample(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)