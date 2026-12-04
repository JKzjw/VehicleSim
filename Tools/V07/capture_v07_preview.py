import json
import os
import time

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon/L_V07_WagonPreview"
RENDER_PATH = (
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\02_车辆资产\V07_旅行车\05_渲染\V07_UE_静态预览_2026-12-01.png"
)
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V07",
    "preview_capture.json",
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
editor_subsystem = unreal.get_editor_subsystem(
    unreal.UnrealEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = {
    actor.get_actor_label(): actor
    for actor in actor_subsystem.get_all_level_actors()
}
capture = actors.get("V07_PreviewCapture")
if not isinstance(capture, unreal.SceneCapture2D):
    raise RuntimeError("V07_PreviewCapture is missing")

part_labels = (
    "V07_Body",
    "V07_Door_FL",
    "V07_Door_FR",
    "V07_Door_RL",
    "V07_Door_RR",
    "V07_Hood",
    "V07_Trunk",
    "V07_Wheel_FL",
    "V07_Wheel_FR",
    "V07_Wheel_RL",
    "V07_Wheel_RR",
)
for label in part_labels:
    actor = actors.get(label)
    if not isinstance(actor, unreal.StaticMeshActor):
        raise RuntimeError(f"{label} is missing")
    component = actor.static_mesh_component
    mesh = component.static_mesh
    component.set_editor_property("reverse_culling", False)
    for index in range(component.get_num_materials()):
        component.set_material(index, mesh.get_material(index))

master_paths = (
    "/Game/VehicleSim/Art/Materials/MM_VehiclePaint",
    "/Game/VehicleSim/Art/Materials/MM_VehicleGlass",
    "/Game/VehicleSim/Art/Materials/MM_VehicleMetal",
    "/Game/VehicleSim/Art/Materials/MM_VehicleRubber",
    "/Game/VehicleSim/Art/Materials/MM_VehicleInterior",
    "/Game/VehicleSim/Art/Materials/MM_VehicleLights",
)
for master_path in master_paths:
    master = unreal.EditorAssetLibrary.load_asset(master_path)
    if master:
        unreal.MaterialEditingLibrary.recompile_material(master)

render_target = unreal.RenderingLibrary.create_render_target2d(
    editor_subsystem.get_editor_world(),
    1600,
    900,
    unreal.TextureRenderTargetFormat.RTF_RGBA8,
)
capture.capture_component2d.texture_target = render_target
for _ in range(4):
    capture.capture_component2d.capture_scene()
    time.sleep(2.0)

os.makedirs(os.path.dirname(RENDER_PATH), exist_ok=True)
unreal.RenderingLibrary.export_render_target(
    editor_subsystem.get_editor_world(),
    render_target,
    os.path.dirname(RENDER_PATH),
    os.path.basename(RENDER_PATH),
)
report = {
    "status": "PASS" if os.path.isfile(RENDER_PATH) else "FAIL",
    "level": LEVEL_PATH,
    "cameraLocation": [
        capture.get_actor_location().x,
        capture.get_actor_location().y,
        capture.get_actor_location().z,
    ],
    "cameraRotation": [
        capture.get_actor_rotation().pitch,
        capture.get_actor_rotation().yaw,
        capture.get_actor_rotation().roll,
    ],
    "actorCount": len(actors),
    "renderPath": RENDER_PATH,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V07_UNREAL_CAPTURE_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
