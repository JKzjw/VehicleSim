import json
from pathlib import Path

import unreal


PROJECT = Path(r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B")
S01_DIR = PROJECT / "03_场景资产" / "S01_地下车库"
REPORT = S01_DIR / "07_交接资料" / "S01_UE关卡检查.json"
BASE_PATH = "/Game/VehicleSim/Art/Scenes/S01_Garage"
LEVEL_PATH = f"{BASE_PATH}/L_S01_Garage"
MESH_PATH = f"{BASE_PATH}/Meshes/SM_S01_Garage"
COLLISION_PATH = f"{BASE_PATH}/Collision/SM_S01_Collision"

asset_library = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
editor_subsystem = unreal.get_editor_subsystem(
    unreal.UnrealEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)

if asset_library.does_asset_exist(LEVEL_PATH):
    level_subsystem.load_level(LEVEL_PATH)
else:
    if not level_subsystem.new_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to create {LEVEL_PATH}")

for actor in list(actor_subsystem.get_all_level_actors()):
    if actor.get_actor_label().startswith("S01_"):
        actor_subsystem.destroy_actor(actor)

visual_mesh = asset_library.load_asset(MESH_PATH)
collision_mesh = asset_library.load_asset(COLLISION_PATH)
if not isinstance(visual_mesh, unreal.StaticMesh):
    raise RuntimeError("S01 visual mesh missing")
if not isinstance(collision_mesh, unreal.StaticMesh):
    raise RuntimeError("S01 collision mesh missing")

visual_actor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
visual_actor.set_actor_label("S01_Visual")
visual_actor.static_mesh_component.set_static_mesh(visual_mesh)
visual_actor.static_mesh_component.set_collision_profile_name(
    unreal.Name("NoCollision")
)
visual_actor.static_mesh_component.set_mobility(
    unreal.ComponentMobility.STATIC
)

collision_actor = actor_subsystem.spawn_actor_from_class(
    unreal.StaticMeshActor,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
collision_actor.set_actor_label("S01_Collision")
collision_actor.static_mesh_component.set_static_mesh(collision_mesh)
collision_actor.static_mesh_component.set_collision_profile_name(
    unreal.Name("BlockAll")
)
collision_actor.static_mesh_component.set_mobility(
    unreal.ComponentMobility.STATIC
)
collision_actor.set_actor_hidden_in_game(True)

spawn_records = []
for label, location in (
    ("S01_Spawn_Vehicle_A", unreal.Vector(0.0, 0.0, 30.0)),
    ("S01_Spawn_Vehicle_B", unreal.Vector(400.0, 0.0, 30.0)),
):
    spawn = actor_subsystem.spawn_actor_from_class(
        unreal.PlayerStart,
        location,
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    spawn.set_actor_label(label)
    spawn_records.append(
        {
            "label": label,
            "location": [location.x, location.y, location.z],
        }
    )

camera_specs = (
    ("S01_Camera_Overview", (320.0, 0.0, 200.0), (-550.0, 0.0, 90.0), 45.0),
    ("S01_Camera_Front", (80.0, 0.0, 155.0), (-600.0, 0.0, 95.0), 36.0),
    ("S01_Camera_Side", (50.0, 350.0, 160.0), (-600.0, 0.0, 95.0), 45.0),
    ("S01_Camera_Reverse", (50.0, -350.0, 160.0), (-600.0, 0.0, 95.0), 45.0),
    ("S01_Camera_CollisionTest", (80.0, -200.0, 155.0), (-600.0, 100.0, 55.0), 45.0),
)
camera_records = []
for label, location_tuple, target_tuple, fov in camera_specs:
    location = unreal.Vector(*location_tuple)
    target = unreal.Vector(*target_tuple)
    rotation = unreal.MathLibrary.find_look_at_rotation(location, target)
    camera = actor_subsystem.spawn_actor_from_class(
        unreal.CameraActor,
        location,
        rotation,
    )
    camera.set_actor_label(label)
    camera.camera_component.set_field_of_view(fov)
    camera_records.append(
        {
            "label": label,
            "location": list(location_tuple),
            "target": list(target_tuple),
            "fov": fov,
        }
    )

sky_light = actor_subsystem.spawn_actor_from_class(
    unreal.SkyLight,
    unreal.Vector(0.0, 0.0, 250.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
sky_light.set_actor_label("S01_SkyLight")
sky_light.light_component.set_intensity(0.8)
sky_light.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)

directional = actor_subsystem.spawn_actor_from_class(
    unreal.DirectionalLight,
    unreal.Vector(0.0, 0.0, 600.0),
    unreal.Rotator(-35.0, -20.0, 0.0),
)
directional.set_actor_label("S01_DirectionalLight")
directional.light_component.set_intensity(5.0)
directional.light_component.set_mobility(
    unreal.ComponentMobility.MOVABLE
)

height_fog = actor_subsystem.spawn_actor_from_class(
    unreal.ExponentialHeightFog,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
height_fog.set_actor_label("S01_HeightFog")

post_process = actor_subsystem.spawn_actor_from_class(
    unreal.PostProcessVolume,
    unreal.Vector(0.0, 0.0, 0.0),
    unreal.Rotator(0.0, 0.0, 0.0),
)
post_process.set_actor_label("S01_PostProcess")
try:
    post_process.set_editor_property("unbound", True)
except Exception:
    pass

if not level_subsystem.save_current_level():
    raise RuntimeError(f"Unable to save {LEVEL_PATH}")

visual_materials = []
for index in range(visual_actor.static_mesh_component.get_num_materials()):
    material = visual_actor.static_mesh_component.get_material(index)
    visual_materials.append(
        material.get_path_name() if material else None
    )

collision_materials = []
for index in range(collision_actor.static_mesh_component.get_num_materials()):
    material = collision_actor.static_mesh_component.get_material(index)
    collision_materials.append(
        material.get_path_name() if material else None
    )

result = {
    "status": (
        "PASS"
        if len(spawn_records) == 2
        and len(camera_records) == 5
        and visual_materials
        and all(visual_materials)
        and collision_materials
        and all(collision_materials)
        else "FAIL"
    ),
    "level": LEVEL_PATH,
    "visualMesh": MESH_PATH,
    "collisionMesh": COLLISION_PATH,
    "spawns": spawn_records,
    "cameras": camera_records,
    "visualMaterials": visual_materials,
    "collisionMaterials": collision_materials,
    "lighting": [
        "S01_SkyLight",
        "S01_DirectionalLight",
        "S01_HeightFog",
        "S01_PostProcess",
    ],
}
REPORT.write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
unreal.log(f"S01_UE_LEVEL={REPORT}")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
