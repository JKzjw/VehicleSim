# V01 Sedan 模型署名

模型：**Tozzo '98 - Low poly model**  
作者：**Daniel Zhabotinsky**（Sketchfab `@DanielZhabotinsky`）  
来源：[Sketchfab 模型页面](https://sketchfab.com/3d-models/tozzo-98-low-poly-model-d43bb748da364af2b3f0a9348365f0fb)  
许可证：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 署名文字

> “Tozzo '98 - Low poly model” by Daniel Zhabotinsky, licensed CC BY 4.0, via Sketchfab. Modified for VehicleSim.

## 本项目的修改

- 将模型尺寸统一为米，并整理为 Unreal 的 X 正车头、Y 正车辆右侧、Z 正上方向。
- 将源车身壳体拆分为四门、引擎盖和后备箱，并保留独立四轮和方向盘。
- 为所有运动部件建立铰链、轮毂和转向柱枢轴。
- 重新生成 BaseColor、Normal 和 ORM 贴图，并使用项目共享车辆母材质实例。
- 为 12 个可见部件生成 LOD1 和 LOD2。
- 建立低面数碰撞代理。
- 导入 Unreal Engine 5.8.4，建立 `BP_Vehicle_V01`、车辆 Profile、物理 Profile 和注册表引用。

原始模型包已下载并归档，文件 SHA-256 为：

```text
A85ACEA91619217F06FA309E99FE675A722326F8846814677D5C304C04770910
```
