import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
V05_DIR = TASK_ROOT / "02_车辆资产" / "V05_跑车"
REPORT = V05_DIR / "06_交接资料" / "V05_UE预览检查.json"

ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V05_SportsCar"
LEVEL_PATH = f"{ASSET_ROOT}/L_V05_SportsCarPreview"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05"

asset_library = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

if asset_library.does_asset_exist(LEVEL_PATH):
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")
    for actor in list(actor_subsystem.get_all_level_actors()):
        actor_subsystem.destroy_actor(actor)
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

blueprint = asset_library.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError("BP_Vehicle_V05 missing")
generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
vehicle = actor_subsystem.spawn_actor_from_class(
    generated_class,
    unreal.Vector(0.0, 0.0, 2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
vehicle.set_actor_label("V05_VehiclePreview")

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, -2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
floor.set_actor_label("V05_PreviewFloor")
floor.static_mesh_component.set_static_mesh(
    asset_library.load_asset("/Engine/BasicShapes/Plane.Plane")
)
floor.set_actor_scale3d(unreal.Vector(14.0, 14.0, 1.0))
floor.static_mesh_component.set_mobility(
    unreal.ComponentMobility.STATIC
)

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 500.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("V05_PreviewSkyLight")
sky_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)
sky_light.light_component.set_intensity(1.5)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V05_PreviewKeyLight")
key_light.light_component.set_intensity(16.0)
key_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)

camera_location = unreal.Vector(720.0, 680.0, 330.0)
camera_target = unreal.Vector(-40.0, 0.0, 78.0)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor,
    camera_location,
    unreal.MathLibrary.find_look_at_rotation(
        camera_location,
        camera_target,
    ),
)
camera.set_actor_label("V05_PreviewCamera")
camera.camera_component.set_field_of_view(48.0)

if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

components = []
empty_material_slots = []
for component in vehicle.get_components_by_class(
    unreal.StaticMeshComponent
):
    mesh = component.get_editor_property("static_mesh")
    materials = []
    if mesh:
        for index in range(component.get_num_materials()):
            material = component.get_material(index)
            materials.append(
                material.get_path_name() if material else None
            )
            if material is None:
                empty_material_slots.append(
                    f"{component.get_name()}:{index}"
                )
    components.append(
        {
            "name": component.get_name(),
            "mesh": mesh.get_path_name() if mesh else None,
            "visible": component.is_visible(),
            "materials": materials,
        }
    )

vehicle_components = [
    item
    for item in components
    if item["mesh"] and "V05_SportsCar" in item["mesh"]
]
visual_empty_material_slots = [
    slot
    for slot in empty_material_slots
    if not slot.startswith("VehicleRoot:")
]
result = {
    "status": (
        "PASS"
        if (
            len(vehicle_components) >= 12
            and not visual_empty_material_slots
            and all(
                component.get("visible")
                for component in components
                if component.get("mesh")
                and "/Meshes/" in component.get("mesh", "")
                and "V05_SportsCar" in component.get("mesh", "")
            )
        )
        else "FAIL"
    ),
    "level": LEVEL_PATH,
    "blueprint": BLUEPRINT_PATH,
    "vehicleComponents": len(vehicle_components),
    "emptyMaterialSlots": visual_empty_material_slots,
    "allVisualComponentsVisible": all(
        component.get("visible")
        for component in components
        if component.get("mesh")
        and "/Meshes/" in component.get("mesh", "")
        and "V05_SportsCar" in component.get("mesh", "")
    ),
    "components": components,
    "cameraLocation": [
        camera_location.x,
        camera_location.y,
        camera_location.z,
    ],
    "cameraTarget": [
        camera_target.x,
        camera_target.y,
        camera_target.z,
    ],
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V05_UE_PREVIEW={REPORT}")

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
