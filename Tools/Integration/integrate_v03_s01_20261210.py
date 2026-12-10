"""Register V03 and create/register S01 for the A integration branch."""

import json
import os

import unreal


ASSET_LIBRARY = unreal.EditorAssetLibrary

REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)
VEHICLE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03"
)
VEHICLE_PHYSICS_PATH = (
    "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03"
)
VEHICLE_BLUEPRINT_PATH = (
    "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
)
VEHICLE_BODY_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback/Meshes/SM_V03_Body"
)
VEHICLE_COLLISION_PATH = (
    "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
    "/Collision/SM_V03_Collision"
)
SCENE_PROFILE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S01"
)
SCENE_TEMPLATE_PATH = (
    "/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S03"
)
SCENE_LEVEL_PATH = (
    "/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
)
SCENE_SPAWNS = [
    "S01_Spawn_Vehicle_A",
    "S01_Spawn_Vehicle_B",
]
REPORT_REPO_PATH = (
    "Docs/Reports/A/V03_S01_A_Integration_2026-12-10.json"
)
REPORT_EVIDENCE_PATH = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\06_测试与验收\V03_S01_A_2026-12-10"
    r"\V03_S01_A_Integration_2026-12-10.json"
)


def name(value):
    return unreal.Name(value)


def text(value):
    if hasattr(unreal.Text, "from_string"):
        try:
            return unreal.Text.from_string(value)
        except Exception:
            pass
    try:
        return unreal.Text(value)
    except Exception:
        return value


