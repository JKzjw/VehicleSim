import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = TASK_ROOT / "02_车辆资产" / "V05_跑车"
OUTPUT = V05_DIR / "06_交接资料" / "V05_UE最终资产检查.json"
BASE = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
MESH_PATH = f"{BASE}/Meshes"
COLLISION = f"{BASE}/Collision/SM_V05_Collision"
LEVEL = f"{BASE}/L_V05_SportsCarPreview"
BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"
PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05"
PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05"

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

asset_library = unreal.EditorAssetLibrary
static_mesh_subsystem = unreal.get_editor_subsystem(
    unreal.StaticMeshEditorSubsystem
)
level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

failures = []
meshes = {}
for part in PARTS:
    mesh = asset_library.load_asset(f"{MESH_PATH}/SM_V05_{part}")
    if not isinstance(mesh, unreal.StaticMesh):
        failures.append(f"missing mesh {part}")
        continue
    lod_count = static_mesh_subsystem.get_lod_count(mesh)
    material_count = static_mesh_subsystem.get_number_materials(mesh)
    missing_materials = [
        index
        for index in range(material_count)
        if mesh.get_material(index) is None
    ]
    meshes[part] = {
        "path": mesh.get_path_name(),
        "lodCount": lod_count,
        "triangles": mesh.get_num_triangles(0),
        "materialSlots": material_count,
        "missingMaterialSlots": missing_materials,
    }
    if lod_count != 3:
        failures.append(f"{part} LOD count {lod_count}")
    if missing_materials:
        failures.append(
            f"{part} missing materials {missing_materials}"
        )

collision = asset_library.load_asset(COLLISION)
if not isinstance(collision, unreal.StaticMesh):
    failures.append("missing collision mesh")
    collision_triangles = None
else:
    collision_triangles = collision.get_num_triangles(0)
    collision_material = collision.get_material(0)
    if collision_material is None:
        failures.append("collision material missing")
    if collision_triangles != 48:
        failures.append(f"collision triangles {collision_triangles}")

blueprint = asset_library.load_asset(BLUEPRINT)
profile = asset_library.load_asset(PROFILE)
physics = asset_library.load_asset(PHYSICS)
if not isinstance(blueprint, unreal.Blueprint):
    failures.append("missing Blueprint")
if not isinstance(profile, unreal.VehicleProfileDataAsset):
    failures.append("missing profile")
if not isinstance(physics, unreal.VehiclePhysicsProfileDataAsset):
    failures.append("missing physics profile")

bound_meshes = {}
if isinstance(blueprint, unreal.Blueprint):
    generated_class = unreal.BlueprintEditorLibrary.generated_class(
        blueprint
    )
    cdo = unreal.get_default_object(generated_class)
    for component in cdo.get_components_by_class(
        unreal.StaticMeshComponent
    ):
        mesh = component.get_editor_property("static_mesh")
        if mesh and "V05_SportsCar" in mesh.get_path_name():
            bound_meshes[component.get_name()] = mesh.get_path_name()
    if len(bound_meshes) < 12:
        failures.append(
            f"Blueprint bound mesh count {len(bound_meshes)}"
        )

level_exists = asset_library.does_asset_exist(LEVEL)
if not level_exists:
    failures.append("missing preview level")

preview_actor = None
preview_visual_components = {}
if level_exists:
    if not level_subsystem.load_level(LEVEL):
        failures.append("unable to load preview level")
    else:
        for actor in actor_subsystem.get_all_level_actors():
            if actor.get_actor_label() == "V05_VehiclePreview":
                preview_actor = actor
                break
        if preview_actor is None:
            failures.append("V05_VehiclePreview actor missing")
        else:
            for component in preview_actor.get_components_by_class(
                unreal.StaticMeshComponent
            ):
                mesh = component.get_editor_property("static_mesh")
                if not mesh or "V05_SportsCar" not in mesh.get_path_name():
                    continue
                name = component.get_name()
                if "/Meshes/" in mesh.get_path_name():
                    preview_visual_components[name] = {
                        "visible": component.is_visible(),
                        "mesh": mesh.get_path_name(),
                    }
            missing_visible = [
                name
                for name, row in preview_visual_components.items()
                if not row["visible"]
            ]
            if len(preview_visual_components) != 12:
                failures.append(
                    "preview visual component count "
                    f"{len(preview_visual_components)}"
                )
            if missing_visible:
                failures.append(
                    f"preview components hidden {missing_visible}"
                )

profile_data = {}
if isinstance(profile, unreal.VehicleProfileDataAsset):
    for property_name in (
        "asset_id",
        "display_name",
        "vehicle_class",
        "owner",
        "body_mesh",
        "physics_profile",
    ):
        try:
            profile_data[property_name] = str(
                profile.get_editor_property(property_name)
            )
        except Exception as exc:
            profile_data[property_name] = repr(exc)
    if profile_data.get("asset_id") != "V05":
        failures.append("profile asset id mismatch")
    if "Maserati Quattroporte" not in profile_data.get(
        "display_name",
        "",
    ):
        failures.append("profile display name mismatch")

result = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "meshes": meshes,
    "collisionTriangles": collision_triangles,
    "collisionMaterial": (
        collision_material.get_path_name()
        if collision_material
        else None
    ),
    "blueprint": BLUEPRINT,
    "boundMeshes": bound_meshes,
    "profile": profile_data,
    "physics": PHYSICS,
    "previewLevel": LEVEL,
    "previewLevelExists": level_exists,
    "previewVehicleFound": preview_actor is not None,
    "previewVisualComponents": preview_visual_components,
    "engineeringBoundary": (
        "Static asset and rig validation only; Chaos driving remains C-owned."
    ),
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_UE_FINAL_VERIFY={OUTPUT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
