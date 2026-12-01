import json
import os

import unreal


report = {
    "engineVersion": unreal.SystemLibrary.get_engine_version(),
    "projectContentDir": unreal.Paths.project_content_dir(),
    "projectSavedDir": unreal.Paths.project_saved_dir(),
    "pythonPluginLoaded": hasattr(unreal, "AssetImportTask"),
}

report_path = os.path.join(
    unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()),
    "V04",
    "healthcheck.json",
)
os.makedirs(os.path.dirname(report_path), exist_ok=True)
with open(report_path, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)

unreal.log("V04_HEALTHCHECK=" + json.dumps(report, ensure_ascii=False))
