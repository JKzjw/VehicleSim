"""Remove duplicate source collision actors and validate S05 spawn A."""

import json
from collections import defaultdict
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
OUTPUT = (
    TASK_ROOT
    / "04_跨组资产验收"
    / "B_S04_S05_SourceLevelCleanup_2026-12-09.json"
)
LEVELS = {
    "S04": "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
    "S05": "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
}

LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def collision_actor_groups():
    groups = defaultdict(list)
    for actor in ACTOR_SUBSYSTEM.get_all_level_actors():
        if not isinstance(actor, unreal.StaticMeshActor):
            continue
        label = actor.get_actor_label()
        if "_COL_" not in label:
            continue
        mesh = actor.static_mesh_component.get_editor_property(
            "static_mesh"
        )
        if not mesh:
            continue
        groups[mesh.get_path_name()].append(actor)
    return groups


def clean_level(scene_id):
    path = LEVELS[scene_id]
    if not LEVEL_SUBSYSTEM.load_level(path):
        raise RuntimeError(f"Unable to load {path}")
    groups = collision_actor_groups()
    removed = []
    retained = []
    for mesh_path, actors in sorted(groups.items()):
        actors.sort(key=lambda actor: actor.get_name())
        keep = actors[0]
        retained.append(keep.get_actor_label())
        for duplicate in actors[1:]:
            removed.append(duplicate.get_actor_label())
            ACTOR_SUBSYSTEM.destroy_actor(duplicate)
    if not LEVEL_SUBSYSTEM.save_current_level():
        raise RuntimeError(f"Unable to save {path}")
    return {
        "level": path,
        "uniqueProxyMeshes": len(groups),
        "retainedActors": retained,
        "removedDuplicates": len(removed),
    }


def first_actor(label):
    for actor in ACTOR_SUBSYSTEM.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def move_s05_spawn_a():
    path = LEVELS["S05"]
    if not LEVEL_SUBSYSTEM.load_level(path):
        raise RuntimeError(f"Unable to load {path}")
    spawn = first_actor("S05_Spawn_Vehicle_A")
    if spawn is None:
        raise RuntimeError("Missing S05_Spawn_Vehicle_A")

    world = LEVEL_SUBSYSTEM.get_current_level().get_world()
    start = unreal.Vector(-25000.0, 48000.0, 10000.0)
    end = unreal.Vector(-25000.0, 48000.0, -2000.0)
    query = getattr(
        unreal.TraceTypeQuery,
        "ECC_GameTraceChannel1",
        unreal.TraceTypeQuery.ECC_VISIBILITY,
    )
    hit = unreal.SystemLibrary.line_trace_single(
        world,
        start,
        end,
        query,
        True,
        unreal.Array(unreal.Actor),
        unreal.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        raise RuntimeError("No drivable surface under candidate S05 spawn A")
    data = hit.to_dict()
    location = data["location"]
    hit_actor = data.get("actor")
    hit_label = (
        hit_actor.get_actor_label() if hit_actor else None
    )
    spawn.modify()
    new_location = unreal.Vector(
        location.x,
        location.y,
        location.z + 70.0,
    )
    spawn.set_actor_location(new_location, False, False)
    if not LEVEL_SUBSYSTEM.save_current_level():
        raise RuntimeError(f"Unable to save {path}")
    return {
        "oldLocationCm": [-44500.0, 59000.0, 2653.53],
        "newLocationCm": [
            round(float(new_location.x), 3),
            round(float(new_location.y), 3),
            round(float(new_location.z), 3),
        ],
        "traceHitActor": hit_label,
        "traceSurfaceZ": round(float(location.z), 3),
        "offsetAboveSurfaceCm": 70.0,
    }


cleanup = {
    scene_id: clean_level(scene_id)
    for scene_id in LEVELS
}
spawn_fix = move_s05_spawn_a()

verification = {}
for scene_id, path in LEVELS.items():
    if not LEVEL_SUBSYSTEM.load_level(path):
        raise RuntimeError(f"Unable to reload {path}")
    groups = collision_actor_groups()
    verification[scene_id] = {
        "actorCount": len(
            list(ACTOR_SUBSYSTEM.get_all_level_actors())
        ),
        "collisionProxies": sum(len(items) for items in groups.values()),
        "uniqueProxyMeshes": len(groups),
        "allProxiesUnique": all(
            len(items) == 1 for items in groups.values()
        ),
    }

report = {
    "status": (
        "PASS"
        if all(
            item["allProxiesUnique"] for item in verification.values()
        )
        else "FAIL"
    ),
    "cleanup": cleanup,
    "s05SpawnA": spawn_fix,
    "verification": verification,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2, default=str),
    encoding="utf-8",
)
unreal.log(f"B_S04_S05_SOURCE_LEVEL_CLEANUP_STATUS={report['status']}")
unreal.log(f"B_S04_S05_SOURCE_LEVEL_CLEANUP_REPORT={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
