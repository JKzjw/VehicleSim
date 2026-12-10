"""Promote C's V03/S01 audit setup into the official registry."""

import json
import os

import unreal


ASSET_LIBRARY = unreal.EditorAssetLibrary

REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
TEST_REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/C_Audit/"
    "DA_VehicleSceneRegistry_C_V03S01"
)
OFFICIAL_S01_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S01"
)
TEST_S01_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/C_Audit/"
    "DA_SceneProfile_S01_C_Audit"
)
V03_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
)
V03_PHYSICS_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
)
V03_BLUEPRINT_PATH = (
    "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
)
V03_COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/"
    "Collision/SM_V03_Collision"
)

REPORT_REPO_PATH = (
    "Docs/Reports/A/V03_S01_C_Promotion_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_C_2026-12-10"
    r"\V03_S01_C_Promotion_2026-12-10.json"
)


def path_name(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def enum_name(value):
    rendered = str(value)
    if "." in rendered:
        rendered = rendered.split(".", 1)[1]
    return rendered.split(":", 1)[0].strip("<>")


def normalized_unique_profiles(entries):
    output = []
    seen = set()
    for entry in entries:
        profile = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        path = path_name(profile)
        normalized = (path or "").split(".")[0]
        if not normalized or normalized.lower() in {"none", "null"}:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        output.append(profile)
    return output


def component_by_name(cdo, component_name):
    wanted = component_name.replace("_", "").lower()
    for component in cdo.get_components_by_class(
        unreal.SceneComponent
    ):
        if component.get_name().replace("_", "").lower() == wanted:
            return component
    return None


registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
test_registry = ASSET_LIBRARY.load_asset(TEST_REGISTRY_PATH)
official_scene = ASSET_LIBRARY.load_asset(
    OFFICIAL_S01_PROFILE_PATH
)
test_scene = ASSET_LIBRARY.load_asset(TEST_S01_PROFILE_PATH)
vehicle_profile = ASSET_LIBRARY.load_asset(V03_PROFILE_PATH)
vehicle_physics = ASSET_LIBRARY.load_asset(V03_PHYSICS_PATH)
vehicle_blueprint = ASSET_LIBRARY.load_asset(V03_BLUEPRINT_PATH)
collision_mesh = ASSET_LIBRARY.load_asset(V03_COLLISION_PATH)

if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing official registry {REGISTRY_PATH}")
if not isinstance(
    test_registry,
    unreal.VehicleSceneRegistryDataAsset,
):
    raise RuntimeError(
        f"Missing C audit registry {TEST_REGISTRY_PATH}"
    )
if not isinstance(official_scene, unreal.SceneProfileDataAsset):
    raise RuntimeError(
        f"Missing official S01 profile {OFFICIAL_S01_PROFILE_PATH}"
    )
if not isinstance(test_scene, unreal.SceneProfileDataAsset):
    raise RuntimeError(
        f"Missing C audit S01 profile {TEST_S01_PROFILE_PATH}"
    )
if not isinstance(vehicle_profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError(f"Missing V03 profile {V03_PROFILE_PATH}")
if not isinstance(
    vehicle_physics,
    unreal.VehiclePhysicsProfileDataAsset,
):
    raise RuntimeError(f"Missing V03 physics {V03_PHYSICS_PATH}")
if not isinstance(vehicle_blueprint, unreal.Blueprint):
    raise RuntimeError(f"Missing V03 Blueprint {V03_BLUEPRINT_PATH}")
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError(f"Missing V03 collision {V03_COLLISION_PATH}")

# The official scene keeps A's dual-vehicle defaults while adopting C's
# tested indoor lighting, collision profile and pass status.
official_scene.modify()
official_scene.set_editor_property(
    "scene_id",
    test_scene.get_editor_property("scene_id"),
)
official_scene.set_editor_property(
    "display_name",
    unreal.Text("S01 Underground Garage"),
)
official_scene.set_editor_property(
    "scene_type",
    test_scene.get_editor_property("scene_type"),
)
official_scene.set_editor_property("owner", unreal.Name("A"))
official_scene.set_editor_property(
    "level",
    test_scene.get_editor_property("level"),
)
official_scene.set_editor_property("thumbnail", None)
official_scene.set_editor_property(
    "default_spawn_tag",
    test_scene.get_editor_property("default_spawn_tag"),
)
official_scene.set_editor_property(
    "spawn_point_tags",
    test_scene.get_editor_property("spawn_point_tags"),
)
official_scene.set_editor_property(
    "default_vehicle_ids",
    [unreal.Name("V01"), unreal.Name("V03")],
)
official_scene.set_editor_property(
    "lighting_profile",
    test_scene.get_editor_property("lighting_profile"),
)
official_scene.set_editor_property(
    "collision_profile",
    test_scene.get_editor_property("collision_profile"),
)
official_scene.set_editor_property("enabled", True)
official_scene.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PASS,
)
ASSET_LIBRARY.save_loaded_asset(official_scene)

vehicle_profile.modify()
vehicle_profile.set_editor_property("asset_id", unreal.Name("V03"))
vehicle_profile.set_editor_property("owner", unreal.Name("A"))
vehicle_profile.set_editor_property("enabled", True)
vehicle_profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PASS,
)
ASSET_LIBRARY.save_loaded_asset(vehicle_profile)

