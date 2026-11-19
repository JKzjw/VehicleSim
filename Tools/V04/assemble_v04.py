import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V04_Pickup"
MESH_PATH = f"{BASE_PATH}/Meshes"
TEST_PATH = "/Game/VehicleSim/Tests/V04"
LEVEL_PATH = f"{TEST_PATH}/L_V04_ImportCheck"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "unreal_assembly.json",
)
SOURCE_REPORT = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\02_车辆资产\V04_皮卡\06_交接资料\Unreal部件导出.json"
PART_NAMES = (
    "V04_Body",
    "V04_Door_FL",
    "V04_Door_FR",
    "V04_Door_RL",
    "V04_Door_RR",
    "V04_Hood",
    "V04_Trunk",
    "V04_Wheel_FL",
    "V04_Wheel_FR",
    "V04_Wheel_RL",
    "V04_Wheel_RR",
    "V04_SteeringWheel",
)

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if level_subsystem is None or actor_subsystem is None:
    raise RuntimeError("Editor level/actor subsystems are unavailable")

if not editor_asset.does_directory_exist(TEST_PATH):
    editor_asset.make_directory(TEST_PATH)

level_subsystem.new_level(LEVEL_PATH)

with open(SOURCE_REPORT, "r", encoding="utf-8") as handle:
    source_report = json.load(handle)

actors = {}
for part_name in PART_NAMES:
    mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_{part_name}")
    location_cm = source_report["parts"][part_name]["unrealActorLocationCm"]
    actor = actor_subsystem.spawn_actor_from_object(
        mesh,
        unreal.Vector(
            float(location_cm[0]),
            float(location_cm[1]),
            float(location_cm[2]),
        ),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    actor.modify()
    actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actor_location = unreal.Vector(
        float(location_cm[0]),
        float(location_cm[1]),
        float(location_cm[2]),
    )
    actor.set_actor_transform(
        unreal.Transform(
            location=actor_location,
            rotation=unreal.Rotator(0.0, 0.0, 0.0),
            scale=unreal.Vector(1.0, 1.0, 1.0),
        ),
        False,
        True,
    )
    actor.modify()
    actor.set_actor_label(f"V04_ImportCheck_{part_name}")
    actors[part_name] = actor

level_subsystem.save_current_level()

minimum = unreal.Vector(1e12, 1e12, 1e12)
maximum = unreal.Vector(-1e12, -1e12, -1e12)
actor_bounds = {}
for part_name, actor in actors.items():
    origin, extent = actor.get_actor_bounds(False)
    actor_bounds[part_name] = {
        "actorLocation": [
            round(float(actor.get_actor_location().x), 3),
            round(float(actor.get_actor_location().y), 3),
            round(float(actor.get_actor_location().z), 3),
        ],
        "origin": [round(float(origin.x), 3), round(float(origin.y), 3), round(float(origin.z), 3)],
        "extent": [round(float(extent.x), 3), round(float(extent.y), 3), round(float(extent.z), 3)],
    }
    minimum.x = min(minimum.x, origin.x - extent.x)
    minimum.y = min(minimum.y, origin.y - extent.y)
    minimum.z = min(minimum.z, origin.z - extent.z)
    maximum.x = max(maximum.x, origin.x + extent.x)
    maximum.y = max(maximum.y, origin.y + extent.y)
    maximum.z = max(maximum.z, origin.z + extent.z)

report = {
    "levelPath": LEVEL_PATH,
    "actors": {name: actor.get_name() for name, actor in actors.items()},
    "actorBounds": actor_bounds,
    "assemblyMin": [
        round(float(minimum.x), 3),
        round(float(minimum.y), 3),
        round(float(minimum.z), 3),
    ],
    "assemblyMax": [
        round(float(maximum.x), 3),
        round(float(maximum.y), 3),
        round(float(maximum.z), 3),
    ],
    "assemblyDimensions": [
        round(float(maximum.x - minimum.x), 3),
        round(float(maximum.y - minimum.y), 3),
        round(float(maximum.z - minimum.z), 3),
    ],
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V04_UNREAL_ASSEMBLY_OK=" + REPORT_PATH)
