import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(),
    "Saved",
    "S03",
    "B_OfficialLevelCollisionAndSpawns.json",
)


def actor_by_label(actors, label):
    for actor in actors:
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError(f"Missing actor {label}")


def main():
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    actors = actor_subsystem.get_all_level_actors()
    visual_actor = actor_by_label(actors, "S03_Showroom_Visual")
    visual_actor.modify()
    visual_component = visual_actor.static_mesh_component
    visual_component.modify()
    visual_component.set_collision_profile_name("NoCollision")
    visual_component.set_collision_enabled(
        unreal.CollisionEnabled.NO_COLLISION
    )
    visual_actor.set_actor_enable_collision(False)
    if hasattr(visual_component, "set_collision_complexity"):
        visual_component.set_collision_complexity(
            unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX
        )

    floor_actor = actor_by_label(actors, "S03_COL_SimpleFloorActor")
    floor_component = floor_actor.static_mesh_component
    floor_component.set_collision_enabled(
        unreal.CollisionEnabled.QUERY_AND_PHYSICS
    )
    floor_component.set_collision_profile_name("BlockAll")

    spawn_config = {
        "S03_Spawn_Vehicle_A": (-650.0, -580.0, 10.0, 90.0),
        "S03_Spawn_Vehicle_B": (650.0, 580.0, 10.0, 270.0),
    }
    spawn_report = {}
    for label, values in spawn_config.items():
        spawn_actor = actor_by_label(actors, label)
        x, y, z, yaw = values
        spawn_actor.set_actor_location(
            unreal.Vector(x, y, z),
            False,
            False,
        )
        spawn_actor.set_actor_rotation(
            unreal.Rotator(0.0, 0.0, yaw),
            False,
        )
        spawn_report[label] = [x, y, z, yaw]

    if not level_subsystem.save_current_level():
        raise RuntimeError(f"Unable to save {LEVEL_PATH}")

    report = {
        "status": "PASS",
        "levelPath": LEVEL_PATH,
        "visualActor": visual_actor.get_actor_label(),
        "visualCollisionEnabled": str(
            visual_component.get_collision_enabled()
        ),
        "visualCollisionProfile": str(
            visual_component.get_collision_profile_name()
        ),
        "floorActor": floor_actor.get_actor_label(),
        "floorCollisionEnabled": str(
            floor_component.get_collision_enabled()
        ),
        "floorCollisionProfile": str(
            floor_component.get_collision_profile_name()
        ),
        "spawnLocationsCm": spawn_report,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"S03_OFFICIAL_LEVEL_FIX_OK={REPORT_PATH}")


main()
