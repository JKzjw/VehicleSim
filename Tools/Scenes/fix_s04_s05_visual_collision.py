"""Persist NoCollision on S04/S05 visual StaticMeshActors."""

import unreal


LEVELS = (
    (
        "/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge",
        {"S04_Visual", "S04_Visual_2"},
    ),
    (
        "/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack",
        {"S05_Visual"},
    ),
)

LEVEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ACTOR_SUBSYSTEM = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

for level_path, labels in LEVELS:
    if not LEVEL_SUBSYSTEM.load_level(level_path):
        raise RuntimeError(f"Unable to load {level_path}")
    changed = []
    for actor in ACTOR_SUBSYSTEM.get_all_level_actors():
        if actor.get_actor_label() not in labels:
            continue
        if not isinstance(actor, unreal.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        actor.modify()
        component.modify()
        component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        component.set_collision_profile_name("NoCollision")
        component.set_editor_property("cast_shadow", True)
        changed.append(actor.get_actor_label())
    if set(changed) != labels:
        raise RuntimeError(
            f"{level_path} visual actors missing: "
            f"found={sorted(changed)}, expected={sorted(labels)}"
        )
    if not LEVEL_SUBSYSTEM.save_current_level():
        raise RuntimeError(f"Unable to save {level_path}")
    unreal.log(f"{level_path}_VISUAL_COLLISION_FIX_OK={changed}")

unreal.log("B_S04_S05_VISUAL_COLLISION_FIX_ALL_OK")
if "-QuitAfterPythonScript" in unreal.SystemLibrary.get_command_line():
    unreal.SystemLibrary.quit_editor()
