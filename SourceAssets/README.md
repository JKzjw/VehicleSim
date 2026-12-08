# A Source Assets

分支：`source/a-v01-v02-v03-s01-s02`  
日期：2026-12-08  
用途：向 B 提供原始模型、场景工程、原始贴图、来源和许可证据

## 当前内容

| 编号 | 名称 | 源资产状态 | 许可状态 |
|---|---|---|---|
| V01 | 2008 Baird Silver Coronet Taxicab | GLB 1K、21 张嵌入贴图 | CC BY 4.0 |
| V02 | Volkswagen Golf GTI 2025 Rigged | GLB、58 张贴图 | 仅课程私有使用 |
| V03 | Chevy Impala Rigged | FBX、19 张贴图、13 骨骼 | CC BY 4.0 |
| S01 | Basement Parking Garage | ZIP、Blend、18 张贴图 | Sketchfab Free Standard |
| S02 | City Scene | ZIP、GLB、14 张贴图 | Sketchfab Free Standard |

## 规则

- 本分支只包含 source-only 内容。
- 不包含本次正式制作的 Blueprint、PhysicsProfile、LOD、碰撞代理、UE 材质和最终截图。
- 原始 ZIP 保持不变，解包工程和贴图用于直接检查。
- 原始资产不得在公开仓库或公开链接中单独分发。
- 正式制作、清理、导入和验收由 B 按 V04～V07/S03 流程统一完成。

## 已知源文件问题

- V01 只有 GLB 1K，没有 DAE/Blend；多数 Mesh 名为 `defaultMaterial`。
- V02 未发现独立 Hood 对象和 Hood 动作；方向盘与车轮层级待确认。
- V03 是单 Armature 蒙皮 Rig；比例异常，未发现明确 Trunk 骨骼。
- S01 ZIP 有同名纹理条目；包含隐藏的无关车辆和门内容。
- S02 没有可编辑 Blend，是小街角而不是完整城市道路。

每个资产的完整对象审计、SHA-256、来源和缺失项见对应目录。

