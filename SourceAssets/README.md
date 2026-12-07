# A Source Assets

分支：`source/a-v02-v03-s01-s02`  
日期：2026-12-07  
用途：向 B 提供原始模型、场景工程、原始贴图、来源和许可证据

## 当前内容

| 编号 | 名称 | 源资产状态 | 许可状态 |
|---|---|---|---|
| V02 | Volkswagen Golf GTI 2025 Rigged | 尚未下载完成 | 仅限课程内部、非商用、非公开；部件结构待确认 |
| V03 | Chevy Impala *Rigged* By Frigon Tech | 尚未下载完成 | CC BY 4.0；部件是否为独立静态 Mesh 待确认 |
| S01 | Basement Parking Garage Environment Underground | 已归档 | Sketchfab Free Standard |
| S02 | City Scene | 已归档 | Sketchfab Free Standard |

## 规则

- 本分支只包含 source-only 内容。
- 不包含本次正式制作的 Blueprint、PhysicsProfile、LOD、碰撞代理、UE 材质和最终截图。
- 原始 ZIP 保持不变，解包工程和贴图用于直接检查。
- 原始资产不得在公开仓库或公开链接中单独分发。
- 正式制作、清理、导入和验收由 B 按 V04～V07/S03 流程统一完成。

## 缺失项

- V02、V03 原始包尚未下载完成。
- S01 原始 ZIP 有两条同名纹理条目；解包副本将第二条保存为 `.duplicate-2`。
- S02 只有 GLB，没有可编辑 Blend；模型是小型街角，不是完整城市道路。
- 所有资产的完整 SHA-256 见各目录 `SHA256SUMS.txt` 和 `manifest.json`。