def path_name(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def unique_profile_paths(entries):
    output = []
    seen = set()
    for entry in entries:
        loaded = (
            entry.load_synchronous()
            if hasattr(entry, "load_synchronous")
            else entry
        )
        path = path_name(loaded)
        normalized = (path or "").split(".")[0]
        if not normalized or normalized.lower() in {"none", "null"}:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        output.append(loaded)
    return output


def profile_summary(profile):
    return {
        "path": profile.get_path_name(),
        "assetId": str(profile.get_editor_property("asset_id")),
        "displayName": str(
            profile.get_editor_property("display_name")
        ),
        "vehicleClass": str(
            profile.get_editor_property("vehicle_class")
        ),
        "owner": str(profile.get_editor_property("owner")),
        "enabled": bool(profile.get_editor_property("enabled")),
        "status": str(profile.get_editor_property("status")),
        "blueprint": path_name(
            profile.get_editor_property("vehicle_blueprint")
        ),
        "bodyMesh": path_name(
            profile.get_editor_property("body_mesh")
        ),
        "physicsProfile": path_name(
            profile.get_editor_property("physics_profile")
        ),
        "partCount": len(profile.get_editor_property("parts")),
    }


def scene_summary(profile):
    return {
        "path": profile.get_path_name(),
        "sceneId": str(profile.get_editor_property("scene_id")),
        "displayName": str(
            profile.get_editor_property("display_name")
        ),
        "sceneType": str(
            profile.get_editor_property("scene_type")
        ),
        "owner": str(profile.get_editor_property("owner")),
        "level": path_name(profile.get_editor_property("level")),
        "defaultSpawnTag": str(
            profile.get_editor_property("default_spawn_tag")
        ),
        "spawnPointTags": [
            str(item)
            for item in profile.get_editor_property(
                "spawn_point_tags"
            )
        ],
        "defaultVehicleIds": [
            str(item)
            for item in profile.get_editor_property(
                "default_vehicle_ids"
            )
        ],
        "lightingProfile": str(
            profile.get_editor_property("lighting_profile")
        ),
        "collisionProfile": str(
            profile.get_editor_property("collision_profile")
        ),
        "enabled": bool(profile.get_editor_property("enabled")),
        "status": str(profile.get_editor_property("status")),
    }


def enum_name(value):
    rendered = str(value)
    if "." in rendered:
        rendered = rendered.split(".", 1)[1]
    return rendered.split(":", 1)[0].strip("<>")


def component_by_name(cdo, component_name):
    wanted = component_name.replace("_", "").lower()
    for component in cdo.get_components_by_class(
        unreal.SceneComponent
    ):
        if component.get_name().replace("_", "").lower() == wanted:
            return component
    return None


def validate_vehicle_blueprint(profile):
    blueprint = ASSET_LIBRARY.load_asset(VEHICLE_BLUEPRINT_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        raise RuntimeError(
            f"Missing vehicle Blueprint {VEHICLE_BLUEPRINT_PATH}"
        )
    generated_class = unreal.BlueprintEditorLibrary.generated_class(
        blueprint
    )
    cdo = unreal.get_default_object(generated_class)

    parts = profile.get_editor_property("parts")
    component_results = {}
    empty_material_slots = []
    lod_counts = {}
    for definition in parts:
        part_id = enum_name(definition.get_editor_property("part_id"))
        component_name = str(
            definition.get_editor_property("component_name")
        )
        component = component_by_name(cdo, component_name)
        if component is None:
            raise RuntimeError(
                f"V03 profile component missing: {part_id} "
                f"({component_name})"
            )
        mesh = getattr(component, "static_mesh", None)
        if mesh is None:
            raise RuntimeError(
                f"V03 component has no StaticMesh: {component_name}"
            )
        materials = list(mesh.get_editor_property("static_materials"))
        empty_slots = sum(
            material.get_editor_property("material_interface") is None
            for material in materials
        )
        if empty_slots:
            empty_material_slots.append(
                {
                    "component": component_name,
                    "mesh": mesh.get_name(),
                    "emptySlots": empty_slots,
                }
            )
        lod_count = mesh.get_num_lods()
        lod_counts[part_id] = lod_count
        component_results[part_id] = {
            "componentName": component_name,
            "mesh": mesh.get_path_name(),
            "materialSlots": len(materials),
            "emptyMaterialSlots": empty_slots,
            "lodCount": lod_count,
        }
    collision_reference = vehicle_physics.get_editor_property(
        "chassis_collision_mesh"
    )
    collision_mesh = (
        collision_reference.load_synchronous()
        if hasattr(collision_reference, "load_synchronous")
        else collision_reference
    )
    if not isinstance(collision_mesh, unreal.StaticMesh):
        raise RuntimeError(
            "V03 PhysicsProfile does not reference a valid collision mesh"
        )
    if collision_mesh.get_path_name() != (
        f"{VEHICLE_COLLISION_PATH}.SM_V03_Collision"
    ):
        raise RuntimeError(
            "V03 PhysicsProfile references the wrong collision mesh: "
            f"{collision_mesh.get_path_name()}"
        )
    return {
        "path": blueprint.get_path_name(),
        "componentCount": len(component_results),
        "components": component_results,
        "emptyMaterialSlots": empty_material_slots,
        "allPartsHaveThreeLods": all(
            count >= 3 for count in lod_counts.values()
        ),
        "lodCounts": lod_counts,
        "collisionBinding": "PhysicsProfile.ChassisCollisionMesh",
        "collisionMesh": collision_mesh.get_path_name(),
        "collisionTriangles": collision_mesh.get_num_triangles(0),
    }


registry = ASSET_LIBRARY.load_asset(REGISTRY_PATH)
vehicle_profile = ASSET_LIBRARY.load_asset(VEHICLE_PROFILE_PATH)
vehicle_physics = ASSET_LIBRARY.load_asset(VEHICLE_PHYSICS_PATH)
vehicle_body = ASSET_LIBRARY.load_asset(VEHICLE_BODY_PATH)
vehicle_blueprint = ASSET_LIBRARY.load_asset(VEHICLE_BLUEPRINT_PATH)
scene_template = ASSET_LIBRARY.load_asset(SCENE_TEMPLATE_PATH)
scene_level = ASSET_LIBRARY.load_asset(SCENE_LEVEL_PATH)

if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
    raise RuntimeError(f"Missing registry {REGISTRY_PATH}")
if not isinstance(vehicle_profile, unreal.VehicleProfileDataAsset):
    raise RuntimeError(f"Missing V03 profile {VEHICLE_PROFILE_PATH}")
if not vehicle_physics:
    raise RuntimeError(f"Missing V03 physics {VEHICLE_PHYSICS_PATH}")
if not vehicle_body:
    raise RuntimeError(f"Missing V03 body mesh {VEHICLE_BODY_PATH}")
if not isinstance(vehicle_blueprint, unreal.Blueprint):
    raise RuntimeError(
        f"Missing V03 Blueprint {VEHICLE_BLUEPRINT_PATH}"
    )
if not isinstance(scene_template, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Missing scene template {SCENE_TEMPLATE_PATH}")
if not isinstance(scene_level, unreal.World):
    raise RuntimeError(f"Missing S01 level {SCENE_LEVEL_PATH}")

vehicle_profile.modify()
vehicle_profile.set_editor_property("asset_id", name("V03"))
if not str(vehicle_profile.get_editor_property("display_name")).strip():
    vehicle_profile.set_editor_property(
        "display_name",
        text("Volkswagen Golf GTI 2025"),
    )
if not str(vehicle_profile.get_editor_property("vehicle_class")).strip():
    vehicle_profile.set_editor_property(
        "vehicle_class",
        name("Hatchback"),
    )
vehicle_profile.set_editor_property("owner", name("A"))
vehicle_profile.set_editor_property(
    "vehicle_blueprint",
    unreal.BlueprintEditorLibrary.generated_class(vehicle_blueprint),
)
vehicle_profile.set_editor_property("body_mesh", vehicle_body)
vehicle_profile.set_editor_property(
    "physics_profile",
    vehicle_physics,
)
vehicle_profile.set_editor_property("enabled", True)
vehicle_profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PENDING_REVIEW,
)
ASSET_LIBRARY.save_loaded_asset(vehicle_profile)

if ASSET_LIBRARY.does_asset_exist(SCENE_PROFILE_PATH):
    scene_profile = ASSET_LIBRARY.load_asset(SCENE_PROFILE_PATH)
else:
    scene_profile = ASSET_LIBRARY.duplicate_asset(
        SCENE_TEMPLATE_PATH,
        SCENE_PROFILE_PATH,
    )
if not isinstance(scene_profile, unreal.SceneProfileDataAsset):
    raise RuntimeError(f"Unable to create {SCENE_PROFILE_PATH}")

scene_profile.modify()
scene_profile.set_editor_property("scene_id", name("S01"))
scene_profile.set_editor_property(
    "display_name",
    text("S01 Underground Garage"),
)
scene_profile.set_editor_property(
    "scene_type",
    unreal.VehicleSceneType.INDOOR,
)
scene_profile.set_editor_property("owner", name("A"))
scene_profile.set_editor_property("level", scene_level)
scene_profile.set_editor_property("thumbnail", None)
scene_profile.set_editor_property(
    "default_spawn_tag",
    name(SCENE_SPAWNS[0]),
)
scene_profile.set_editor_property(
    "spawn_point_tags",
    [name(value) for value in SCENE_SPAWNS],
)
scene_profile.set_editor_property(
    "default_vehicle_ids",
    [name("V01"), name("V03")],
)
scene_profile.set_editor_property(
    "lighting_profile",
    name("S01_Indoor"),
)
scene_profile.set_editor_property(
    "collision_profile",
    name("EnvironmentStatic"),
)
scene_profile.set_editor_property("enabled", True)
scene_profile.set_editor_property(
    "status",
    unreal.VehicleAssetStatus.PENDING_REVIEW,
)
ASSET_LIBRARY.save_loaded_asset(scene_profile)

vehicle_entries = unique_profile_paths(
    registry.get_editor_property("vehicle_profiles")
)
scene_entries = unique_profile_paths(
    registry.get_editor_property("scene_profiles")
)
if vehicle_profile not in vehicle_entries:
    vehicle_entries.append(vehicle_profile)
if scene_profile not in scene_entries:
    scene_entries.append(scene_profile)
registry.modify()
registry.set_editor_property("vehicle_profiles", vehicle_entries)
registry.set_editor_property("scene_profiles", scene_entries)
ASSET_LIBRARY.save_loaded_asset(registry)

vehicle_validation = validate_vehicle_blueprint(vehicle_profile)
if vehicle_validation["componentCount"] != 12:
    raise RuntimeError(
        "V03 expected 12 visual components, found "
        f"{vehicle_validation['componentCount']}"
    )
if vehicle_validation["emptyMaterialSlots"]:
    raise RuntimeError("V03 contains empty material slots")

vehicle_ids = [
    str(profile.get_editor_property("asset_id"))
    for profile in vehicle_entries
]
scene_ids = [
    str(profile.get_editor_property("scene_id"))
    for profile in scene_entries
]
checks = {
    "v03ProfileConfigured": (
        str(vehicle_profile.get_editor_property("asset_id")) == "V03"
        and str(vehicle_profile.get_editor_property("owner")) == "A"
        and bool(vehicle_profile.get_editor_property("enabled"))
    ),
    "v03BlueprintHas12Parts": (
        vehicle_validation["componentCount"] == 12
    ),
    "v03ThreeLods": vehicle_validation["allPartsHaveThreeLods"],
    "v03PhysicsCollisionBinding": (
        vehicle_validation["collisionBinding"]
        == "PhysicsProfile.ChassisCollisionMesh"
    ),
    "v03CollisionProxy48Triangles": (
        vehicle_validation["collisionTriangles"] == 48
    ),
    "v03NoEmptyMaterialSlots": (
        not vehicle_validation["emptyMaterialSlots"]
    ),
    "v03Registered": "V03" in vehicle_ids,
    "s01ProfileConfigured": (
        str(scene_profile.get_editor_property("scene_id")) == "S01"
        and str(scene_profile.get_editor_property("owner")) == "A"
        and bool(scene_profile.get_editor_property("enabled"))
    ),
    "s01Registered": "S01" in scene_ids,
    "s01LevelAssetPresent": ASSET_LIBRARY.does_asset_exist(
        SCENE_LEVEL_PATH
    ),
    "vehicleIdsUnique": len(vehicle_ids) == len(set(vehicle_ids)),
    "sceneIdsUnique": len(scene_ids) == len(set(scene_ids)),
}
report = {
    "status": "PASS" if all(checks.values()) else "FAIL",
    "checks": checks,
    "vehicleProfile": profile_summary(vehicle_profile),
    "sceneProfile": scene_summary(scene_profile),
    "vehicleValidation": vehicle_validation,
    "sceneAssetValidation": {
        "level": SCENE_LEVEL_PATH,
        "assetPresent": ASSET_LIBRARY.does_asset_exist(
            SCENE_LEVEL_PATH
        ),
    },
    "registryVehicleIds": sorted(vehicle_ids),
    "registrySceneIds": sorted(scene_ids),
    "defaultVehicleAssumption": ["V01", "V03"],
    "runtimeBoundary": (
        "Registry persistence and asset existence are verified here. "
        "Direct S01 level loading is checked in the separate verify pass. "
        "Cross-level GameInstance switching, spawned vehicle physics, "
        "collision, and reset remain for C PIE acceptance."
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
    f"V03_S01_A_INTEGRATION={report['status']} "
    f"vehicles={vehicle_ids} scenes={scene_ids}"
)
if report["status"] != "PASS":
    raise RuntimeError(f"V03/S01 integration failed: {checks}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