vehicles = normalized_unique_profiles(
    registry.get_editor_property("vehicle_profiles")
)
scenes = normalized_unique_profiles(
    registry.get_editor_property("scene_profiles")
)
if vehicle_profile not in vehicles:
    vehicles.append(vehicle_profile)
if official_scene not in scenes:
    scenes.append(official_scene)
registry.modify()
registry.set_editor_property("vehicle_profiles", vehicles)
registry.set_editor_property("scene_profiles", scenes)
ASSET_LIBRARY.save_loaded_asset(registry)

# Validate the promoted registry and C's final vehicle binding.
registry_vehicle_ids = [
    str(profile.get_editor_property("asset_id"))
    for profile in vehicles
]
registry_scene_ids = [
    str(profile.get_editor_property("scene_id"))
    for profile in scenes
]
expected_vehicle_ids = [
    "V01",
    "V03",
    "V04",
    "V05",
    "V06",
    "V07",
    "V08",
    "V09",
    "V10",
]
expected_scene_ids = ["S01", "S03", "S04", "S05"]

generated_class = unreal.BlueprintEditorLibrary.generated_class(
    vehicle_blueprint
)
cdo = unreal.get_default_object(generated_class)
root_component = cdo.get_editor_property("vehicle_root")
root_mesh = root_component.get_editor_property("static_mesh")
parts = list(vehicle_profile.get_editor_property("parts"))
component_results = {}
for definition in parts:
    part_id = enum_name(definition.get_editor_property("part_id"))
    component_name = str(
        definition.get_editor_property("component_name")
    )
    component = component_by_name(cdo, component_name)
    if component is None:
        raise RuntimeError(
            f"Missing V03 component {component_name} for {part_id}"
        )
    mesh = getattr(component, "static_mesh", None)
    if mesh is None:
        raise RuntimeError(
            f"V03 component {component_name} has no StaticMesh"
        )
    component_results[part_id] = {
        "component": component_name,
        "mesh": mesh.get_path_name(),
    }

