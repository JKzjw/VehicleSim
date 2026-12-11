import json
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S02_DIR = PROJECT / "03_场景资产" / "S02_城市道路"
REPORT = S02_DIR / "07_交接资料" / "S02_UE最终交付检查.json"
LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad"
MESH_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad/Meshes/SM_S02_CityRoad"
COLLISION_PATH = "/Game/VehicleSim/Art/Scenes/S02_CityRoad/Collision/SM_S02_Collision"

asset_library = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)

if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to reload {LEVEL_PATH}")

actors = list(actor_subsystem.get_all_level_actors())
labels = sorted(actor.get_actor_label() for actor in actors)
visual_actor = next(
    actor for actor in actors if actor.get_actor_label() == "S02_Visual"
)
collision_actor = next(
    actor
    for actor in actors
    if actor.get_actor_label() == "SM_S02_Collision"
)
spawns = [
    actor for actor in actors
    if isinstance(actor, unreal.PlayerStart)
    and actor.get_actor_label().startswith("S02_Spawn_Vehicle_")
]
cameras = [
    actor for actor in actors
    if isinstance(actor, unreal.CameraActor)
    and actor.get_actor_label().startswith("S02_Camera_")
]

visual_mesh = asset_library.load_asset(MESH_PATH)
collision_mesh = asset_library.load_asset(COLLISION_PATH)
if not isinstance(visual_mesh, unreal.StaticMesh):
    raise RuntimeError("S02 visual mesh missing")
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("S02 collision mesh missing")

visual_slots = [
    visual_mesh.get_material(index)
    for index in range(
        static_mesh_subsystem.get_number_materials(visual_mesh)
    )
]
collision_slots = [
    collision_mesh.get_material(index)
    for index in range(
        static_mesh_subsystem.get_number_materials(collision_mesh)
    )
]

result = {
    "status": (
        "PASS"
        if len(spawns) == 2
        and len(cameras) == 5
        and visual_slots
        and all(visual_slots)
        and collision_slots
        and all(collision_slots)
        and visual_actor.static_mesh_component.get_collision_enabled()
        == unreal.CollisionEnabled.NO_COLLISION
        and collision_actor.static_mesh_component.get_collision_enabled()
        == unreal.CollisionEnabled.QUERY_AND_PHYSICS
        else "FAIL"
    ),
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "levelPath": LEVEL_PATH,
    "actorCount": len(actors),
    "labels": labels,
    "spawnCount": len(spawns),
    "cameraCount": len(cameras),
    "visual": {
        "mesh": visual_mesh.get_path_name(),
        "triangles": visual_mesh.get_num_triangles(0),
        "materialSlots": [
            material.get_path_name() if material else None
            for material in visual_slots
        ],
        "collisionEnabled": str(
            visual_actor.static_mesh_component.get_collision_enabled()
        ),
    },
    "collision": {
        "mesh": collision_mesh.get_path_name(),
        "triangles": collision_mesh.get_num_triangles(0),
        "materialSlots": [
            material.get_path_name() if material else None
            for material in collision_slots
        ],
        "collisionEnabled": str(
            collision_actor.static_mesh_component.get_collision_enabled()
        ),
    },
    "lightingPresent": all(
        label in labels
        for label in (
            "S02_Light_Sun",
            "S02_Light_Sky",
            "S02_SkyAtmosphere",
            "S02_HeightFog",
            "S02_PostProcess",
        )
    ),
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S02_UE_FINAL={REPORT}")
if result["status"] != "PASS":
    raise RuntimeError("S02 final level check failed")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
