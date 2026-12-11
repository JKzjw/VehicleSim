"""Verify V02 Impala UE assets, registry, part control and reset."""

from __future__ import annotations

import json
import math
from pathlib import Path

import unreal


PROJECT_DIR = Path(unreal.Paths.project_dir())
EXPORT_REPORT = (
    PROJECT_DIR
    / "Tools"
    / "V02"
    / "V02_Unreal_Parts_Export.json"
)
IMPORT_REPORT = (
    PROJECT_DIR
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_UE_Import_2026-12-11.json"
)
MAPPING_FILE = (
    PROJECT_DIR
    / "Tools"
    / "V02"
    / "V02_UE_Material_Mapping.json"
)
REPORT_FILE = (
    PROJECT_DIR
    / "Docs"
    / "Reports"
    / "A"
    / "V02_Impala_2026-12-11"
    / "V02_UE_Acceptance_2026-12-11.json"
)

BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V02_Impala"
MESH_PATH = f"{BASE_PATH}/Meshes"
COLLISION_PATH = f"{BASE_PATH}/Collision/SM_V02_Collision"
LEVEL_PATH = f"{BASE_PATH}/L_V02_ImpalaPreview"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V02"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V02"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V02"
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

EXPECTED_PIVOTS = {
    "Hinge_Door_FL": (105.198, -98.142, 105.692),
    "Hinge_Door_FR": (105.198, 110.442, 96.279),
    "Hinge_Door_RL": (-0.004, -104.708, 103.590),
    "Hinge_Door_RR": (-0.003, 111.019, 103.590),
    "Hinge_Hood": (101.675, 3.156, 115.031),
    "Hinge_Trunk": (-176.376, 3.090, 123.007),
    "SteeringWheelPivot": (59.108, -38.113, 103.223),
    "WheelFL_Steer": (189.905, -88.960, 36.385),
    "WheelFR_Steer": (189.905, 94.881, 36.385),
    "WheelRL_Spin": (-134.453, -88.960, 36.556),
    "WheelRR_Spin": (-134.453, 94.881, 36.556),
}

asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)


def distance(left, right):
    return math.sqrt(
        (float(left.x) - float(right[0])) ** 2
        + (float(left.y) - float(right[1])) ** 2
        + (float(left.z) - float(right[2])) ** 2
    )


def quat_delta_degrees(left, right):
    dot = abs(
        left.x * right.x
        + left.y * right.y
        + left.z * right.z
        + left.w * right.w
    )
    dot = min(max(dot, 0.0), 1.0)
    return math.degrees(2.0 * math.acos(dot))


def object_path(value):
    if value is None:
        return None
    if hasattr(value, "get_path_name"):
        return value.get_path_name()
    return str(value)


def package_path(value):
    path = object_path(value)
    return path.split(".")[0] if path else None


def load_soft(value):
    if value is None:
        return None
    if hasattr(value, "load_synchronous"):
        return value.load_synchronous()
    return value


def components_by_name(actor):
    return {
        component.get_name(): component
        for component in actor.get_components_by_class(
            unreal.SceneComponent
        )
    }


