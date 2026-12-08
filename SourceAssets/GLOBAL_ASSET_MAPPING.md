# 全局资产编号映射生效版

生效日期：2026-12-08

| 成员 | 车辆编号 | 车辆类型 | 模型 | 场景编号 | 场景类型 |
|---|---|---|---|---|---|
| A | V01 | Sedan | 2008 Baird Silver Coronet Taxicab | S01 | Garage / 室内 |
| A | V02 | Compact Hatchback | Volkswagen Golf GTI 2025 | S02 | CityRoad / 室外 |
| A | V03 | Full-size Classic Sedan | 1967 Chevrolet Impala |  |  |
| B | V04 | Pickup | 不变 | S03 | Showroom / 室内 |
| B | V05 | SportsCar | 不变 |  |  |
| B | V06 | MPV | 不变 |  |  |
| B | V07 | Wagon | 不变 |  |  |
| C | V08 | CompactCar | 不变 | S04 | Bridge / 室外 |
| C | V09 | OffroadSUV | 不变 | S05 | TestTrack / 室外 |
| C | V10 | Van | 不变 |  |  |

## 候选

- V11 ClassicSedan：Mercedes 560 SEL 候选。
- 许可确认前不进入正式场景，不替换 V01/V02/V03 或 C 的正式编号。

## 变更说明

- V02 原映射为 SUV，现正式改为 Compact Hatchback。
- V03 原映射为 Hatchback，现正式改为 Full-size Classic Sedan。
- 编号 V01～V10 仍是不可随负责人变化的全局主键。
- B 必须按本表的类型制作和验收，不能继续使用旧 V02 SUV、V03 Hatchback 类别。
