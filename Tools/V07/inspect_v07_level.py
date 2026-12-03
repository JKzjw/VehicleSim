import json
import os

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Vehicles/V07_Wagon/L_V07_WagonPreview"
REPORT_PATH = os.path.join(
    unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()
    ),
    "V07",
    "level_inspection.json",
)

level_subsystem = unreal.get_editor_subsystem(
    unreal.LevelEditorSubsystem
)
actor_subsystem = unreal.get_editor_subsystem(
    unreal.EditorActorSubsystem
)
if not level_subsystem.load_level(LEVEL_PATH):
    raise RuntimeError(f"Unable to load {LEVEL_PATH}")

actors = []
for actor in actor_subsystem.get_all_level_actors():
    item = {
        "label": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "location": [
            actor.get_actor_location().x,
            actor.get_actor_location().y,
            actor.get_actor_location().z,
        ],
        "actorScale": [
            actor.get_actor_scale3d().x,
            actor.get_actor_scale3d().y,
            actor.get_actor_scale3d().z,
        ],
    }
    if isinstance(actor, unreal.StaticMeshActor):
        component = actor.static_mesh_component
        mesh = component.static_mesh
        bounds_origin, bounds_extent = actor.get_actor_bounds(False)
        item["mesh"] = mesh.get_path_name() if mesh else None
        item["visible"] = component.is_visible()
        item["hiddenInGame"] = component.get_editor_property("hidden_in_game")
        item["boundsOrigin"] = [
            bounds_origin.x,
            bounds_origin.y,
            bounds_origin.z,
        ]
        item["boundsExtent"] = [
            bounds_extent.x,
            bounds_extent.y,
            bounds_extent.z,
        ]
    actors.append(item)

report = {
    "level": LEVEL_PATH,
    "cameraLookAtDoc": str(
        unreal.MathLibrary.find_look_at_rotation.__doc__
    ),
    "actorCount": len(actors),
    "actors": actors,
}
os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
with open(REPORT_PATH, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
unreal.log("V07_LEVEL_INSPECT_OK=" + REPORT_PATH)

if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
