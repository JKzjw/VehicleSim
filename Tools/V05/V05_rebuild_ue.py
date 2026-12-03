import os

import unreal


TOOL_DIR = os.path.dirname(os.path.abspath(__file__))

for filename in ("V05_import_ue.py", "V05_build_ue_materials.py"):
    path = os.path.join(TOOL_DIR, filename)
    with open(path, "r", encoding="utf-8") as handle:
        exec(compile(handle.read(), path, "exec"), {"__name__": "__main__"})

unreal.SystemLibrary.quit_editor()
