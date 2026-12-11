"""A-side verification for the integrated V05 Maserati asset."""

from __future__ import annotations

import json
import math
from pathlib import Path

import unreal


PROJECT_ROOT = Path(unreal.Paths.project_dir())
REPORT_PATH = (
    PROJECT_ROOT
    / "Docs"
    / "Reports"
    / "A"
    / "V05_Maserati_2026-12-11"
    / "V05_A_Integration_Acceptance.json"
)

BASE = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{BASE}/Meshes"
COLLISION_PATH = f"{BASE}/Collision/SM_V05_Collision"
LEVEL_PATH = f"{BASE}/L_V05_SportsCarPreview"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"
REGISTRY_PATH = (
    "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
)

PARTS = (
    "Body",
    "Door_FL",
    "Door_FR",
    "Door_RL",
    "Door_RR",
    "Hood",
    "Trunk",
    "SteeringWheel",
    "Wheel_FL",
    "Wheel_FR",
    "Wheel_RL",
    "Wheel_RR",
)

PIVOT_NAMES = {
    unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
    unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
    unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
    unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
    unreal.VehiclePartId.HOOD: "Hinge_Hood",
    unreal.VehiclePartId.TRUNK: "Hinge_Trunk",
    unreal.VehiclePartId.STEERING_WHEEL: "SteeringWheelPivot",
}

asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)


def component_map(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(
            unreal.SceneComponent
        )
    }


def quat_delta_degrees(left, right):
    dot = abs(
        left.x * right.x
        + left.y * right.y
        + left.z * right.z
        + left.w * right.w
    )
    dot = min(max(dot, 0.0), 1.0)
    return math.degrees(2.0 * math.acos(dot))


def bounds_center_z(component):
    local_origin, _local_extent = component.get_local_bounds()
    world_center = component.get_world_transform().transform_location(
        local_origin
    )
    return float(world_center.z)


def load_soft(value):
    if value is None:
        return None
    if hasattr(value, "load_synchronous"):
        return value.load_synchronous()
    return value


def object_path(value):
    if value is None:
        return None
    if hasattr(value, "get_path_name"):
        return value.get_path_name()
    return str(value)


def package_path(value):
    path = object_path(value)
    return path.split(".")[0] if path else None