def main():
    export = json.loads(EXPORT_REPORT.read_text(encoding="utf-8"))
    imported = json.loads(IMPORT_REPORT.read_text(encoding="utf-8"))
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    failures = []

    meshes = {}
    material_slots = {}
    total_materials = 0
    for part_name in PARTS:
        mesh = asset_library.load_asset(f"{MESH_PATH}/SM_V02_{part_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            failures.append(f"missing mesh {part_name}")
            continue
        lod_count = static_mesh_subsystem.get_lod_count(mesh)
        slot_count = static_mesh_subsystem.get_number_materials(mesh)
        expected_slots = mapping["parts"][part_name]["slotCount"]
        expected_triangles = imported["meshes"][part_name]["triangles"]
        missing = []
        slots = []
        for index in range(slot_count):
            material = mesh.get_material(index)
            slots.append(
                {
                    "index": index,
                    "material": object_path(material),
                }
            )
            if material is None:
                missing.append(index)
        lod_triangles = []
        for lod_index, lod_name in enumerate(
            ("LOD0", "LOD1", "LOD2")
        ):
            value = mesh.get_num_triangles(lod_index)
            lod_triangles.append(value)
            expected = (
                expected_triangles
                if lod_index == 0
                else imported["lods"][part_name][lod_name]["triangles"]
            )
            if value != expected:
                failures.append(
                    f"{part_name} {lod_name} triangles "
                    f"{value}!={expected}"
                )
        if lod_count != 3:
            failures.append(f"{part_name} LOD count {lod_count}")
        if slot_count != expected_slots:
            failures.append(
                f"{part_name} material slots {slot_count}!={expected_slots}"
            )
        if missing:
            failures.append(
                f"{part_name} missing material slots {missing}"
            )
        total_materials += slot_count
        meshes[part_name] = {
            "path": mesh.get_path_name(),
            "lodCount": lod_count,
            "lodTriangles": lod_triangles,
            "materialSlotCount": slot_count,
            "missingMaterialSlots": missing,
        }
        material_slots[part_name] = slots

    collision = asset_library.load_asset(COLLISION_PATH)
    collision_data = {}
    if not isinstance(collision, unreal.StaticMesh):
        failures.append("missing collision proxy")
    else:
        body_setup = collision.get_editor_property("body_setup")
        aggregate = body_setup.get_editor_property("agg_geom")
        boxes = list(aggregate.get_editor_property("box_elems"))
        convex = list(aggregate.get_editor_property("convex_elems"))
        collision_triangles = collision.get_num_triangles(0)
        collision_data = {
            "path": collision.get_path_name(),
            "triangles": collision_triangles,
            "simpleBoxCount": len(boxes),
            "convexCount": len(convex),
            "traceFlag": str(
                body_setup.get_editor_property("collision_trace_flag")
            ),
        }
        if collision_triangles != 48:
            failures.append(
                f"collision triangles {collision_triangles}!=48"
            )
        if len(boxes) != 4:
            failures.append(f"collision boxes {len(boxes)}!=4")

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

    profile_data = {}
    blueprint_bindings = {}
    cdo = None
    if generated_class is not None:
        cdo = unreal.get_default_object(generated_class)
        for component_name, mesh_name in (
            (name, f"SM_V02_{name}") for name in PARTS
        ):
            component = components_by_name(cdo).get(component_name)
            if not isinstance(component, unreal.StaticMeshComponent):
                failures.append(f"missing component {component_name}")
                continue
            mesh = component.get_editor_property("static_mesh")
            expected_path = f"{MESH_PATH}/{mesh_name}"
            if (
                not isinstance(mesh, unreal.StaticMesh)
                or mesh.get_path_name().split(".")[0] != expected_path
            ):
                failures.append(
                    f"{component_name} binds {object_path(mesh)}"
                )
            else:
                blueprint_bindings[component_name] = mesh.get_path_name()
        cdo_components = components_by_name(cdo)
        for name, expected in EXPECTED_PIVOTS.items():
            component = cdo_components.get(name)
            if component is None:
                failures.append(f"missing pivot {name}")
                continue
            actual = component.get_relative_transform().translation
            if distance(actual, expected) > 0.05:
                failures.append(f"{name} pivot location mismatch")
        if profile is not None and isinstance(
            profile, unreal.VehicleProfileDataAsset
        ):
            cdo_profile = cdo.get_editor_property("vehicle_profile")
            if package_path(cdo_profile) != PROFILE_PATH:
                failures.append("Blueprint CDO profile mismatch")

    if isinstance(profile, unreal.VehicleProfileDataAsset):
        profile_data = {
            "assetId": str(profile.get_editor_property("asset_id")),
            "displayName": str(profile.get_editor_property("display_name")),
            "vehicleClass": str(
                profile.get_editor_property("vehicle_class")
            ),
            "owner": str(profile.get_editor_property("owner")),
            "vehicleBlueprint": object_path(
                load_soft(
                    profile.get_editor_property("vehicle_blueprint")
                )
            ),
            "bodyMesh": object_path(
                load_soft(profile.get_editor_property("body_mesh"))
            ),
            "physicsProfile": object_path(
                load_soft(profile.get_editor_property("physics_profile"))
            ),
            "partCount": len(profile.get_editor_property("parts")),
            "enabled": bool(profile.get_editor_property("enabled")),
            "status": str(profile.get_editor_property("status")),
        }
        if profile_data["assetId"] != "V02":
            failures.append("profile asset id")
        if profile_data["vehicleClass"] != "Sedan":
            failures.append("profile vehicle class")
        if profile_data["partCount"] != 12:
            failures.append("profile part count")
        if not profile_data["enabled"]:
            failures.append("profile disabled")
        if package_path(profile_data["physicsProfile"]) != PHYSICS_PATH:
            failures.append("profile physics reference")
        if profile_data["bodyMesh"] != f"{MESH_PATH}/SM_V02_Body.SM_V02_Body":
            failures.append("profile body mesh reference")

    physics_data = {}
    if isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        collision_ref = load_soft(
            physics.get_editor_property("chassis_collision_mesh")
        )
        physics_data = {
            "massKg": float(physics.get_editor_property("mass_kg")),
            "wheelRadiusCm": float(
                physics.get_editor_property("wheel_radius_cm")
            ),
            "chassisCollision": object_path(collision_ref),
            "frontLeftWheelOffset": [
                float(
                    physics.get_editor_property(
                        "front_left_wheel_offset"
                    ).x
                ),
                float(
                    physics.get_editor_property(
                        "front_left_wheel_offset"
                    ).y
                ),
                float(
                    physics.get_editor_property(
                        "front_left_wheel_offset"
                    ).z
                ),
            ],
            "frontRightWheelOffset": [
                float(
                    physics.get_editor_property(
                        "front_right_wheel_offset"
                    ).x
                ),
                float(
                    physics.get_editor_property(
                        "front_right_wheel_offset"
                    ).y
                ),
                float(
                    physics.get_editor_property(
                        "front_right_wheel_offset"
                    ).z
                ),
            ],
            "rearLeftWheelOffset": [
                float(
                    physics.get_editor_property(
                        "rear_left_wheel_offset"
                    ).x
                ),
                float(
                    physics.get_editor_property(
                        "rear_left_wheel_offset"
                    ).y
                ),
                float(
                    physics.get_editor_property(
                        "rear_left_wheel_offset"
                    ).z
                ),
            ],
            "rearRightWheelOffset": [
                float(
                    physics.get_editor_property(
                        "rear_right_wheel_offset"
                    ).x
                ),
                float(
                    physics.get_editor_property(
                        "rear_right_wheel_offset"
                    ).y
                ),
                float(
                    physics.get_editor_property(
                        "rear_right_wheel_offset"
                    ).z
                ),
            ],
        }
        if physics_data["chassisCollision"] != (
            f"{COLLISION_PATH}.SM_V02_Collision"
        ):
            failures.append("physics collision reference")

    registry_data = {}
    if isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        loaded_profiles = []
        load_errors = []
        ids = []
        for entry in registry.get_editor_property("vehicle_profiles"):
            loaded = load_soft(entry)
            if not isinstance(loaded, unreal.VehicleProfileDataAsset):
                load_errors.append(str(entry))
                continue
            loaded_profiles.append(loaded.get_path_name())
            ids.append(str(loaded.get_editor_property("asset_id")))
        registry_data = {
            "profilePaths": loaded_profiles,
            "vehicleIds": sorted(ids),
            "loadErrors": load_errors,
            "v02Registered": ids.count("V02") == 1,
            "idsUnique": len(ids) == len(set(ids)),
        }
        if not registry_data["v02Registered"]:
            failures.append("V02 missing from registry")
        if load_errors:
            failures.append("registry profile load errors")
        if not registry_data["idsUnique"]:
            failures.append("registry duplicate ids")

    level_exists = asset_library.does_asset_exist(LEVEL_PATH)
    if not level_exists:
        failures.append("preview level missing")

    runtime = {}
    actor_subsystem = unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem
    )
    if generated_class is not None and level_exists:
        level_subsystem = unreal.get_editor_subsystem(
            unreal.LevelEditorSubsystem
        )
        if not level_subsystem.load_level(LEVEL_PATH):
            failures.append("preview level failed to load")
        else:
            vehicle = actor_subsystem.spawn_actor_from_class(
                generated_class,
                unreal.Vector(0.0, 0.0, 500.0),
                unreal.Rotator(),
            )
            if vehicle is None:
                failures.append("V02 runtime spawn failed")
            else:
                vehicle.set_actor_label("V02_AcceptanceVehicle")
                vehicle.refresh_part_bindings()
                controller = vehicle.get_editor_property(
                    "vehicle_part_controller"
                )
                components = components_by_name(vehicle)
                pivot_names = {
                    unreal.VehiclePartId.DOOR_FL: "Hinge_Door_FL",
                    unreal.VehiclePartId.DOOR_FR: "Hinge_Door_FR",
                    unreal.VehiclePartId.DOOR_RL: "Hinge_Door_RL",
                    unreal.VehiclePartId.DOOR_RR: "Hinge_Door_RR",
                    unreal.VehiclePartId.HOOD: "Hinge_Hood",
                    unreal.VehiclePartId.TRUNK: "Hinge_Trunk",
                    unreal.VehiclePartId.STEERING_WHEEL: (
                        "SteeringWheelPivot"
                    ),
                }
                before = {
                    part_id: components[name]
                    .get_relative_transform()
                    .rotation
                    for part_id, name in pivot_names.items()
                }
                open_results = {}
                for part_id, name in pivot_names.items():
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

                controller.reset_all_parts()
                reset_results = {}
                for part_id, name in pivot_names.items():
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
                        failures.append(f"{part_id} did not reset")

                reset_transform = vehicle.get_actor_transform()
                vehicle.reset_vehicle(reset_transform)
                after_reset = vehicle.get_actor_transform()
                reset_location_error = (
                    after_reset.translation - reset_transform.translation
                ).length()
                if reset_location_error > 1.0:
                    failures.append(
                        f"vehicle reset location error {reset_location_error}"
                    )
                runtime_meshes = [
                    item
                    for item in components.values()
                    if isinstance(item, unreal.StaticMeshComponent)
                    and item.get_editor_property("static_mesh")
                    and "/V02_Impala/" in item.get_editor_property(
                        "static_mesh"
                    ).get_path_name()
                ]
                runtime = {
                    "spawned": True,
                    "components": len(runtime_meshes),
                    "visualComponents": len(
                        [
                            item
                            for item in runtime_meshes
                            if item.get_name() != "VehicleRoot"
                        ]
                    ),
                    "collisionRoot": len(
                        [
                            item
                            for item in runtime_meshes
                            if item.get_name() == "VehicleRoot"
                        ]
                    ),
                    "openResults": open_results,
                    "resetResults": reset_results,
                    "vehicleResetLocationErrorCm": round(
                        reset_location_error,
                        6,
                    ),
                }
                actor_subsystem.destroy_actor(vehicle)

    status = "PASS" if not failures else "FAIL"
    if status == "PASS" and isinstance(
        profile, unreal.VehicleProfileDataAsset
    ):
        profile.modify()
        profile.set_editor_property(
            "status",
            unreal.VehicleAssetStatus.PASS,
        )
        asset_library.save_loaded_asset(profile, False)
        persisted = asset_library.load_asset(PROFILE_PATH)
        persisted_status = persisted.get_editor_property("status")
        if persisted_status != unreal.VehicleAssetStatus.PASS:
            status = "FAIL"
            failures.append("profile PASS status did not persist")
        else:
            profile_data["status"] = str(persisted_status)

    report = {
        "status": status,
        "failures": failures,
        "assetId": "V02",
        "displayName": "V02 Sedan",
        "formalVehicleName": "1967 Chevrolet Impala",
        "meshCount": len(meshes),
        "materialSlotCount": total_materials,
        "meshes": meshes,
        "materialSlots": material_slots,
        "collision": collision_data,
        "blueprint": {
            "path": BLUEPRINT_PATH,
            "bindings": blueprint_bindings,
            "profileReference": object_path(
                cdo.get_editor_property("vehicle_profile")
            )
            if cdo is not None
            else None,
        },
        "profile": profile_data,
        "physics": physics_data,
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
            "collisionBoxes4": collision_data.get("simpleBoxCount") == 4,
            "blueprintBindings12": len(blueprint_bindings) == 12,
            "profileBlueprintReference": (
                package_path(
                    load_soft(
                        profile.get_editor_property("vehicle_blueprint")
                    )
                )
                == BLUEPRINT_PATH
                if isinstance(profile, unreal.VehicleProfileDataAsset)
                else False
            ),
            "registryLoaded": not registry_data.get("loadErrors", ["x"]),
            "registryV02": registry_data.get("v02Registered", False),
            "resetPassed": all(
                abs(item["current"]) <= 1.0e-4
                and item["rotationDeltaDegrees"] <= 0.01
                for item in runtime.get("resetResults", {}).values()
            ),
        },
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    unreal.log(
        f"V02_UE_ACCEPTANCE={report['status']} report={REPORT_FILE}"
    )
    if report["status"] != "PASS":
        raise RuntimeError(
            f"V02 UE acceptance failed: {report['failures']}"
        )


main()
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
