import json
from pathlib import Path

import unreal


PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT = (
    PROJECT_DIR
    / "Docs"
    / "V08"
    / "A_Remesh_2026-12-11"
    / "V08_UE_Final_Verify.json"
)
BASE = "/Game/VehicleSim/Art/Vehicles/V08_CompactCar"
MESH_PATH = f"{BASE}/Meshes"
COLLISION = f"{BASE}/Collision/SM_V08_Collision"
LEVEL = f"{BASE}/L_V08_CompactCarPreview"
BLUEPRINT = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V08"
PROFILE = "/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V08"
PHYSICS = "/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V08"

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

failures = []
meshes = {}
for part in PARTS:
    mesh = asset_library.load_asset(f"{MESH_PATH}/SM_V08_{part}")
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
        failures.append(f"{part} missing materials {missing_materials}")

collision = asset_library.load_asset(COLLISION)
if not isinstance(collision, unreal.StaticMesh):
    failures.append("missing collision mesh")
    collision_triangles = None
else:
    collision_triangles = collision.get_num_triangles(0)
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
        if mesh and "V08_CompactCar" in mesh.get_path_name():
            bound_meshes[component.get_name()] = mesh.get_path_name()
    if len(bound_meshes) < 12:
        failures.append(f"Blueprint bound mesh count {len(bound_meshes)}")

level_exists = asset_library.does_asset_exist(LEVEL)
if not level_exists:
    failures.append("missing preview level")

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

result = {
    "status": "PASS" if not failures else "FAIL",
    "failures": failures,
    "meshes": meshes,
    "collisionTriangles": collision_triangles,
    "blueprint": BLUEPRINT,
    "boundMeshes": bound_meshes,
    "profile": profile_data,
    "physics": PHYSICS,
    "previewLevel": LEVEL,
    "previewLevelExists": level_exists,
}
OUTPUT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V08_UE_FINAL_VERIFY={OUTPUT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