def main():
    failures = []
    meshes = {}
    for part_name in PARTS:
        mesh = asset_library.load_asset(
            f"{MESH_PATH}/SM_V05_{part_name}"
        )
        if not isinstance(mesh, unreal.StaticMesh):
            failures.append(f"missing mesh {part_name}")
            continue
        slot_count = static_mesh_subsystem.get_number_materials(mesh)
        missing_slots = [
            index
            for index in range(slot_count)
            if mesh.get_material(index) is None
        ]
        lod_count = static_mesh_subsystem.get_lod_count(mesh)
        meshes[part_name] = {
            "path": mesh.get_path_name(),
            "lodCount": lod_count,
            "triangles": mesh.get_num_triangles(0),
            "materialSlots": slot_count,
            "missingMaterialSlots": missing_slots,
        }
        if lod_count != 3:
            failures.append(f"{part_name} LOD count {lod_count}")
        if missing_slots:
            failures.append(
                f"{part_name} missing material slots {missing_slots}"
            )

    collision = asset_library.load_asset(COLLISION_PATH)
    collision_data = {}
    if not isinstance(collision, unreal.StaticMesh):
        failures.append("missing collision mesh")
    else:
        collision_data = {
            "path": collision.get_path_name(),
            "triangles": collision.get_num_triangles(0),
            "material": object_path(collision.get_material(0)),
        }
        if collision_data["triangles"] != 48:
            failures.append(
                f"collision triangles {collision_data['triangles']}"
            )
        if collision_data["material"] is None:
            failures.append("collision material missing")

    blueprint = asset_library.load_asset(BLUEPRINT_PATH)
    profile = asset_library.load_asset(PROFILE_PATH)
    physics = asset_library.load_asset(PHYSICS_PATH)
    registry = asset_library.load_asset(REGISTRY_PATH)
    if not isinstance(blueprint, unreal.Blueprint):
        failures.append("missing Blueprint")
        generated_class = None
    else:
        generated_class = unreal.BlueprintEditorLibrary.generated_class(
            blueprint
        )
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        failures.append("missing vehicle profile")
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        failures.append("missing physics profile")
    if not isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        failures.append("missing registry")

    blueprint_bindings = {}
    if generated_class is not None:
        cdo = unreal.get_default_object(generated_class)
        for part_name in PARTS:
            component = component_map(cdo).get(part_name)
            if not isinstance(component, unreal.StaticMeshComponent):
                failures.append(f"missing component {part_name}")
                continue
            mesh = component.get_editor_property("static_mesh")
            if (
                not isinstance(mesh, unreal.StaticMesh)
                or "V05_SportsCar" not in mesh.get_path_name()
            ):
                failures.append(f"{part_name} mesh binding invalid")
            else:
                blueprint_bindings[part_name] = mesh.get_path_name()
            if not component.is_visible():
                failures.append(f"{part_name} hidden")
        profile_ref = load_soft(cdo.get_editor_property("vehicle_profile"))
        if package_path(profile_ref) != PROFILE_PATH:
            failures.append("Blueprint profile reference mismatch")

    profile_data = {}
    if isinstance(profile, unreal.VehicleProfileDataAsset):
        profile_data = {
            "assetId": str(profile.get_editor_property("asset_id")),
            "displayName": str(profile.get_editor_property("display_name")),
            "vehicleClass": str(
                profile.get_editor_property("vehicle_class")
            ),
            "owner": str(profile.get_editor_property("owner")),
            "blueprint": package_path(
                load_soft(
                    profile.get_editor_property("vehicle_blueprint")
                )
            ),
            "bodyMesh": object_path(
                load_soft(profile.get_editor_property("body_mesh"))
            ),
            "physicsProfile": package_path(
                load_soft(profile.get_editor_property("physics_profile"))
            ),
            "partCount": len(profile.get_editor_property("parts")),
            "enabled": bool(profile.get_editor_property("enabled")),
        }
        if profile_data["assetId"] != "V05":
            failures.append("profile asset id mismatch")
        if "Maserati Quattroporte" not in profile_data["displayName"]:
            failures.append("profile display name mismatch")
        if profile_data["blueprint"] != BLUEPRINT_PATH:
            failures.append("profile Blueprint reference mismatch")
        if profile_data["physicsProfile"] != PHYSICS_PATH:
            failures.append("profile physics reference mismatch")
        if profile_data["partCount"] != 12:
            failures.append("profile part count mismatch")
        if not profile_data["enabled"]:
            failures.append("profile disabled")

    registry_data = {}
    registry_v05_profile = None
    registry_vehicle_class = None
    if isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        vehicle_profiles = []
        load_errors = []
        ids = []
        for entry in registry.get_editor_property("vehicle_profiles"):
            loaded = load_soft(entry)
            if not isinstance(loaded, unreal.VehicleProfileDataAsset):
                load_errors.append(str(entry))
                continue
            vehicle_profiles.append(loaded.get_path_name())
            loaded_id = str(loaded.get_editor_property("asset_id"))
            ids.append(loaded_id)
            if loaded_id == "V05":
                registry_v05_profile = loaded
                registry_vehicle_class = load_soft(
                    loaded.get_editor_property("vehicle_blueprint")
                )
        registry_data = {
            "profiles": vehicle_profiles,
            "vehicleIds": sorted(ids),
            "loadErrors": load_errors,
            "v05Registered": ids.count("V05") == 1,
            "v05ProfileMatches": (
                package_path(profile)
                in [path.split(".")[0] for path in vehicle_profiles]
                if isinstance(profile, unreal.VehicleProfileDataAsset)
                else False
            ),
        }
        if load_errors:
            failures.append("registry profile load errors")
        if not registry_data["v05Registered"]:
            failures.append("V05 registry entry missing or duplicated")
        if not registry_data["v05ProfileMatches"]:
            failures.append("Registry V05 path mismatch")
        if registry_v05_profile is None:
            failures.append("Registry V05 profile did not resolve")
        if registry_vehicle_class is None:
            failures.append("Registry V05 Blueprint did not resolve")

    level_exists = asset_library.does_asset_exist(LEVEL_PATH)
    if not level_exists:
        failures.append("preview level missing")

    runtime = {}
    if level_exists and generated_class is not None:
        if not level_subsystem.load_level(LEVEL_PATH):
            failures.append("preview level failed to load")
        else:
            preview_actor = next(
                (
                    actor
                    for actor in actor_subsystem.get_all_level_actors()
                    if actor.get_actor_label() == "V05_VehiclePreview"
                ),
                None,
            )
            if preview_actor is None:
                failures.append("preview vehicle missing")
            else:
                preview_visual = [
                    component
                    for component in preview_actor.get_components_by_class(
                        unreal.StaticMeshComponent
                    )
                    if component.get_editor_property("static_mesh")
                    and "/Meshes/SM_V05_" in component.get_editor_property(
                        "static_mesh"
                    ).get_path_name()
                ]
                if len(preview_visual) != 12:
                    failures.append(
                        f"preview visual component count {len(preview_visual)}"
                    )
                if any(not item.is_visible() for item in preview_visual):
                    failures.append("preview component hidden")

            spawn_class = registry_vehicle_class or generated_class
            test_vehicle = actor_subsystem.spawn_actor_from_class(
                spawn_class,
                unreal.Vector(0.0, 0.0, 10000.0),
                unreal.Rotator(),
            )
            if test_vehicle is None:
                failures.append("registry vehicle spawn failed")
            else:
                test_vehicle.set_actor_label("V05_A_IntegrationTest")
                test_vehicle.refresh_part_bindings()
                controller = test_vehicle.get_editor_property(
                    "vehicle_part_controller"
                )
                components = component_map(test_vehicle)
                before = {
                    part_id: components[name]
                    .get_relative_transform()
                    .rotation
                    for part_id, name in PIVOT_NAMES.items()
                }
                before_center = {
                    name: bounds_center_z(components[name])
                    for name in ("Hood", "Trunk")
                }
                open_results = {}
                for part_id, name in PIVOT_NAMES.items():
                    controller.set_part_target(part_id, 1.0, True)
                    current = controller.get_part_current_value(part_id)
                    delta = quat_delta_degrees(
                        before[part_id],
                        components[name]
                        .get_relative_transform()
                        .rotation,
                    )
                    open_results[str(part_id)] = {
                        "current": float(current),
                        "rotationDeltaDegrees": round(delta, 4),
                    }
                    if abs(current - 1.0) > 1.0e-4:
                        failures.append(
                            f"{part_id} open current {current}"
                        )
                    if delta <= 0.1:
                        failures.append(f"{part_id} did not rotate")
                hood_rise = (
                    bounds_center_z(components["Hood"])
                    - before_center["Hood"]
                )
                trunk_rise = (
                    bounds_center_z(components["Trunk"])
                    - before_center["Trunk"]
                )
                if hood_rise <= 5.0:
                    failures.append(f"Hood rise {hood_rise}")
                if trunk_rise <= 5.0:
                    failures.append(f"Trunk rise {trunk_rise}")

                controller.reset_all_parts()
                reset_results = {}
                for part_id, name in PIVOT_NAMES.items():
                    current = controller.get_part_current_value(part_id)
                    delta = quat_delta_degrees(
                        before[part_id],
                        components[name]
                        .get_relative_transform()
                        .rotation,
                    )
                    reset_results[str(part_id)] = {
                        "current": float(current),
                        "rotationDeltaDegrees": round(delta, 4),
                    }
                    if abs(current) > 1.0e-4 or delta > 0.01:
                        failures.append(f"{part_id} reset failed")
                reset_transform = test_vehicle.get_actor_transform()
                test_vehicle.reset_vehicle(reset_transform)
                reset_error = (
                    test_vehicle.get_actor_transform().translation
                    - reset_transform.translation
                ).length()
                if reset_error > 1.0:
                    failures.append(f"vehicle reset error {reset_error}")
                visual_count = len(
                    [
                        component
                        for component in components.values()
                        if isinstance(component, unreal.StaticMeshComponent)
                        and component.get_editor_property("static_mesh")
                        and "/Meshes/SM_V05_" in component.get_editor_property(
                            "static_mesh"
                        ).get_path_name()
                    ]
                )
                runtime = {
                    "spawnedVisualComponents": visual_count,
                    "registryVehicleClass": (
                        registry_vehicle_class.get_name()
                        if registry_vehicle_class is not None
                        else None
                    ),
                    "openResults": open_results,
                    "resetResults": reset_results,
                    "hoodCenterRiseCm": round(hood_rise, 4),
                    "trunkCenterRiseCm": round(trunk_rise, 4),
                    "vehicleResetLocationErrorCm": round(reset_error, 6),
                }
                actor_subsystem.destroy_actor(test_vehicle)

    report = {
        "status": "PASS" if not failures else "FAIL",
        "failures": failures,
        "assetId": "V05",
        "displayName": "2004 Maserati Quattroporte (M139)",
        "meshCount": len(meshes),
        "meshes": meshes,
        "collision": collision_data,
        "blueprint": {
            "path": BLUEPRINT_PATH,
            "bindingCount": len(blueprint_bindings),
            "bindings": blueprint_bindings,
        },
        "profile": profile_data,
        "physics": PHYSICS_PATH,
        "registry": registry_data,
        "previewLevel": {
            "path": LEVEL_PATH,
            "exists": level_exists,
        },
        "runtime": runtime,
        "checks": {
            "parts12Of12": len(meshes) == 12,
            "lod3Of3PerPart": all(
                item["lodCount"] == 3 for item in meshes.values()
            ),
            "materialsNoMissingSlots": all(
                not item["missingMaterialSlots"] for item in meshes.values()
            ),
            "collisionTriangles48": collision_data.get("triangles") == 48,
            "blueprintBindings12": len(blueprint_bindings) == 12,
            "allPreviewPartsVisible": not any(
                "hidden" in failure for failure in failures
            ),
            "registryV05Present": registry_data.get("v05Registered", False),
            "registryLoaded": not registry_data.get("loadErrors", ["x"]),
            "vehicleGenerated": runtime.get("spawnedVisualComponents") == 12,
            "partMotionPassed": len(runtime.get("openResults", {})) == 7
            and all(
                item["rotationDeltaDegrees"] > 0.1
                for item in runtime.get("openResults", {}).values()
            ),
            "resetPassed": all(
                abs(item["current"]) <= 1.0e-4
                and item["rotationDeltaDegrees"] <= 0.01
                for item in runtime.get("resetResults", {}).values()
            ),
        },
        "boundary": {
            "staticAndIntegration": "A_OWNED",
            "chaosPhysics": "PENDING_C",
            "finalPerformance": "PENDING",
            "finalPass": "NOT_YET",
        },
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V05_A_INTEGRATION={report['status']} report={REPORT_PATH}"
    )
    if report["status"] != "PASS":
        raise RuntimeError(
            f"V05 A integration failed: {report['failures']}"
        )


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
