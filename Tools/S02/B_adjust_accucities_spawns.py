import json
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
REPORT = (
    PROJECT
    / "03_场景资产"
    / "S02_城市道路"
    / "07_交接资料"
    / "S02_AccuCities_NE_UE最终检查.json"
)
LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad"
)

asset_library = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)

collision_mesh = asset_library.load_asset(
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
    "Collision/SM_S02_Collision"
)
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("S02 collision mesh missing")
collision_mesh.modify()
body_setup = collision_mesh.get_editor_property("body_setup")
body_setup.modify()
body_setup.set_editor_property(
    "collision_trace_flag",
    unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE,
)
asset_library.save_loaded_asset(collision_mesh, only_if_is_dirty=True)


def trace_ground(x, y):
    world = level_subsystem.get_current_level().get_world()
    query = getattr(
        unreal.TraceTypeQuery,
        "ECC_GameTraceChannel1",
        unreal.TraceTypeQuery.ECC_VISIBILITY,
    )
    hit = unreal.SystemLibrary.line_trace_single(
        world,
        unreal.Vector(x, y, 15000.0),
        unreal.Vector(x, y, -800.0),
        query,
        True,
        unreal.Array(unreal.Actor),
        unreal.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        return None
    data = hit.to_dict()
    location = data["location"]
    if not (-100.0 <= location.z <= 800.0):
        return None
    return {
        "x": float(location.x),
        "y": float(location.y),
        "z": float(location.z),
        "actor": (
            data["actor"].get_actor_label()
            if data.get("actor")
            else None
        ),
    }


if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

candidates = []
for x in range(-20000, 20001, 1000):
    for y in range(-20000, 20001, 1000):
        spot = trace_ground(x, y)
        if spot is not None:
            candidates.append(spot)
if len(candidates) < 2:
    raise RuntimeError("Fewer than two drivable points found")

candidates.sort(
    key=lambda row: row["x"] ** 2 + row["y"] ** 2
)
first = candidates[0]
second = next(
    (
        row
        for row in candidates
        if (
            (row["x"] - first["x"]) ** 2
            + (row["y"] - first["y"]) ** 2
        )
        ** 0.5
        > 4000.0
    ),
    None,
)
if second is None:
    raise RuntimeError("Unable to find two separated road points")

for label, spot in (
    ("S02_Spawn_Vehicle_A", first),
    ("S02_Spawn_Vehicle_B", second),
):
    actor = next(
        (
            item
            for item in actor_subsystem.get_all_level_actors()
            if item.get_actor_label() == label
        ),
        None,
    )
    if actor is None:
        actor = actor_subsystem.spawn_actor_from_class(
            unreal.PlayerStart,
            unreal.Vector(spot["x"], spot["y"], spot["z"] + 35.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        actor.set_actor_label(label)
    else:
        actor.set_actor_location(
            unreal.Vector(spot["x"], spot["y"], spot["z"] + 35.0),
            False,
            False,
        )
    try:
        actor.set_editor_property("tags", [unreal.Name(label)])
    except Exception:
        pass

if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to reload {LEVEL_PATH}")

actors = list(actor_subsystem.get_all_level_actors())
labels = sorted(actor.get_actor_label() for actor in actors)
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
visual = asset_library.load_asset(
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
    "Meshes/SM_S02_Visual"
)
collision = asset_library.load_asset(
    "/Game/VehicleSim/Art/Scenes/S02_CityRoad/"
    "Collision/SM_S02_Collision"
)

def slot_checks(mesh):
    slots = [
        mesh.get_material(index)
        for index in range(
            static_mesh_subsystem.get_number_materials(mesh)
        )
    ]
    return {
        "count": len(slots),
        "missing": [
            index
            for index, material in enumerate(slots)
            if material is None
        ],
    }

spawn_records = []
for actor in sorted(spawns, key=lambda item: item.get_actor_label()):
    location = actor.get_actor_location()
    hit = trace_ground(location.x, location.y)
    spawn_records.append(
        {
            "label": actor.get_actor_label(),
            "locationCm": [location.x, location.y, location.z],
            "groundHit": hit,
            "grounded": (
                hit is not None
                and abs((hit["z"] + 35.0) - location.z) < 2.0
            ),
        }
    )

visual_slots = slot_checks(visual)
collision_slots = slot_checks(collision)
collision_actor = next(
    actor
    for actor in actors
    if actor.get_actor_label() == "SM_S02_Collision"
)
visual_actor = next(
    actor
    for actor in actors
    if actor.get_actor_label() == "S02_Visual"
)

result = {
    "status": (
        "PASS"
        if len(spawns) == 2
        and len(cameras) == 5
        and all(row["grounded"] for row in spawn_records)
        and not visual_slots["missing"]
        and not collision_slots["missing"]
        and collision_actor.static_mesh_component.get_collision_enabled()
        == unreal.CollisionEnabled.QUERY_AND_PHYSICS
        and visual_actor.static_mesh_component.get_collision_enabled()
        == unreal.CollisionEnabled.NO_COLLISION
        else "FAIL"
    ),
    "levelPath": LEVEL_PATH,
    "actorCount": len(actors),
    "spawnCount": len(spawns),
    "cameraCount": len(cameras),
    "spawns": spawn_records,
    "visualMaterialSlots": visual_slots,
    "collisionMaterialSlots": collision_slots,
    "collisionEnabled": str(
        collision_actor.static_mesh_component.get_collision_enabled()
    ),
    "visualCollisionEnabled": str(
        visual_actor.static_mesh_component.get_collision_enabled()
    ),
    "labels": labels,
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S02_ACCUCITIES_FINAL={REPORT}")
if result["status"] != "PASS":
    raise RuntimeError("S02 final validation failed")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
