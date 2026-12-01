import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
OUTPUT_PATH = r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\03_场景资产\S03_车辆展厅\07_交接资料\UE场景运行检查.json"

editor_asset = unreal.EditorAssetLibrary
level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

report = {"levelPath": LEVEL_PATH, "actors": []}
for actor in actor_subsystem.get_all_level_actors():
    label = actor.get_actor_label()
    if not label.startswith("S03_"):
        continue
    item = {
        "label": label,
        "class": actor.get_class().get_name(),
    }
    try:
        origin, extent = actor.get_actor_bounds(False)
        item["boundsOriginCm"] = [
            round(float(origin.x), 3),
            round(float(origin.y), 3),
            round(float(origin.z), 3),
        ]
        item["boundsExtentCm"] = [
            round(float(extent.x), 3),
            round(float(extent.y), 3),
            round(float(extent.z), 3),
        ]
    except Exception as error:
        item["boundsError"] = str(error)
    if isinstance(actor, unreal.StaticMeshActor):
        mesh = actor.static_mesh_component.static_mesh
        item["staticMesh"] = mesh.get_path_name() if mesh else None
        item["materialSlots"] = mesh.get_num_sections(0) if mesh else 0
        item["lodCount"] = mesh.get_num_lods() if mesh else 0
        item["triangles"] = mesh.get_num_triangles(0) if mesh else 0
        item["vertices"] = mesh.get_num_vertices(0) if mesh else 0
        component = actor.static_mesh_component
        try:
            item["componentVisible"] = bool(component.is_visible())
        except Exception as error:
            item["componentVisibleError"] = str(error)
        try:
            item["hiddenInGame"] = bool(
                component.get_editor_property("hidden_in_game")
            )
        except Exception as error:
            item["hiddenInGameError"] = str(error)
    report["actors"].append(item)

room_mesh = editor_asset.load_asset(
    "/Game/VehicleSim/Art/Scenes/S03_Showroom/Meshes/SM_S03_Showroom"
)
if isinstance(room_mesh, unreal.StaticMesh):
    box = room_mesh.get_bounding_box()
    report["roomMeshBounds"] = {
        "min": [round(float(v), 3) for v in (box.min.x, box.min.y, box.min.z)],
        "max": [round(float(v), 3) for v in (box.max.x, box.max.y, box.max.z)],
    }
    report["roomMeshMaterials"] = [
        room_mesh.get_material(index).get_path_name()
        for index in range(room_mesh.get_num_sections(0))
        if room_mesh.get_material(index)
    ]

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("S03_UNREAL_INSPECT_OK=" + OUTPUT_PATH)
