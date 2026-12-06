"""Rebuild V01 meshes, Blueprint/profile bindings, PBR instances, and LODs."""

import os
import runpy


TOOL_DIR = os.path.dirname(os.path.abspath(__file__))

for script_name in (
    "import_v01.py",
    "build_v01_assets.py",
    "build_v01_material_instances.py",
):
    runpy.run_path(
        os.path.join(TOOL_DIR, script_name),
        run_name="__main__",
    )
