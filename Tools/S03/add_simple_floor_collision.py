import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
CUBE_PATH = "/Engine/BasicShapes/Cube.Cube"
FLOOR_COMPONENT_NAME = "S03_COL_SimpleFloor"
FLOOR_ACTOR_LABEL = "S03_COL_SimpleFloorActor"
SPAWN_CONFIG = {
    "S03_Spawn_Vehicle_A": (-650.0, -580.0, 10.0, 90.0),
    "S03_Spawn_Vehicle_B": (650.0, 580.0, 10.0, 270.0),
}
REPORT_PATH = os.path.join(
    unreal.Paths.project_dir(), "Saved", "S03", "SimpleFloorCollision.json"
)


def find_proxy_actor(actors):
    for actor in actors:
        if actor.get_actor_label() == "S03_COL_Proxy":
            return actor
    raise RuntimeError("S03_COL_Proxy not found")


def find_existing_component(actor):
    for component in actor.get_components_by_class(unreal.StaticMeshComponent):
        if component.get_name() == FLOOR_COMPONENT_NAME:
            return component
    return None


def find_existing_floor_actor(actors):
    for actor in actors:
        if actor.get_actor_label() == FLOOR_ACTOR_LABEL:
            return actor
    return None


def main():
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    proxy_actor = find_proxy_actor(actor_subsystem.get_all_level_actors())
    cube_mesh = unreal.load_asset(CUBE_PATH)
    if cube_mesh is None:
        raise RuntimeError(f"Unable to load {CUBE_PATH}")

    legacy_component = find_existing_component(proxy_actor)
    if legacy_component is not None:
        legacy_component.set_collision_enabled(
            unreal.CollisionEnabled.NO_COLLISION
        )

    floor_actor = find_existing_floor_actor(
        actor_subsystem.get_all_level_actors()
    )
    if floor_actor is None:
        floor_actor = actor_subsystem.spawn_actor_from_object(
            cube_mesh,
            unreal.Vector(0.0, 0.0, -100.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if floor_actor is None:
            raise RuntimeError("Unable to spawn the simple floor actor")
        floor_actor.set_actor_label(FLOOR_ACTOR_LABEL)

    component = floor_actor.static_mesh_component
    component.set_static_mesh(cube_mesh)
    component.set_mobility(unreal.ComponentMobility.MOVABLE)
    floor_actor.set_actor_location(
        unreal.Vector(0.0, 0.0, -100.0), False, False
    )
    floor_actor.set_actor_scale3d(unreal.Vector(19.0, 23.15, 2.0))
    component.set_collision_profile_name("BlockAll")
    component.set_collision_enabled(
        unreal.CollisionEnabled.QUERY_AND_PHYSICS
    )
    if hasattr(component, "set_collision_complexity"):
        component.set_collision_complexity(
            unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX
        )
    component.set_visibility(False, True)
    component.set_hidden_in_game(True, True)
    component.set_editor_property("cast_shadow", False)
    floor_actor.set_actor_hidden_in_game(True)

    spawn_report = {}
    actors = actor_subsystem.get_all_level_actors()
    for label, spawn_config in SPAWN_CONFIG.items():
        spawn_actor = next(
            (actor for actor in actors if actor.get_actor_label() == label),
            None,
        )
        if spawn_actor is None:
            raise RuntimeError(f"Missing spawn actor {label}")
        location_x, location_y, location_z, yaw = spawn_config
        spawn_actor.set_actor_location(
            unreal.Vector(location_x, location_y, location_z),
            False,
            False,
        )
        spawn_actor.set_actor_rotation(
            unreal.Rotator(0.0, 0.0, yaw),
            False,
        )
        spawn_report[label] = [
            location_x,
            location_y,
            location_z,
            yaw,
        ]

    level_subsystem.save_current_level()

    location = floor_actor.get_actor_location()
    scale = floor_actor.get_actor_scale3d()
    report = {
        "status": "PASS",
        "levelPath": LEVEL_PATH,
        "floorActor": floor_actor.get_actor_label(),
        "actorClass": floor_actor.get_class().get_name(),
        "componentName": component.get_name(),
        "meshPath": component.static_mesh.get_path_name(),
        "locationCm": [
            round(float(location.x), 3),
            round(float(location.y), 3),
            round(float(location.z), 3),
        ],
        "scale": [
            round(float(scale.x), 3),
            round(float(scale.y), 3),
            round(float(scale.z), 3),
        ],
        "collisionProfile": str(component.get_collision_profile_name()),
        "collisionEnabled": str(component.get_collision_enabled()),
        "hiddenInGame": bool(component.hidden_in_game),
        "expectedFloorTopZ": 0.0,
        "legacyChildCollisionDisabled": legacy_component is not None,
        "spawnLocationsCm": spawn_report,
        "levelActorCount": len(actor_subsystem.get_all_level_actors()),
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(f"S03_SIMPLE_FLOOR_OK={REPORT_PATH}")


main()
