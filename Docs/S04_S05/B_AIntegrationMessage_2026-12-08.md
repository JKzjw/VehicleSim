# 给 A/C：S04/S05 A 集成复验结果

已独立复验 A 分支：
`feat/a-s04-s05-scene-integration@417afe1`。

## A 侧复验结论

`A SCENE DATA / REGISTRATION = PASS`

- 注册表包含 `S03`、`S04`、`S05`。
- `DA_SceneProfile_S04` 和 `DA_SceneProfile_S05` 均可加载。
- 两份 Profile 的户外类型、负责人 B、Level 引用、双出生点、
  `PendingReview` 和启用状态均正确。
- S04 连续加载两次：35 Actor、5 摄像机，结果一致。
- S05 连续加载两次：24 Actor、5 摄像机，结果一致。
- 两关双 `PlayerStart` 与标签均正确，视觉体均为 `NoCollision`。
- 本机 Unity Build 成功；报告：
  `B_S04_S05_A_Integration_Verification_2026-12-08.json`。

## S05 竖直包围盒结论已更新

原先怀疑的“高架/结构顶面缺失”已排除：

- Blender 与 UE 的最高点均为 `57.1819 m`。
- UE 最低点为下一组非树木几何的 `-14.8169 m`。
- 更低范围来自 `Object_42/43/44` 三张树木 alpha-card。
- 对应 `Image_78/79/80` 均已目视确认是树木切图。
- 因此不要补“结构顶面碰撞”；树木若需要阻挡车辆，应另加简单树干代理。

详见：
`B_S05_CollisionBounds_RootCause_2026-12-08.md`

## C 仍需完成

1. 将预览 `BlockAll` 改为正式碰撞通道。
2. 测试 S05 实际赛道路面、路肩、护栏、围墙、维修区和建筑。
3. 测试 S04 桥面、护栏、建筑与道路边界。
4. 执行 S03→S04→S05、双 V04 生成、碰撞和重置 PIE。

## S05 许可边界

课程内部和私有小组仓库可暂按 CC BY 使用并署名；公开仓库、公开下载、
商业用途和课堂外演示暂缓，需教师或权利方确认 provenance。
