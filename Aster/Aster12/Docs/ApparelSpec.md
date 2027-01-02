# Aster Apparel 通用风格化 PBR 服装规范（Refs #8）

**[Aster Apparel](ApparelSpec.md)** 面向任意通用角色服装（不绑定单一模型图集），将**《碧蓝档案》风格的干净图形化阴影**与**《少女前线 2》方向的风格化 PBR 质感**融合在同一条实时延迟渲染管线内。

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

[制作手册](index.md) · [衣装分区规范](WardrobeSpec.md) · [Weave 织物](Weave.md) · [Veil 薄布与湿布](VeilSpec.md)

---

## 1. 定位与分工（管线 vs 美术 / 后期）

本模块严格区分引擎管线与美术创作的职责边界：

- **引擎着色器（`Engine/Shaders/Private/AsterLighting.ush`）** — 解决纯美术难以手工维持的结构性光照问题：
  - **`AsterClothMacroNL` 宏/微法线解耦**：对布料与皮革（`tag.r == 226`、`surface ∈ {3, 4, 7}`）做深度 + 材质标签 + **双边法线**（`smoothstep(.62, .86, dot(N, side.WorldNormal))`）的 8 点局部均值滤波（约 `0.32 cm`），把高频斜纹/针织/缝线微法线从漫反射交界线中滤除，根治高频微纹被锐化阈值切成锯齿的问题；同时完整保留大褶皱（`>45°`）的利落影型。**GGX 高光与环境反射仍使用未滤波的原始法线 `N`**。
  - **两级阴影结构 + 克制暗部轮廓提亮**：去除 `c13` 重复二次 `smoothstep` 锐化，解耦法线交界 `shape` 与投影 `castSun`。一影通透、二影由 ORM AO（`cavity`）与深度背光褶皱自动驱动，并附加克制的暗部天光轮廓提亮 `shadowLift`。
  - **克制中性阴影色温**：引擎内不写死高饱和冷青/蓝紫偏色，将整体冷暖与色彩情绪完整交给场景灯光、Lumen GI、后期处理（Post-Process）与美术底图；交界带使用干净的中性微净色 `(.96, .955, .975)`。
  - **金属 / 翼角 / 龙尾升级**：金属（钢/银/金）保留 UE 真实 `Metallic/Roughness` + GGX + Lumen 环境反射，辅以受控各向异性条带与边缘高光；翼膜/翼角（`238/239`）与龙尾（`244..246`）收紧过渡并增强雕塑感。
- **通用服装母材质 `/Game/Veil/Looks/M_Aster_Apparel`** — 由 [`Pipeline/Apparel/BuildApparel.py`](../Pipeline/Apparel/BuildApparel.py) 构建：
  - **标准 PBR 贴图直通**：有贴图资产时直接接入 `Paint` + `NormalMap` + `ORMMap`（`UseNormalMap=1`、`UseORMMap=1`）。
  - **零贴图开箱即用默认模式**：无 Normal/ORM 贴图的二次元/VRoid 服装在 `UseNormalMap=0`、`UseORMMap=0` 下自动启用 `ApparelMicro.ush` 5 档程序微纹，将织物/皮革质感重心放在**粗糙度微起伏与细微明暗变化**上，消除廉价塑料手办感同时避免交界锯齿。
- **与 `Aster Veil` 的分层关系**：`M_Aster_Apparel` 负责日常常规不透明/遮罩服装的风格化 PBR 基底；[`Aster Veil`](VeilSpec.md)（`M_V_RainSingle` / `M_V_RainDouble`）同样输出 `R8=226, G8=122 (weave)`，在此光照基底之上叠加薄布轮廓透光、湿透贴肤与统一 `WetMask` 遮罩控制。

---

## 2. `M_Aster_Apparel` 完整参数表

