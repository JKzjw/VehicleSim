import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(),
    "Saved",
    "S03",
    "B_OfficialLevelFixVerification.json",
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
    visual_component = visual_actor.static_mesh_component
    floor_actor = actor_by_label(actors, "S03_COL_SimpleFloorActor")
    floor_component = floor_actor.static_mesh_component

    spawns = {}
    for label in ("S03_Spawn_Vehicle_A", "S03_Spawn_Vehicle_B"):
        spawn = actor_by_label(actors, label)
        location = spawn.get_actor_location()
        rotation = spawn.get_actor_rotation()
        spawns[label] = {
            "locationCm": [
                round(float(location.x), 3),
                round(float(location.y), 3),
                round(float(location.z), 3),
            ],
            "yawDegrees": round(float(rotation.yaw), 3),
        }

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
        "spawns": spawns,
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    if "NO_COLLISION" not in report["visualCollisionEnabled"]:
        unreal.log_error(
            f"S03_OFFICIAL_LEVEL_VERIFY_FAIL enabled={report['visualCollisionEnabled']}"
        )
    elif report["visualCollisionProfile"] != "NoCollision":
        unreal.log_error(
            f"S03_OFFICIAL_LEVEL_VERIFY_FAIL profile={report['visualCollisionProfile']}"
        )
    else:
        unreal.log(f"S03_OFFICIAL_LEVEL_VERIFY_OK={REPORT_PATH}")


main()
