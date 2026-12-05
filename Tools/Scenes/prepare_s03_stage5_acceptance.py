"""Load S03 and place the temporary A-side acceptance runner."""

import unreal


LEVEL_PATH = "/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
RUNNER_PATH = "/Script/VehicleSim.VehicleS03Stage5AcceptanceRunner"
RUNNER_TAG = unreal.Name("A_Stage5AcceptanceRunner")


def main():
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not level_subsystem.load_level(LEVEL_PATH):
        raise RuntimeError(f"Unable to load {LEVEL_PATH}")

    for actor in actor_subsystem.get_all_level_actors():
        if RUNNER_TAG in actor.get_editor_property("tags"):
            actor_subsystem.destroy_actor(actor)

    runner_class = unreal.load_class(None, RUNNER_PATH)
    if runner_class is None:
        raise RuntimeError(f"Unable to load {RUNNER_PATH}")
    runner = actor_subsystem.spawn_actor_from_class(
        runner_class,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if runner is None:
        raise RuntimeError("Unable to spawn Stage 5 acceptance runner")
    runner.set_actor_label("A_Stage5AcceptanceRunner")
    runner.set_editor_property("tags", [RUNNER_TAG])
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.log(f"S03_STAGE5_PREPARE: loaded={LEVEL_PATH} runner={runner.get_path_name()}")
    level_subsystem.editor_request_begin_play()


main()
