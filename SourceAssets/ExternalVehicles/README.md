# External Vehicle Assets

本目录保存从外部免费模型站点收集的原始车辆素材，不直接参与 Unreal 运行时构建。需要导入、重拓扑、材质重建和碰撞设置后，才能进入 `Content/VehicleSim`。

## 当前清单

| 资源 | 平台 | 作者 | 本地文件 | 状态 |
| --- | --- | --- | --- | --- |
| Volkswagen Beetle | GrabCAD | David Thomas | 无 | 下载需要 GrabCAD 登录 |
| VW Transporter T6 | GrabCAD | Krystian Oziebly | 无 | 下载需要 GrabCAD 登录 |
| Low Poly Mercedes Benz 560 SEL | CGTrader | 页面未获取 | `CGTrader/MercedesBenz560SEL/` | 已校验，可在 Blender 4.2.23 打开 |
| Old Rusty Car | CGTrader | 页面未获取 | 无 | CGTrader WAF 阻止页面和下载 |
| Police Car | CGTrader | 页面未获取 | 无 | CGTrader WAF 阻止页面和下载 |

用户提供的 VW Transporter T6 链接重复一次，清单中已去重。用户没有提供单独的“场景”链接，因此本目录目前不包含场景素材。

## Mercedes-Benz 560 SEL

- 来源：<https://www.cgtrader.com/free-3d-models/car/car/low-poly-mercedes-benz-560-sel>
- Blender 文件：`CGTrader/MercedesBenz560SEL/Mercedes Benz 560 SEL.blend`
- 原始下载包 SHA-256：`A922C57709C6EA018F54DC298B96AFFBF801252FBA2C5090A22CFF1336B8F116`
- `.blend` SHA-256：`C821EF6E8B86B6E13CA759601BAA083DFC1BCAE9BE781A63516201F97068E235`
- Blender 4.2.23 回读：38 个对象、25 个网格、30 个材质、22 个图像、1 个集合

![Mercedes-Benz 560 SEL preview](CGTrader/MercedesBenz560SEL/preview.png)

## 尚未落库的来源

- Volkswagen Beetle：<https://grabcad.com/library/volkswagen-beetle>
- VW Transporter T6：<https://grabcad.com/library/vw-transpoter-t6-1>
- Old Rusty Car：<https://www.cgtrader.com/free-3d-models/vehicle/other/old-rusty-car-1b46a157-4dce-4b72-8758-bc977c785752>
- Police Car：<https://www.cgtrader.com/free-3d-models/vehicle/other/police-car-672ab175-5714-4a26-9f26-bdcc5d59c8b6>

GrabCAD 文件下载接口在当前未登录会话返回 HTTP 401。CGTrader 对当前网络返回 AWS WAF challenge，随后为 HTTP 403。上述资源不能视为已经上传或完成导入。

## 许可与使用边界

这些文件由第三方作者发布，仓库保存副本不代表获得额外授权。各资源继续受原发布页许可约束；在公开发布、再分发、商业使用或打包演示版本前，必须逐项核对许可并保留作者与来源链接。未确认许可的资源只应用于当前私有项目协作，不应单独公开分发原始模型。

完整机器可读清单位于 `manifest.json`。