| 参数名 | 类型 | 默认值 | 用途 |
| --- | --- | --- | --- |
| `Paint` | Texture2D (sRGB) | `WhiteSquareTexture` | 固有色底图（Alpha 通道经 `MaskGain` 驱动 Masked 裁剪，阈值 `0.38`） |
| `Tint` | Vector3 | `(1, 1, 1)` | 固有色乘色微调 |
| `NormalMap` | Texture2D (Normal) | `DefaultNormal` | 标准切线空间法线贴图（`UseNormalMap=1` 时启用） |
| `ORMMap` | Texture2D (Linear) | `T_VeilWhiteMask` | 标准线性 ORM 打包贴图：`R=AO, G=Roughness, B=Metallic`（`UseORMMap=1` 时启用） |
| `UseNormalMap` | Scalar | `0.0` | 是否启用外部 `NormalMap`（`>0.5` 启用；启用时程序微法线以 `0.55` 弱叠加） |
| `UseORMMap` | Scalar | `0.0` | 是否启用外部 `ORMMap`（`>0.5` 启用） |
| `BaseRoughness` | Scalar | `0.78` | 无 ORM 时的基础粗糙度；有 ORM 时映射 `0.55~1.35` 倍率缩放 `ORMSample.g` |
| `BaseMetallic` | Scalar | `0.0` | 无 ORM 时的基础金属度；有 ORM 时乘以 `ORMSample.b` |
| `AOStrength` | Scalar | `0.75` | ORM 闭塞通道强度（同时驱动材质 AO 输出与 `GBufferD.B` 的二影 `cavity`） |
| `SurfaceId` | Scalar | `4.0` | 服装分区编码（`1..7`，详见下表） |
| `StylizeFlatness` | Scalar | `0.35` | 轻度平涂压缩系数（非金属最大权重 `0.25`，金属为 `0`） |
| `MicroPreset` | Scalar | `1.0` | 程序微表面预设编号（`0..4`，详见下表） |
| `MicroScale` | Scalar | `1.0` | 程序微纹 UV 平铺缩放（下限 `0.15`） |
| `MicroStrength` | Scalar | `0.55` | 程序微纹强度（按 `fwidth(p)` 自动在远景淡出防闪烁） |
| `MaskGain` | Scalar | `1.0` | `Paint.a` 裁剪增益 |
| `InkWidth` | Scalar | `0.38` | Aster 可变宽度描边编码（`-1 - saturate(InkWidth)`） |
| `VisibleSun` | Scalar | `1.0` | 受光门控掠射柔光（暗室自动归黑，不产生假发光） |

---

## 3. `SurfaceId` 分区编码（`R8 = 226, G8 = 14 + 27 × SurfaceId`）

| `SurfaceId` | `G8` | 材质类型 | 光照与质感特征 |
| --- | --- | --- | --- |
| `1` | `41` | 蓝银钢（Steel） | 保留真实 PBR 金属反射 + 受控宽条带高光 |
| `2` | `68` | 抛光银（Silver） | 更窄更锐的银色高光与边缘冷反光（发夹/扣饰等） |
| `3` | `95` | 皮革（Leather） | 宏法线干净两级阴影 + 柔和蜡光与掠射微光 |
| `4` | `122` | 织物布料（Weave） | 宏法线干净两级阴影 + 哑光织感（低粗糙度缎面/湿布保留高光） |
| `5` | `149` | 琥珀/宝石（Amber） | 内部切面聚光与锐利亮点 |
| `6` | `176` | 金属金（Gold） | 偏暖金属反射与条带高光 |
| `7` | `203` | 暗皮鞋底（Dark Hide） | 弱反光高粗糙度，同享宏法线干净阴影 |

---

## 4. `MicroPreset` 无贴图微表面预设（`ApparelMicro.ush`）

| `MicroPreset` | 预设名称 | 适用服装部位 | 法线振幅 / 粗糙度策略 |
| --- | --- | --- | --- |
| `0` | Off | 已有高质量法线贴图或纯平涂部位 | 关闭程序微纹 |
| `1` | Uniform Twill | 制服、西装、水手服、百褶裙 | 45° 斜纹微扰（`0.020 / 0.016`）+ 粗糙度微起伏 `0.048` |
| `2` | Cotton / Knit Weave | 衬衫、针织、缎带、泳装 | 正交经纬微扰（`0.018 / 0.014`）+ 粗糙度微起伏 `0.032` |
| `3` | Leather Grain | 袖套、手套、皮带、靴面 | 有机粒纹微扰（`0.058 / 0.038`）+ 粗糙度微起伏 `0.092 / 0.060` |
| `4` | Brushed Metal | 发夹、搭扣、金属饰件 | 各向异性拉丝（`0.016 / 0.048 / 0.042`）+ 粗糙度微起伏 `0.052` |

> `ApparelMicro.ush` 为纯内联 HLSL（无局部函数声明），可同时通过 DXC（SM6）与 FXC（SM5）编译。

---

## 5. 文件索引与重建命令

- 引擎着色器：[`Engine/Shaders/Private/AsterLighting.ush`](../../../Engine/Shaders/Private/AsterLighting.ush)（修改后须运行 `Aster/Aster12/Tools/sync_shaders.py` 同步至工程 `ShaderMirror/Private/`）
- 通用微纹与表面打包：
  - [`Aster/Aster12/Pipeline/Apparel/ApparelMicro.ush`](../Pipeline/Apparel/ApparelMicro.ush)
  - [`Aster/Aster12/Pipeline/Apparel/ApparelSurface.ush`](../Pipeline/Apparel/ApparelSurface.ush)
- 母材质构建脚本：[`Aster/Aster12/Pipeline/Apparel/BuildApparel.py`](../Pipeline/Apparel/BuildApparel.py)

重建 `/Game/Veil/Looks/M_Aster_Apparel`（需带 `-AllowCommandletRendering`，勿使用 `-NullRHI`）：

```powershell
UnrealEditor-Cmd.exe "<Project>\Aster.uproject" `
  -ExecutePythonScript="<PathTo>\Pipeline\Apparel\BuildApparel.py" `
  -AllowCommandletRendering -unattended -nop4 -nosplash `
  -abslog="<Project>\Logs\build-apparel.log"
```
