# A Source-only Delivery

分支：`source/a-v01-v02-v03-s01-s02`  
日期：2026-12-08

## 已包含

| 编号 | 模型 | 许可 | 主要文件 |
|---|---|---|---|
| V01 | 2008 Baird Silver Coronet Taxicab | CC BY 4.0 | GLB 1K + 21 张嵌入贴图 |
| V02 | Volkswagen Golf GTI 2025 Rigged | 课程内部非商用 | GLB + 58 张贴图 |
| V03 | Chevy Impala Rigged | CC BY 4.0 | FBX + 19 张贴图 |
| S01 | Basement Parking Garage | Free Standard | ZIP + Blend + 18 张贴图 |
| S02 | City Scene | Free Standard | ZIP + GLB + 14 张贴图 |

## 已验证

- 三个车辆文件均已完整落盘并能在 Blender 中导入。
- V01：63 Mesh、6 材质、21 嵌入贴图。
- V02：168 Mesh、53 材质、52 动作。
- V03：48 Mesh、1 Armature、13 骨骼。
- S01/S02 的对象、贴图和材质已完成基础审计。

## 缺失项

- V01 没有 DAE/Blend；通用 Mesh 名称和 Pivot 需要重建。
- V02 没有独立 Hood/Hood 动作；方向盘和车轮层级待确认；仅有 GLB。
- V03 的比例、静态拆分和 Trunk 控制待确认；仅有 FBX。
- S01 的同名纹理条目、无关隐藏车辆和门需要清理。
- S02 没有可编辑 Blend，场景范围偏小。
- 正式 Blueprint、PhysicsProfile、LOD、碰撞代理、UE 材质和最终截图按指令未制作。

## 文件完整性

- 每个资产目录包含 `SOURCE.md`、`manifest.json` 和 `SHA256SUMS.txt`。
- 车辆目录额外包含 `AUDIT.json`。
- 根级 `source_manifest.json` 和 `SHA256SUMS.txt` 提供汇总与完整性校验。
- 所有受支持的大文件通过 Git LFS 跟踪。

