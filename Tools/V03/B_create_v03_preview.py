import json
from pathlib import Path

import unreal


TASK_ROOT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
ASSET_ROOT = "/Game/VehicleSim/Art/Vehicles/V03_Hatchback"
LEVEL_PATH = f"{ASSET_ROOT}/L_V03_HatchbackPreview"
BLUEPRINT_PATH = "/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03"
REPORT = (
    TASK_ROOT
    / "02_车辆资产"
    / "V03_掀背车"
    / "06_交接资料"
    / "V03_UE预览检查.json"
)

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(
    unreal.UnrealEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

editor_asset.make_directory(ASSET_ROOT)
if editor_asset.does_asset_exist(LEVEL_PATH):
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

for actor in list(actor_subsystem.get_all_level_actors()):
    if actor.get_actor_label().startswith("V03_"):
        actor_subsystem.destroy_actor(actor)

blueprint = editor_asset.load_asset(BLUEPRINT_PATH)
if not isinstance(blueprint, unreal.Blueprint):
    raise RuntimeError("BP_Vehicle_V03 missing")
generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
vehicle = actor_subsystem.spawn_actor_from_class(
    generated_class,
    unreal.Vector(0.0, 0.0, 2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
vehicle.set_actor_label("V03_VehiclePreview")

floor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, -2.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
floor.set_actor_label("V03_PreviewFloor")
floor.static_mesh_component.set_static_mesh(
    editor_asset.load_asset("/Engine/BasicShapes/Plane.Plane")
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
sky_light.set_actor_label("V03_PreviewSkyLight")
sky_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)
sky_light.light_component.set_intensity(1.5)

key_light = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 800.0),
    unreal.Rotator(-35.0, -30.0, 0.0),
)
key_light.set_actor_label("V03_PreviewKeyLight")
key_light.light_component.set_intensity(16.0)
key_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)

camera_location = unreal.Vector(700.0, 650.0, 310.0)
camera_target = unreal.Vector(-30.0, 0.0, 75.0)
camera = actor_subsystem.spawn_actor_from_class(
    unreal.CameraActor,
    camera_location,
    unreal.MathLibrary.find_look_at_rotation(
        camera_location,
        camera_target,
    ),
)
camera.set_actor_label("V03_PreviewCamera")
camera.camera_component.set_field_of_view(46.0)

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

v03_components = [
    item
    for item in components
    if item["mesh"]
    and "V03_Hatchback" in item["mesh"]
    and "/Meshes/" in item["mesh"]
]
all_v03_components = [
    item
    for item in components
    if item["mesh"] and "V03_Hatchback" in item["mesh"]
]
result = {
    "status": (
        "PASS"
        if len(v03_components) == 12 and not empty_material_slots
        else "FAIL"
    ),
    "level": LEVEL_PATH,
    "blueprint": BLUEPRINT_PATH,
    "componentCount": len(v03_components),
    "allV03ComponentCount": len(all_v03_components),
    "emptyMaterialSlots": empty_material_slots,
    "components": components,
}
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"V03_UNREAL_PREVIEW={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
