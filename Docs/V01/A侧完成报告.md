# V01 Sedan A 侧完成报告

日期：2026-12-06  
引擎：Unreal Engine 5.8.4  
DCC：Blender 4.2.23 LTS

## 最终状态

```text
A_SIDE_PASS
资产总状态：PENDING_REVIEW
```

## 本轮修复

- 修正 Blender FBX 变换应用，确保四轮导入后位于正确轮毂位置。
- 将车轮最低接地点校正到 `Z=0`。
- 按最终 `Y 正 = 车辆右侧` 重新命名左右车门和车轮。
- 清理右侧车门拆分跨轴泄漏，四门边界恢复到各自一侧。
- 重新计算门铰链、引擎盖、后备箱、方向盘和轮毂枢轴。
- 重新导入 13 个 UE 静态网格和碰撞代理。
- 将 8 个直接材质替换为共享母材质的 Material Instance。
- 导入 22 张 BaseColor/Normal/ORM，正确配置 sRGB 和压缩类型。
- 为 12 个可见网格安装 LOD1/LOD2。
- 重建车型 Profile、物理 Profile 和共享注册表。
- 生成关闭/打开状态 Blender 检查渲染。

## 验证

```text
V01_VERIFY: status=PASS failures=[]
V01_COMPLETE_VERIFY: status=A_SIDE_PASS failures=[]
V01_PART_CONTROL_TEST: status=PASS failures=[]
```

验证覆盖：

- 12/12 部件层级和网格。
- 11 个运动枢轴位置。
- 8 个材质实例及母材质关系。
- 22 张 PBR 纹理的颜色空间。
- 12/12 网格三级 LOD。
- 碰撞代理简单碰撞。
- V01 车型 Profile、物理 Profile 和注册表。
- 关闭/打开检查渲染存在且哈希不同。
- 四门、引擎盖、后备箱和方向盘通过统一接口打开到 1.0，旋转角度分别为 `62/62/58/58/58/58/180°`，重置后全部恢复为 0。

## 验收边界

- `PENDING_REVIEW` 表示 A 侧接入完成，不等于三人联合 `PASS`。
- 正式 Chaos 参数和碰撞通道由 C 复核。
- LOD、材质、门框和内饰厚度由 B 做最终视觉确认。
- 方向盘 LOD2 为 34 三角面，占其 LOD0 的 15.18%，略高于 10% 目标。
- Unreal SceneCapture2D 在当前无界面运行中输出黑帧，已在 Manifest 中作为环境限制记录。
