# V05 Unreal Pipeline

## 资产入口

- Blender：`02_车辆资产/V05_跑车/02_Blender工程/V05_SportsCar.blend`
- FBX：`02_车辆资产/V05_跑车/04_导出/UnrealParts`
- UE 路径：`/Game/VehicleSim/Art/Vehicles/V05_SportsCar`
- 预览关卡：`/Game/VehicleSim/Art/Vehicles/V05_SportsCar/L_V05_SportsCarPreview`

## 脚本

- `V05_build.py`：从源 Blend 建立部件、LOD、碰撞、灯光和渲染。
- `V05_export_unreal.py`：导出 9 个主体、18 个 LOD 和 1 个碰撞 FBX。
- `V05_verify_fbx_readback.py`：逐个重新导入 FBX，校验面数和材质槽。
- `V05_import_ue.py`：导入 UE 网格、LOD 和碰撞。
- `V05_build_ue_materials.py`：导入纹理、创建材质实例并绑定所有槽。
- `V05_verify_ue.py`：检查 LOD、碰撞、材质和尺寸。
- `V05_create_ue_preview.py`：创建 V05 预览关卡并导出静态预览。
- `V05_finalize.py`：生成 Manifest、交接说明和 SHA-256 清单。

## UE 5.8.4 命令基线

Windows Codex 沙箱执行时使用：

```text
-unattended -nosplash -NoEOS -NoZenAutoLaunch
-DDC-ForceMemoryCache
-ShaderWorkingDir=<project>/Saved/ShaderWorkingDir
```

正常桌面用户直接通过项目快捷方式打开时，不要求使用上述全部兼容参数。
