# V01 Sedan

模型：2008 Baird Silver Coronet Taxicab  
作者：Andrew Duong  
来源：https://sketchfab.com/3d-models/2008-baird-silver-coronet-taxicab-d4c035d5857f4b49baf2ee27f7051a16  
许可：Creative Commons Attribution 4.0  
许可地址：https://creativecommons.org/licenses/by/4.0/

## 已下载格式

- 原始模型：`01_Original/2008_baird_silver_coronet_taxicab.glb`
- 下载选项：GLB 1K，13,543,788 字节
- 嵌入贴图：21 张，已无损提取至 `03_Textures/`
- 贴图映射：`03_Textures/embedded_texture_map.json`

## 本地审计

- 111 个节点、63 个 Mesh、6 个材质、21 张嵌入贴图。
- 无骨骼和动画。
- 页面说明 Doors、Hood and trunk、Steering Wheel、Wheels 是独立部分。
- GLB 中扇区父级保留 `Taxi`、`SilverCoronet`、`Steeringwheel` 等名称，但多数现实 Mesh 名为 `defaultMaterial`。

## 待 B 处理

- 按几何位置和父子层级把 63 个 Mesh 映射为车身、四门、Hood、Trunk、四轮、方向盘、玻璃和出租车附件。
- 确认真实门铰链、Hood/Trunk 铰链和轮心。
- 检查 GLB 根变换和单位；当前 Blender 包围值不能直接当作米制尺寸。
- 没有 DAE 原始包或可编辑 Blender 工程。