physics_collision_ref = vehicle_physics.get_editor_property(
    "chassis_collision_mesh"
)
physics_collision = (
    physics_collision_ref.load_synchronous()
    if hasattr(physics_collision_ref, "load_synchronous")
    else physics_collision_ref
)
checks = {
    "officialVehicleIdsExact": sorted(registry_vehicle_ids)
    == sorted(expected_vehicle_ids),
    "officialSceneIdsExact": sorted(registry_scene_ids)
    == sorted(expected_scene_ids),
    "vehicleIdsUnique": len(registry_vehicle_ids)
    == len(set(registry_vehicle_ids)),
    "sceneIdsUnique": len(registry_scene_ids)
    == len(set(registry_scene_ids)),
    "v03StatusPass": enum_name(
        vehicle_profile.get_editor_property("status")
    )
    == "PASS",
    "v03ProfileOwnerA": str(
        vehicle_profile.get_editor_property("owner")
    )
    == "A",
    "v03BlueprintCorrect": "BP_Vehicle_V03_C"
    in (
        path_name(
            vehicle_profile.get_editor_property("vehicle_blueprint")
        )
        or ""
    ),
    "v03RootUsesCollisionProxy": (
        root_mesh is not None
        and root_mesh.get_name() == "SM_V03_Collision"
    ),
    "v03Has12Parts": len(parts) == 12,
    "v03PhysicsCollisionCorrect": (
        path_name(physics_collision)
        == collision_mesh.get_path_name()
    ),
    "v03Mass1450": abs(
        float(vehicle_physics.get_editor_property("mass_kg")) - 1450.0
    )
    < 0.01,
    "v03WheelRadius32811": abs(
        float(
            vehicle_physics.get_editor_property("wheel_radius_cm")
        )
        - 32.811
    )
    < 0.001,
    "s01StatusPass": enum_name(
        official_scene.get_editor_property("status")
    )
    == "PASS",
    "s01OwnerA": str(
        official_scene.get_editor_property("owner")
    )
    == "A",
    "s01Indoor": enum_name(
        official_scene.get_editor_property("scene_type")
    )
    == "INDOOR",
    "s01LevelCorrect": "L_S01_Garage"
    in (path_name(official_scene.get_editor_property("level")) or ""),
    "s01SpawnTagsExact": [
        str(item)
        for item in official_scene.get_editor_property(
            "spawn_point_tags"
        )
    ]
    == ["S01_Spawn_Vehicle_A", "S01_Spawn_Vehicle_B"],
    "s01DefaultsAValid": [
        str(item)
        for item in official_scene.get_editor_property(
            "default_vehicle_ids"
        )
    ]
    == ["V01", "V03"],
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "sourceTestRegistry": TEST_REGISTRY_PATH,
    "sourceTestSceneProfile": TEST_S01_PROFILE_PATH,
    "officialRegistry": REGISTRY_PATH,
    "officialSceneProfile": OFFICIAL_S01_PROFILE_PATH,
    "vehicleProfile": V03_PROFILE_PATH,
    "vehiclePhysics": V03_PHYSICS_PATH,
    "vehicleBlueprint": V03_BLUEPRINT_PATH,
    "vehicleRootMesh": path_name(root_mesh),
    "vehicleCollisionMesh": path_name(physics_collision),
    "massKg": float(
        vehicle_physics.get_editor_property("mass_kg")
    ),
    "wheelRadiusCm": float(
        vehicle_physics.get_editor_property("wheel_radius_cm")
    ),
    "partComponents": component_results,
    "registryVehicleIds": sorted(registry_vehicle_ids),
    "registrySceneIds": sorted(registry_scene_ids),
    "s01LightingProfile": str(
        official_scene.get_editor_property("lighting_profile")
    ),
    "s01CollisionProfile": str(
        official_scene.get_editor_property("collision_profile")
    ),
    "runtimeBoundary": (
        "A promoted C's audited scene and vehicle setup into the official "
        "registry. Runtime acceptance still needs a separate official-"
        "registry smoke test and scene-switch check."
    ),
}

for output_path in (REPORT_REPO_PATH, REPORT_EVIDENCE_PATH):
    absolute_path = (
        os.path.join(unreal.Paths.project_dir(), output_path)
        if not os.path.isabs(output_path)
        else output_path
    )
    os.makedirs(os.path.dirname(absolute_path), exist_ok=True)
    with open(absolute_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log(
    f"V03_S01_C_PROMOTION={report['status']} "
    f"checks={checks}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"C promotion failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
