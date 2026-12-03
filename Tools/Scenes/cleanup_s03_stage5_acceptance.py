"""Remove the temporary S03 Stage 5 acceptance runner."""

import unreal


RUNNER_TAG = unreal.Name("A_Stage5AcceptanceRunner")


def main():
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in actor_subsystem.get_all_level_actors():
        if RUNNER_TAG in actor.get_editor_property("tags"):
            actor_subsystem.destroy_actor(actor)
            removed += 1
    unreal.log(f"S03_STAGE5_CLEANUP: removed={removed}")


main()
