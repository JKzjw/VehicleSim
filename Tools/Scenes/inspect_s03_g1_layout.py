"""Inspect the merged S03 level, simple floor, spawns, and registrations."""

import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
SCENE_PROFILE_PATH = "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S03"
VEHICLE_PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V04"


def object_path(value):
    if value is None:
        return None
    if hasattr(value, "get_path_name"):
        try:
            return value.get_path_name()
        except Exception:
            pass
    return str(value)


def package_path(path):
    return path.split(".", 1)[0] if path else path


def vector_value(value):
    if isinstance(value, unreal.Vector):
        return [value.x, value.y, value.z]
    return value


def actor_record(actor):
    record = {
        "label": actor.get_actor_label(),
        "name": actor.get_name(),
        "class": actor.get_class().get_name(),
        "location": vector_value(actor.get_actor_location()),
        "rotation": [
            actor.get_actor_rotation().pitch,
            actor.get_actor_rotation().yaw,
            actor.get_actor_rotation().roll,
        ],
        "tags": [str(tag) for tag in actor.get_editor_property("tags")],
    }

    components = []
    for component in actor.get_components_by_class(unreal.ActorComponent):
        component_record = {
            "name": component.get_name(),
            "class": component.get_class().get_name(),
        }
        if isinstance(component, unreal.StaticMeshComponent):
            mesh = component.get_editor_property("static_mesh")
            component_record["staticMesh"] = object_path(mesh)
            for method_name in ("get_collision_enabled", "get_collision_profile_name"):
                method = getattr(component, method_name, None)
                if method:
                    try:
                        component_record[method_name] = str(method())
                    except Exception:
                        pass
            for property_name in (
                "relative_location",
                "relative_scale",
                "hidden_in_game",
            ):
                try:
                    value = component.get_editor_property(property_name)
                    component_record[property_name] = vector_value(value)
                except Exception:
                    pass
        components.append(component_record)
    record["components"] = components
    return record


def main():
    level_subsystem = unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem
    )
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    actors = [
        actor_record(actor)
        for actor in actor_subsystem.get_all_level_actors()
    ]

    def tagged(name):
        return [
            actor
            for actor in actors
            if name in actor["tags"] or actor["label"] == name
        ]

    floor = tagged("S03_COL_SimpleFloorActor")
    proxy = tagged("S03_COL_Proxy")
    spawn_a = tagged("S03_Spawn_Vehicle_A")
    spawn_b = tagged("S03_Spawn_Vehicle_B")
    visual = tagged("S03_Showroom_Visual")

    registry = unreal.EditorAssetLibrary.load_asset(REGISTRY_PATH)
    scene_profile = unreal.EditorAssetLibrary.load_asset(SCENE_PROFILE_PATH)
    vehicle_profile = unreal.EditorAssetLibrary.load_asset(
        VEHICLE_PROFILE_PATH
    )
    if not registry or not scene_profile or not vehicle_profile:
        raise RuntimeError("Missing registry or profile asset")

    registry_vehicles = [
        object_path(entry)
        for entry in registry.get_editor_property("vehicle_profiles")
    ]
    registry_scenes = [
        object_path(entry)
        for entry in registry.get_editor_property("scene_profiles")
    ]
    registry_vehicle_packages = {
        package_path(path)
        for path in registry_vehicles
    }
    registry_scene_packages = {
        package_path(path)
        for path in registry_scenes
    }

    visual_collision_values = []
    for actor in visual:
        for component in actor["components"]:
            value = component.get("get_collision_enabled")
            if value:
                visual_collision_values.append(value)
    visual_collision_disabled = bool(visual_collision_values) and all(
        "NO_COLLISION" in value.upper()
        for value in visual_collision_values
    )

    checks = {
        "simpleFloorPresent": bool(floor),
        "collisionProxyPresent": bool(proxy),
        "spawnAPresent": bool(spawn_a),
        "spawnBPresent": bool(spawn_b),
        "showroomVisualPresent": bool(visual),
        "showroomVisualCollisionDisabled": visual_collision_disabled,
        "vehicleProfileRegistered": (
            package_path(VEHICLE_PROFILE_PATH)
            in registry_vehicle_packages
        ),
        "sceneProfileRegistered": (
            package_path(SCENE_PROFILE_PATH)
            in registry_scene_packages
        ),
        "defaultVehiclesAreTwoV04": (
            report_default_vehicle_ids := [
                str(vehicle_id)
                for vehicle_id in scene_profile.get_editor_property(
                    "default_vehicle_ids"
                )
            ]
        ) == ["V04", "V04"],
        "spawnTagsOrdered": [
            str(tag)
            for tag in scene_profile.get_editor_property("spawn_point_tags")
        ] == ["S03_Spawn_Vehicle_A", "S03_Spawn_Vehicle_B"],
    }

    report = {
        "status": "PASS",
        "levelPath": LEVEL_PATH,
        "levelActorCount": len(actors),
        "simpleFloor": floor,
        "collisionProxy": proxy,
        "spawnA": spawn_a,
        "spawnB": spawn_b,
        "showroomVisual": visual,
        "registry": {
            "path": registry.get_path_name(),
            "vehicleProfiles": registry_vehicles,
            "sceneProfiles": registry_scenes,
        },
        "sceneProfile": {
            "path": scene_profile.get_path_name(),
            "defaultSpawnTag": str(
                scene_profile.get_editor_property("default_spawn_tag")
            ),
            "spawnPointTags": [
                str(tag)
                for tag in scene_profile.get_editor_property(
                    "spawn_point_tags"
                )
            ],
            "defaultVehicleIds": [
                str(vehicle_id)
                for vehicle_id in scene_profile.get_editor_property(
                    "default_vehicle_ids"
                )
            ],
        },
        "vehicleProfile": {
            "path": vehicle_profile.get_path_name(),
            "physicsProfile": object_path(
                vehicle_profile.get_editor_property("physics_profile")
            ),
        },
        "checks": checks,
        "actors": actors,
    }

    if not all(checks.values()):
        report["status"] = "FAIL"

    output_path = os.path.join(
        unreal.Paths.project_saved_dir(),
        "S03",
        "A_S03G1Layout.json",
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    unreal.log(
        "S03_G1_LAYOUT: "
        f"{report['status']} "
        f"floor={bool(floor)} proxy={bool(proxy)} "
        f"spawnA={bool(spawn_a)} spawnB={bool(spawn_b)} "
        f"visualCollisionDisabled={visual_collision_disabled} "
        f"registry={checks['vehicleProfileRegistered']} "
        f"report={output_path}"
    )
    if report["status"] != "PASS":
        raise RuntimeError(f"S03 layout inspection failed: {output_path}")


main()
