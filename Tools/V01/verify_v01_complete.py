"""Final A-side completeness verification for V01."""

import hashlib
import json
import os

import unreal


BASE_PATH = "/Game/VehicleSim/Art/Vehicles/V01_Sedan"
MESH_PATH = f"{BASE_PATH}/Meshes"
MATERIAL_PATH = f"{BASE_PATH}/Materials"
TEXTURE_PATH = f"{BASE_PATH}/Textures"
BP_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V01"
PROFILE_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V01"
PHYSICS_PATH = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V01"
REGISTRY_PATH = "/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry"
TASK_ROOT = (
    r"C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A"
    r"\03_车辆资产\V01_Sedan"
)
MANIFEST_PATH = os.path.join(TASK_ROOT, "06_交接资料", "manifest.json")
CLOSED_RENDER = os.path.join(TASK_ROOT, "03_预览图", "V01_processed_closed.png")
OPEN_RENDER = os.path.join(TASK_ROOT, "03_预览图", "V01_processed_open.png")
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V01",
    "complete_verification.json",
)

PART_NAMES = (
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

INSTANCE_PARENTS = {
    "MI_V01_BodyPaint": "MM_VehiclePaint",
    "MI_V01_Interior": "MM_VehicleInterior",
    "MI_V01_Glass": "MM_VehicleGlass",
    "MI_V01_Lights": "MM_VehicleLights",
    "MI_V01_Trim": "MM_VehicleMetal",
    "MI_V01_Numberplate": "MM_VehicleMetal",
    "MI_V01_Badge": "MM_VehicleMetal",
    "MI_V01_Tire": "MM_VehicleRubber",
}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def object_path(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def main():
    failures = []
    editor_asset = unreal.EditorAssetLibrary
    static_mesh_subsystem = unreal.get_editor_subsystem(
        unreal.StaticMeshEditorSubsystem
    )
    material_library = unreal.MaterialEditingLibrary

    with open(MANIFEST_PATH, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("assetId") != "V01":
        failures.append("manifest assetId")
    if manifest.get("axes") != {"forward": "X", "right": "Y", "up": "Z"}:
        failures.append("manifest axes")
    if len(manifest.get("parts", [])) != 12:
        failures.append("manifest parts")

    mesh_report = {}
    for part_name in PART_NAMES:
        mesh = editor_asset.load_asset(f"{MESH_PATH}/SM_V01_{part_name}")
        if not isinstance(mesh, unreal.StaticMesh):
            failures.append(f"missing mesh {part_name}")
            continue
        lod_count = static_mesh_subsystem.get_lod_count(mesh)
        material_count = static_mesh_subsystem.get_number_materials(mesh)
        if lod_count != 3:
            failures.append(f"{part_name} LOD count={lod_count}")
        if material_count <= 0:
            failures.append(f"{part_name} has no materials")
        for index in range(material_count):
            if mesh.get_material(index) is None:
                failures.append(f"{part_name} material {index} empty")
        mesh_report[part_name] = {
            "lodCount": lod_count,
            "materialCount": material_count,
        }

    collision = editor_asset.load_asset(f"{MESH_PATH}/SM_V01_Collision")
    if not isinstance(collision, unreal.StaticMesh):
        failures.append("missing collision mesh")
        collision_count = 0
    else:
        collision_count = (
            static_mesh_subsystem.get_simple_collision_count(collision)
        )
        if collision_count <= 0:
            failures.append("collision has no simple collision")

    material_report = {}
    for instance_name, parent_name in INSTANCE_PARENTS.items():
        instance = editor_asset.load_asset(
            f"{MATERIAL_PATH}/{instance_name}"
        )
        if not isinstance(instance, unreal.MaterialInstanceConstant):
            failures.append(f"missing material instance {instance_name}")
            continue
        parent = instance.get_editor_property("parent")
        actual_parent = parent.get_name() if parent else None
        if actual_parent != parent_name:
            failures.append(
                f"{instance_name} parent={actual_parent}"
            )
        material_report[instance_name] = {
            "parent": actual_parent,
        }

    texture_checks = {}
    for material_key in (
        "Body",
        "Interior",
        "Glass",
        "Lights",
        "Trim",
        "Numberplate",
        "Badge",
        "Tire",
    ):
        base = editor_asset.load_asset(
            f"{TEXTURE_PATH}/T_V01_{material_key}_BaseColor"
        )
        normal = editor_asset.load_asset(
            f"{TEXTURE_PATH}/T_V01_{material_key}_Normal"
        )
        if not isinstance(base, unreal.Texture2D):
            failures.append(f"missing base texture {material_key}")
        elif not base.get_editor_property("srgb"):
            failures.append(f"{material_key} base color not sRGB")
        if not isinstance(normal, unreal.Texture2D):
            failures.append(f"missing normal texture {material_key}")
        elif normal.get_editor_property("srgb"):
            failures.append(f"{material_key} normal is sRGB")
        has_orm = material_key not in {"Glass", "Lights"}
        orm = None
        if has_orm:
            orm = editor_asset.load_asset(
                f"{TEXTURE_PATH}/T_V01_{material_key}_ORM"
            )
            if not isinstance(orm, unreal.Texture2D):
                failures.append(f"missing ORM texture {material_key}")
            elif orm.get_editor_property("srgb"):
                failures.append(f"{material_key} ORM is sRGB")
        texture_checks[material_key] = {
            "baseColor": object_path(base),
            "normal": object_path(normal),
            "orm": object_path(orm),
        }

    profile = editor_asset.load_asset(PROFILE_PATH)
    if not isinstance(profile, unreal.VehicleProfileDataAsset):
        failures.append("vehicle profile missing")
        profile_data = {}
    else:
        profile_data = {
            "assetId": str(profile.get_editor_property("asset_id")),
            "status": str(profile.get_editor_property("status")),
            "partCount": len(profile.get_editor_property("parts")),
            "physicsProfile": object_path(
                profile.get_editor_property("physics_profile")
            ),
            "bodyMesh": object_path(
                profile.get_editor_property("body_mesh")
            ),
            "thumbnail": object_path(
                profile.get_editor_property("thumbnail")
            ),
        }
        if profile_data["assetId"] != "V01":
            failures.append("profile assetId")
        if profile_data["partCount"] != 12:
            failures.append("profile part count")
        if profile_data["physicsProfile"] is None:
            failures.append("profile physics binding")
        if profile_data["thumbnail"] is None:
            failures.append("profile thumbnail")

    physics = editor_asset.load_asset(PHYSICS_PATH)
    if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
        failures.append("physics profile missing")
    elif (
        physics.get_editor_property("chassis_collision_mesh") != collision
    ):
        failures.append("physics collision binding")

    registry = editor_asset.load_asset(REGISTRY_PATH)
    registry_vehicles = []
    if isinstance(registry, unreal.VehicleSceneRegistryDataAsset):
        registry_vehicles = [
            object_path(entry)
            for entry in registry.get_editor_property("vehicle_profiles")
            if entry is not None
        ]
    required_profiles = ("V04", "V05", "V06", "V01")
    for asset_id in required_profiles:
        if not any(
            path and f"DA_VehicleProfile_{asset_id}." in path
            for path in registry_vehicles
        ):
            failures.append(f"registry missing {asset_id}")

    render_hashes = {}
    if not os.path.isfile(CLOSED_RENDER):
        failures.append("missing closed render")
    else:
        render_hashes["closed"] = sha256(CLOSED_RENDER)
    if not os.path.isfile(OPEN_RENDER):
        failures.append("missing open render")
    else:
        render_hashes["open"] = sha256(OPEN_RENDER)
    if (
        len(render_hashes) == 2
        and render_hashes["closed"] == render_hashes["open"]
    ):
        failures.append("open and closed renders are identical")

    report = {
        "status": "A_SIDE_PASS" if not failures else "FAIL",
        "failures": failures,
        "engineVersion": unreal.SystemLibrary.get_engine_version(),
        "blueprint": BP_PATH,
        "profile": profile_data,
        "physicsCollision": object_path(collision),
        "collisionSimpleCount": collision_count,
        "registryVehicles": registry_vehicles,
        "meshes": mesh_report,
        "materials": material_report,
        "textures": texture_checks,
        "renderHashes": render_hashes,
        "assetStatus": "PENDING_REVIEW",
        "reviewBoundary": (
            "A-side functional integration passed; B visual review and "
            "C final physics review remain required."
        ),
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    unreal.log(
        f"V01_COMPLETE_VERIFY: status={report['status']} "
        f"failures={failures}"
    )
    unreal.SystemLibrary.quit_editor()


main()
