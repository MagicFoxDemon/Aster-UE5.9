# Aster Veil　薄布透光与湿布贴肤制作规范

**独立实验模块（不影响现有 Laseta / Weave 默认流程）。** 仅在传入 `-VeilLab` 或显式挂载 `UAsterVeilComponent` 时启用。默认运行档位为 `DoubleLayer`（真实双层实时内层捕获 + 5 射线烘焙回退）；`Single` 单层模式仅依赖烘焙数据图，同样支持真实的肤色、蓝色内衣与深色格纹裙透出，且零额外视图捕获；远景或不需要透湿的角色切回 `Plain` 恢复原生 Weave 干布料。

> **仓库发布范围说明**：为遵守原始测试模型（VRoid VRM）的许可限制并控制仓库体积，本公开仓库仅包含 Veil 的 **C++ 运行时组件、HLSL 着色器、Python/Blender 烘焙与材质生成脚本、通用后期材质**（`/Game/Veil/Post/M_BloomInk`、`MI_BloomInk`）及本技术文档；**不包含**源自测试 VRM 的角色模型（`*.fbx` / `VNew` / `VOld` / `VLining`）、原画贴图（`T_V_*`）、烘焙控制图（`T_Veil*`）以及本地实拍视频（`Review/`、`ReviewRain/`）。请按第四章流程使用自有角色模型导入与烘焙。

仅在 Windows、DX12、SM6、UE 5.9 AsterEditor 开发分支验证。本仓库是独立维护的 Unreal Engine 修改分支，使用引擎源码与资产遵循 [Epic EULA](../../../LICENSE.txt)。

[工程说明](../README.md) · [Weave 规范](Weave.md) · [衣装规范](WardrobeSpec.md) · [身体规范](BodySpec.md) · [初版烘焙与流痕说明](../Pipeline/Veil/VeilBake.md)

## 设计目标与三档对比

目标是在保持 Aster 赛璐璐明暗分区、描边与角色独立测光的前提下，还原日系插画中的两类光学质感：

- **干态轻薄透光**：身躯覆盖区隐约透出柔和轮廓与暖桃色散射边缘；悬空空气间隙的布面在逆光下呈奶油金透亮，门襟、口袋、领子与袖口等双层结构保持厚重不透。
- **湿态贴肤透色**：衣料吸水后沿法线向内安全贴合（0–10 mm），根据局部间隙与湿度透出底层真实肤色、蓝色内衣与深色格纹裙；褶脊抬起形成断开的洁白空气囊亮边，配合水膜光泽与 6 枚跟踪流痕亮尖。

| 档位 | `EVeilMode` | 依赖资产 | 额外捕获 | 推荐用途 | 实际工作 |
| --- | --- | --- | --- | --- | --- |
| 普通干布 | `Plain` | 角色原材质或 `MI_V_Plain` | 无 | 远景、普通衣物 | 原生 Weave 布料，释放动态湿图与内层代理 |
| 真实单层 | `Single` | `MI_V_RainSingle` + 5 张 2K 数据图 | 无 | 常规游玩、多人中景 | GPU Mipmap 采样 `T_VeilUnderColor`（LOD `1.1..4.8`）与 `T_VeilUnderData`，支持完整动态水迹、拉褶与皮肤水珠 |
| 真实双层 | `DoubleLayer` | `MI_V_RainDouble` + `VLining` 全身代理 + 5 张 2K 数据图 | 每帧 1 次 `960 × 600` `PF_FloatRGBA` | 主角、近景特写、换装 | 实时渲染同骨架代理网格的线性内层色与深度，经投影对齐与 13-tap 距离自适应双边滤波合成，抬臂与侧转具有真实视差 |

> 切换 `Plain` 时暂停组件 Tick 并释放 `Moisture` 动态图与内层代理；`Single` 与 `DoubleLayer` 互切保留已有动态水迹。若将 `RainDetail` 设为 `false`，组件回退至第一版 `MI_V_Single` / `MI_V_Double`（仅用 `UnderTint` / `BorderTint` 纯色衬布近似，不支持形变、拉褶与皮肤水珠）。

---

## 一、所需资产与交付规范

### 1. 骨骼网格与三套 UV 通道

| 资产路径（按角色生成） | 材质槽与数量 | 关键规格 |
| --- | --- | --- |
| `/Game/Veil/VNew/VNew` | 16 槽：`Mouth Iris Highlight Face White Brow Eyeline Body Shoes Tops Tie Bottoms Hair1..4` | 109 骨骼，含 `Blink` / `SmileMouth` / `BrowSmile` 三个 Morph Target。`Tops` 槽**必须保留 LOD0 可读 CPU 缓冲区**（Position、Index、UV0、SkinWeight），供 `FVeilWet` 运行期构建表面采样缓存 |
| `/Game/Veil/VOld/VOld` | 同上 16 槽 | 可选旧版对照导出，无内层代理，仅支持 `Plain` / `Single` |
| `/Game/Veil/VLining/VLining` | **严格 2 槽**：`[0] Liner`、`[1] Bottoms` | 与主角色共享同一 109 骨骼骨架与绑定姿势，参考样本含 `Body`（`z > 60 cm`，7,782 三角面）+ `Bottoms`（700 三角面），共 5,331 顶点。不导入动画与 Morph Target |

**`VLining` 代理网格硬性契约**（`AsterVeilComponent::CreateProxy()` 强制校验）：

1. 材质槽数量必须恰好为 `2`，槽名与顺序必须严格为 `Liner`（绑 `MI_V_Liner`）和 `Bottoms`（绑 `MI_V_SkirtID`），否则双层创建失败并回退 `Plain`。
2. 代理挂载为主网格子组件，使用 `SetLeaderPoseComponent(Cloth)` 同步蒙皮，并开启 `SetVisibleInSceneCaptureOnly(true)`；关闭阴影投射、碰撞、光线追踪、反射捕获和动态间接光。`BoundsScale` 设为 `1.6` 防止挥臂时被视锥裁剪。

**三套 UV 通道约定**（由 [build.py](../Pipeline/Veil/build.py) 导出时写入）：

| 索引 | 通道名 | 写入公式（Blender，厘米） | UE 像素端还原公式 | 用途 |
| --- | --- | --- | --- | --- |
| `0` | `UV0` | 原始贴图 UV（V 翻转 `1 - v`） | 直接采样 | 原画贴图、5 张数据图、动态 `Moisture` 湿图与流痕求解 |
| `1` | `RestXZ` | `(x / 200 + 0.5, z / 200)` | `x = (RestXZ.x - 0.5) * 200`<br>`z = (1 - RestXZ.y) * 200` | `M_V_Proxy` 剔除头手（`\|x\| <= 54.5` 且 `z ∈ [65, 134.5]`）、`M_V_RainSkin` 手臂穿插保护、[RainSkin.ush](../Pipeline/Veil/RainSkin.ush) 部位定位 |
| `2` | `RestY` | `(y / 200 + 0.5, 0.5)` | `z_fwd = (0.5 - RestY.x) * 200` | `RainSkin.ush` 脸颊正前向深度判别与手掌水珠坐标 |

> 说明：在 [build.py](../Pipeline/Veil/build.py) 的 Z-up 坐标系中，角色左右为 `X`、前后为 `Y`、高度为 `Z`；进入 `RainSkin.ush` 时将 `RestXZ` 与 `RestY` 还原到绑定空间厘米向量 `p = (x, height, z_fwd)`。

### 2. 原画贴图清单

源图由 [pigments.py](../Pipeline/Veil/pigments.py) 从自有 VRM 提取至 `Pipeline/Veil/Color/`（不随公开仓库提交），导入 `/Game/Veil/Maps/T_V_*`：

- `T_V_Tops`：衬衫固有色与裁边遮罩（Alpha 通道乘 `MaskGain` 驱动 `OpacityMask`）。
- `T_V_BodyNew`：身体贴图，包含皮肤与内衣实绘像素，Alpha 控制可见躯干区域（用于烘焙过滤与 `MI_V_Liner` 裁剪）。
- `T_V_Bottoms`：深色格纹百褶裙贴图（兼用于 `MI_V_SkirtID` 与内层烘焙）。
- `T_V_Face`、`T_V_BodyOld`、`T_V_Mouth`、`T_V_Iris`、`T_V_Highlight`、`T_V_White`、`T_V_Brow`、`T_V_Eyeline`、`T_V_Shoes`、`T_V_Tie`、`T_V_Hair1..4`：角色其余部位原画。注意 `MI_V_RainBodyNew` 的 `Coverage` 槽位复用 `T_V_BodyOld` 作为身体可见遮罩。

### 3. 五张 Veil 专用数据图（2048 × 2048，BC7）

按第四章烘焙后导入 `/Game/Veil/Maps/`，统一设置：`Compression = TC_BC7`、`AddressX/Y = TA_CLAMP`、`NeverStream = true`、`MipGenSettings = TMGS_SIMPLE_AVERAGE`、**禁止 Alpha 预乘**。

| 贴图资产 | 色彩空间（UE `sRGB`） | R | G | B | A |
| --- | --- | --- | --- | --- | --- |
| `T_VeilField` | Linear（`false`） | `clothTransferAllow`：允许混入内层的程度（单层衣片 ~0.98；门襟/口袋/过肩双层压低至 0.14–0.20；翻领/袖口 ≤ 0.08） | `backlightThinness`：逆光薄度许可（叠 3D 纤维噪声并避开褶脊） | 干态手绘大褶（`0.5` 中性，`<0.5` 偏冷凹褶，`>0.5` 亮转面） | `crest`：干态外褶窄亮边权重 |
| `T_VeilLining` | Linear（`false`） | 旧版单层内衬权重（保留兼容） | 旧版静态径向裙布混合权重（保留兼容） | `fiber`：静止 3D 空间无缝 `fbm` 纤维吸水偏好（跨袖缝与后中缝连续） | `zoneID / 8.0`：分区编号（见下表） |
| `T_VeilUnderColor` | **sRGB（`true`）** | 经色温标定的真实内层色 R（暖桃肤色 / 天蓝内衣 / 深格纹裙） | 同左 G | 同左 B（经 16 轮命中色外扩 + 12 轮 UV 岛外扩防黑边） | `bodyCoverage`：5 射线 18° 内向锥体覆盖率 × 28–62 mm 间隙衰减 |
| `T_VeilUnderData` | Linear（`false`） | 静止态最短内层间隙 `dist_mm / 45.0`（像素端 `gapCm = R * 4.5`） | `skinMask`：皮肤类别权重 | `braMask`：蓝色内衣类别权重 | `skirtMask`：深裙类别权重（降低裙区褶脊泛白权重） |
| `T_VeilPull` | Linear（`false`） | 湿布安全内收上限 `travel_mm / 10.0`（硬约束 `travel_mm <= max(0, dist_mm - 3.8 mm)`，分离 UV 缝顶点锁 0） | `tensionFold`：带正负湿态拉褶（`0.502` 中性，`<0.5` 冷紫贴肤凹谷，`>0.5` 抬起折脊） | `relief`：洁白抬起褶脊/空气囊遮罩 | `band`：断续水膜反光带遮罩 |

`T_VeilLining.A` 的离散分区编号（着色器**必须**按零级点采样 `(floor(UV0 * 2048.) + .5) / 2048.` 读取 `round(A * 8.)`，严禁跨区插值）：

| 编号 | `A` 理论值 | 含义 | 手动湿度映射 |
| --- | --- | --- | --- |
| `0` | `0.000` | UV 图集外 | `0` |
| `1` | `0.125` | 前衣身 | `Front`（`ZoneWet.x`） |
| `2` | `0.250` | 后衣身 | `Back`（`ZoneWet.y`） |
| `3` | `0.375` | 左袖（角色自身 +X） | `LeftSleeve`（`SleeveWet.x`） |
| `4` | `0.500` | 右袖（角色自身 −X） | `RightSleeve`（`SleeveWet.y`） |
| `5` | `0.625` | 左袖口 | `LeftSleeve`（`SleeveWet.x`） |
| `6` | `0.750` | 右袖口 | `RightSleeve`（`SleeveWet.y`） |
| `7` | `0.875` | 翻领 | `Collar`（`ZoneWet.z`） |
| `8` | `1.000` | 门襟、口袋、过肩、下摆厚边（封闭结构） | 仅随 `Wetness` 与事件 |

参考白色衬衫样本在 [BakeRain.py](../Pipeline/Veil/BakeRain.py) 实测的静止顶点统计：1,501 个唯一顶点中 1,063 个允许内收；分区域最大许可量为前胸/腰腹 `8.5 mm`、胸峰 `4.5 mm`、背部 `8.0 mm`、袖片 `7.5 mm`、下摆 `5.0 mm`，全衣硬保留 `3.8 mm` 防穿模安全间隙。

### 4. 运行期动态缓冲（组件自动创建）

| 参数槽名 | 格式与尺寸 | 过滤与寻址 | 单人内存 | 通道含义 |
| --- | --- | --- | --- | --- |
| `Moisture` | `384 × 384` `PF_B8G8R8A8`（Linear） | Bilinear / Clamp / `NeverStream` | ~576 KiB | R 浸水（`Water`）、G 命中水斑（`Splash`）、B 重力下坡流痕（`Trail`）、A 表面水膜（`Film`）；首次受湿按需创建，约 30 Hz 变化时上传 |
| `InnerBuffer` | `960 × 600` `PF_FloatRGBA`（Linear） | Nearest / Clamp | ~4.39 MiB | 仅 `DoubleLayer` 创建；RGB 为抵消预曝光后的真实线性内层色，A 为 `SceneDepth`（cm） |

### 5. 材质与后期资产清单

| 路径 | 随仓库提供 | 角色 / 用途 | 备注 |
| --- | --- | --- | --- |
| `/Game/Veil/Post/M_BloomInk`、`MI_BloomInk` | **已提供** | Veil 专用后期 | 克隆自 `/Game/Bloom/Weave/`，在锚点 `float litPlane=0.;` 前注入 [VeilLight.ush](../Pipeline/Veil/VeilLight.ush) 与 [RainSpec.ush](../Pipeline/Veil/RainSpec.ush) |
| `/Game/Veil/Looks/M_V_Plain`、`MI_V_Plain` | 脚本生成 | 普通干布档（`Plain`） | 仅含 [BaseFabric.ush](../Pipeline/Veil/BaseFabric.ush)，无湿态与内层输入 |
| `/Game/Veil/Looks/M_V_RainSingle`、`MI_V_RainSingle` | 脚本生成 | 湿态单层档（`Single`） | 读烘焙 `UnderColor`/`UnderData` + `PullMap` + 动态 `Moisture` + 6 枚跟踪亮尖 |
| `/Game/Veil/Looks/M_V_RainDouble`、`MI_V_RainDouble` | 脚本生成 | 湿态双层档（`DoubleLayer`，默认） | 在单层基础上接入共享 `InnerProbe` 节点与 `CapProj` 投影对齐 |
| `/Game/Veil/Looks/M_V_Proxy`、`MI_V_Liner`、`MI_V_SkirtID` | 脚本生成 | 内层代理材质 | `MSM_UNLIT` Masked Two-Sided，`IsSkirt=0` 绑 `T_V_BodyNew`，`IsSkirt=1` 绑 `T_V_Bottoms` |
| `/Game/Veil/Looks/M_V_RainSkin`、`MI_V_RainFace`、`MI_V_RainBodyNew`、`MI_V_RainBodyOld` | 脚本生成 | 湿态皮肤材质 | 受湿时由组件自动替换 `Face`/`Body` 槽，干燥后自动还原原材质 |
| `/Game/Veil/Looks/M_V_Costume`、`MI_V_*`（13 个） | 脚本生成 | 角色其余部位 | 眼、眉、口、发、鞋、领结、裙及干态脸/身体，保留原始赛璐璐分段 |
| `/Game/Veil/Looks/M_V_Single`/`MI_V_Single`、`M_V_Double`/`MI_V_Double` | 脚本生成 | 第一版对照材质 | 仅当 `RainDetail=false` 或 `-VeilBefore` 时使用 |

---

## 二、着色管线、GBuffer 契约与核心机制

### 1. 基础材质属性

- **服装与皮肤母材质**：`MSM_CLOTH`（`SHADINGMODELID_CLOTH`）、`BLEND_MASKED`、`OpacityMaskClipValue = 0.38`、`TwoSided = true`、`UsedWithSkeletalMesh = true`、`UsedWithMorphTargets = true`。
- **代理母材质 `M_V_Proxy`**：`MSM_UNLIT`、`BLEND_MASKED`、`OpacityMaskClipValue = 0.38`、`TwoSided = true`。

### 2. GBuffer 与 Custom Primitive Data 契约

`SUBSURFACE_COLOR` 按 `q * q` 平方编码（还原字节为 `round(sqrt(c) * 255)`）：

| 对象 | R8 / G8 标识 | B8 编码语义 |
| --- | --- | --- |
| 普通布 / 裙 / 领结 | `226 / 122`（Weave 布区） | `248`（不进入 Veil 逆光透射分支） |
| 衬衫厚结构（领、袖口、门襟、口袋） | `226 / 122` | `239`（`bank.g < 0.14`，关闭透光） |
| 背后有身躯的薄布 | `226 / 122` | `240..243`（主体保持实体，仅叠暖桃色轮廓边） |
| 悬空空气间隙薄布 | `226 / 122` | `244..247`（逆光下叠奶油金透亮发光） |
| 脸部皮肤（`Part=0`） | `185 / 19` | `255 * min(lit, fringe)`（保留 SDF 脸部明暗与刘海投影） |
| 身体皮肤（`Part=3`） | `209 / 39+16*tier` | `57`（高光允许档） |

- **薄度连续化防色斑**：[CreateRain.py](../Pipeline/Veil/CreateRain.py) 的 `Single cel receiver` 计算 `vThin = smoothstep(.12, .72, bank.g) * saturate(Transmission * SunAccess)`，消除低角度夕阳下 `fbm` 噪声跨越整数 `240..243` 造成的量化斑块。
- **水珠高光尖端（[RainSpec.ush](../Pipeline/Veil/RainSpec.ush)）**：在后期通道检查 `tagged && (face || id==209.)` 且 `GBufferB.b < 0.455`（[RainTone.ush](../Pipeline/Veil/RainTone.ush) 仅在微小水珠尖端将粗糙度压低至 `0.112`），叠加随日光与局部灯门控的高光反射。
- **描边线宽**：通过 `u.AsterTools.wire_zero` 编码 `-1 - saturate(Width)`，写入 `GBufferD.a = 160..191`。
- **CPD 槽位（[Receiver.ush](../Pipeline/Veil/Receiver.ush) 与着色器读取）**：`0` 头部中心 `Center`、`2.yzw` 局部主灯方向、`3.y/.z` 暗度/局部灯占比 `LocalShare`、`16` 角色前向 `Forward`、`20` 角色右向 `Side`。

### 3. `DoubleLayer` 预曝光抵消与任意宽高比投影对齐

1. **预曝光抵消**：UE `BasePass` 会对 `Unlit` 自发光乘以预曝光。`Capture` 强制使用 `AEM_Manual`、`AutoExposureApplyPhysicalCameraExposure = false`、`AutoExposureBias = 0`；同时 `M_V_Proxy` 的 `EMISSIVE_COLOR` 输出乘以 `ResolvedView.OneOverPreExposure`，使 `InnerBuffer` 保存真实线性反照率。暗部裙色兜底 `max(..., 0.008)`，保证深格纹裙严格高于 `Layers.ush` 的有效色阈值 `0.004`。
2. **动态投影匹配（修复非 16:10 / 2.39:1 超宽屏白块错位）**：项目默认 `AspectRatio_MaintainYFOV`，若 `SceneCapture` 直接沿用 `Camera->FieldOfView` 而着色器假设 `MaintainXFOV`，宽高比偏离 `16:10` 时采样坐标会整体错位，导致内层覆盖与深度错乱形成白块。当前在 [AsterVeilComponent.cpp](../Aster/Source/Aster/AsterVeilComponent.cpp) 中每帧通过 `FMinimalViewInfo::CalculateProjectionMatrixGivenViewRectangle` 读取真实视口宽高与 `AspectRatioAxisConstraint`，计算覆盖主视口 100% 范围的水平角与投影系数：

   ```text
   MainMx = abs(Proj.M[0][0]), MainMy = abs(Proj.M[1][1]), RtAspect = 960 / 600 = 1.6
   TanHalfX = max(1 / MainMx, RtAspect / MainMy)
   CapHFOV  = clamp(2 * atan(TanHalfX) in deg, 5, 170)
   CapMx    = 1 / tan(CapHFOV / 2), CapMy = CapMx * RtAspect
   CapProj  = (CapMx, CapMy, 0, 0)
   ```

   着色器 [Layers.ush](../Pipeline/Veil/Layers.ush) 与 [CreateRain.py](../Pipeline/Veil/CreateRain.py) 的中心深度读取统一按以下公式将主屏 UV 精确映射到 `InnerBuffer`（步长同步乘 `projRatio`）：

   ```text
   projRatio = CapProj.xy / max(0.001, abs(View.ViewToClip[0][0], View.ViewToClip[1][1]))
   sampleV   = saturate(0.5 + (uvMain - 0.5) * projRatio)
   ```

3. **两阶段 13-tap 距离自适应双边滤波**（`Layers.ush`，由共享上游 `InnerProbe` 节点计算一次同时供给 `RainCloth.ush` 与 `Single cel receiver`）：
   - **Stage 1**：中心 + 上下左右 `±2 px` 共 5 点采样，用 `d = pr.a - OuterDepth` 在 `[-0.35 cm, max(6.5, DepthRange * 2.2)]` 区间内估算局部表面间隙 `estGap`，计算自适应半径 `blurStep = lerp(3.2, 1.8, wetA * (1 - smoothstep(0.6, 3.0, estGap)))`。
   - **Stage 2**：13 点加权高斯/泊松盘（中心 `1.0`、近十字 `0.82`、对角 `0.56`、远十字 `0.35`）过滤真实内层色与有效覆盖率 `liveCov = smoothstep(0.08, 0.92, validW / totalW) * smoothstep(0.02, 0.22, nvP)`。当 `InnerReady <= 0.5` 或未捕获有效像素时，安全回退到烘焙的 `UnderColor`。

### 4. 光学与几何合成链

```mermaid
flowchart LR
    A["顶点阶段 RainOffset.ush<br/>T_VeilPull.R × ClothPull (0..10 mm 安全内收)"] --> B["像素阶段 InnerProbe / Layers.ush<br/>(DoubleLayer 实时 13-tap 或 Single Mipmap 回退)"]
    B --> C["RainCloth.ush 光学合成<br/>干态轮廓透色 + 湿态贴肤透色 + 暖桃边 + 洁白褶脊"]
    C --> D["RainTips.ush + RainGlint.ush<br/>6 枚重力跟踪水珠亮尖与折脊水膜"]
    D --> E["后期 M_BloomInk<br/>VeilLight.ush 逆光透射 + RainSpec.ush 皮肤水珠高光"]
```

- **干净湿棉基底**：湿态基底采用 `dryBase * (1 - AbsorbTint * wetness * (0.22, 0.17, 0.08))`，避免传统脏蓝压暗破坏暖桃肤色。
- **轮廓散射边**：`silEdge = 4 * bodyCov * (1 - bodyCov) * thinV`，在身躯边缘与悬空薄布过渡带叠暖桃杏色透光，干态更明显。
- **张力褶皱与空气囊**：`reliefV`（洁白抬起褶脊）与 `tensionV > 0` 同时抬高 `effectiveGap` 并阻挡湿态透色（`1 - 0.72 * reliefV * stretchV`），再向干布白混入（裙区权重由 `0.52` 自动收至 `0.36` 避免深裙过白）。
- **双色霓虹/夜景隔离**：`VeilLight.ush` 的日光透亮与 `LocalShare` 冷青边光均乘 `vSeen = smoothstep(.0001, .008, dot(InputScene.rgb, vY))`，纯黑与阴影死角不残余假暖光。

---

## 三、完整参数手册

### 1. 薄布与透色外观（`UAsterVeilComponent` · `Veil|Look`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `DryTransfer` | `float` | `0.30` | `0..1` | 干态薄布轮廓透色强度。想让干衬衫更厚实先调低它 |
| `WetTransfer` | `float` | `0.76` | `0..1` | 湿态贴合后的透色增量，与 `DryTransfer` 相加后 `saturate` |
| `ThroughLight` | `float` | `0.96` | `0..1` | 悬空薄布逆光透射与轮廓暖边总强度（同时影响 `vThin` 后期编码） |
| `PanelContrast` | `float` | `1.00` | `0..1` | 干态手绘大褶与褶顶亮边对比度 |
| `AbsorbTint` | `float` | `0.38` | `0..1` | 湿布吸水压暗与湿润边缘冷紫晕染强度。过高会让肤色显得发灰 |
| `FilmGloss` | `float` | `0.82` | `0..1` | 折脊对齐水膜反光强度，同时控制湿态粗糙度向 `0.23` 靠拢的程度 |
| `Droplet` | `float` | `0.52` | `0..1` | 跟踪水珠亮尖总体强度倍率（传入 `RainTips.ush`） |
| `DepthRange` | `float` | `5.2` | `1.01..12.0` cm | 内层间隙透色衰减上限，同时决定双层深度过滤窗 `max(6.5, DepthRange * 2.2)` |
| `UnderTint` | `FLinearColor` | `(0.20, 0.63, 0.76, 1)` | 线性 RGB | **仅旧版 `M_V_Single`/`M_V_Double` 使用**的纯色打底布衬色；新版真实内层材质不读此项 |
| `BorderTint` | `FLinearColor` | `(0.082, 0.082, 0.19, 1)` | 线性 RGB | **仅旧版材质使用**的纯色裙布衬色 |

### 2. 湿布形变、拉褶与皮肤水珠（`Veil|Rain`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `RainDetail` | `bool`（只读） | `true` | `true` / `false` | 是否启用雨湿精修版（`MI_V_Rain*` + 皮肤水珠）。通过 `SetRainDetail(bool)` 切换 |
| `ClothPull` | `float` | `0.92` | `0..1` | 顶点级湿布内收幅度（乘以 `T_VeilPull.R * 1.0 cm`）。设为 `0` 可完全禁用几何形变 |
| `TensionFold` | `float` | `0.92` | `0..1` | 湿态拉褶暗谷、洁白抬起褶脊与断续反光带总强度 |
| `DropSpark` | `float` | `0.90` | `0..1` | 6 枚移动水珠头部高光尖端强度 |
| `FaceWater` | `float` | `0.00` | `0..1` | 面部持续湿度下限（与一次性 `SplashSkin` 脉冲取较大值） |
| `LeftHandWater` | `float` | `0.00` | `0..1` | 左手持续湿度下限 |
| `RightHandWater` | `float` | `0.00` | `0..1` | 右手持续湿度下限 |
| `SkinGloss` | `float` | `0.78` | `0..1` | 皮肤（脸、手、颈部锁骨、前臂）水膜光泽强度 |
| `SkinDrops` | `float` | `0.96` | `0..1` | 脸颊与手部滑动水珠强度（颈部与前臂仅水膜，无滑滴） |
| `SkinDrying` | `float` | `0.23` | `>= 0` `/s` | 短暂皮肤湿度的每秒指数衰减率（半衰期约 `3.01 s`）；`0` 为永不干 |
| `SkinDropSpeed` | `float` | `1.00` | `0..3` | 脸颊与手部水滴下滑速度倍率（手部根据腕到中指根高差自动决定流向） |

### 3. 动态水迹、分区湿度与干燥（`Veil|Water` & `Veil|Drying`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `Wetness` | `float` | `0.00` | `0..1` | 整件衬衫手动湿度下限 |
| `Front` / `Back` / `Collar` | `float` | `0.00` | `0..1` | 前片 / 后片 / 翻领手动湿度下限，写入 `ZoneWet.xyz` |
| `LeftSleeve` / `RightSleeve` | `float` | `0.00` | `0..1` | 左袖（含左袖口）/ 右袖（含右袖口）手动湿度下限，写入 `SleeveWet.xy` |
| `ImmersionGain` | `float` | `1.00` | `0..1` | 浸水通道（`Moisture.R`）显示增益，写入 `WetMix.x` |
| `SplashGain` | `float` | `1.00` | `0..1` | 命中水斑通道（`Moisture.G`）显示增益，写入 `WetMix.y` |
| `TrailGain` | `float` | `1.00` | `0..1` | 重力流痕通道（`Moisture.B`）显示增益，写入 `WetMix.z` |
| `FilmLevel` | `float` | `1.00` | `0..1` | 表面水膜通道（`Moisture.A` 及手动湿度的 0.74 倍）独立显示增益 |
| `WickHeight` | `float` | `1.65` | `0..4.0` cm | 水面浸入时的毛细吸水爬升上限。设为 `0` 可得到平直水位线 |
| `ImmersionDecay` | `float` | `0.16` | `>= 0` `/s` | 浸水衰减率（半衰期 ≈ `4.33 s`；注：`FVeilWet` 结构初值 `0.12`，运行时以组件为准） |
| `SplashDecay` | `float` | `0.105` | `>= 0` `/s` | 命中水斑衰减率（半衰期 ≈ `6.60 s`；结构初值 `0.14`） |
| `TrailDecay` | `float` | `0.16` | `>= 0` `/s` | 流痕衰减率（半衰期 ≈ `4.33 s`；结构初值 `0.20`） |
| `FilmDecay` | `float` | `0.57` | `>= 0` `/s` | 表面水膜衰减率（半衰期 ≈ `1.22 s`；结构初值 `0.55`） |

### 4. 运行控制与调试（`Veil`）

| 参数名 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `Mode` | `EVeilMode`（只读） | `Plain` | 当前运行档位（由 `SetMode` 切换；`-VeilLab` 默认设 `DoubleLayer`） |
| `AutoUpdate` | `bool` | `true` | 为 `true` 时在 `TG_PostUpdateWork` 自动使用本地首玩家相机更新；程序驱动/录制时设为 `false` |
| `EnableUnderCapture` | `bool` | `true` | 开关双层内层捕获（关闭时保留材质并自动回退至烘焙 `UnderColor`） |
| `SunVisibility` | `float` | `1.00` | 角色主日照可见度（自动更新模式由外部同步，手动模式由 `UpdateVeil` 传入） |
| `WaterSpeed` | `float` | `1.00` | 动态水迹、衰减与皮肤滑滴的时间倍率（演示末段用 `5.3` 加速干燥） |
| `DebugVeil` | `float` | `0.00` | `0` 最终成片；`>0.5` 湿度 RGBA 调试；`>1.5` 底层真实颜色 × 覆盖率调试 |
| `Uploads` / `Captures` | `int32`（只读） | `0` | 累计 `Moisture` 纹理上传次数 / 双层内层视图捕获次数 |

### 5. 材质专属与内部同步参数

**衬衫母材质（`M_V_RainSingle` / `M_V_RainDouble`）**：

- 静态美术参数：`MaskGain = 0.76`（Alpha 裁边系数）、`Specular = 0.253`、`InkWidth = 0.366`。
- 贴图参数槽：`Paint`、`FabricField`、`BackingMap`、`Moisture`、`UnderColor`、`UnderData`、`PullMap`、`InnerBuffer`（仅 Double）。
- 运行期自动写入参数（勿手改）：`FieldReady`、`InnerReady`、`CapProj`（`(CapMx, CapMy, 0, 0)`）、`VisibleSun`、`WetMix`、`ZoneWet`、`SleeveWet`、`Tip0..Tip5`（`(u, v, strength, 1)`，最多 6 枚活跃水珠头部）。

**湿态皮肤母材质（`M_V_RainSkin`）**：

- 实例配置：`Paint`、`Coverage`、`Part`（`0` 脸 / `3` 身体）、`EyeID`（`0` 常规）、`Gain`（`1.0`）、`SkipShadow`（脸 `1.0` / 身体 `0.0`）、`Stroke`（脸 `0.33` / 身体 `0.31`）、`Dielectric`（脸 `0.06` / 身体 `0.19`）。
- 运行期同步：`SkinWater = (Face, LeftHand, RightHand)`、`RainTime = (SkinClock, HandDownL, HandDownR)`、`SkinGloss`、`SkinDrops`。

**内层代理母材质（`M_V_Proxy`）**：`Paint`（`T_V_BodyNew` / `T_V_Bottoms`）、`IsSkirt`（`0` = Liner / `1` = SkirtID）。

### 6. 典型配方与调参排错表

| 风格预设 | `DryTransfer` | `WetTransfer` | `ThroughLight` | `AbsorbTint` | `ClothPull` | `TensionFold` | `DepthRange` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 标准湿透白衬衫（默认） | `0.30` | `0.76` | `0.96` | `0.38` | `0.92` | `0.92` | `5.2` |
| 极薄白纱 / 轻透夏装 | `0.42` | `0.88` | `1.00` | `0.24` | `0.95` | `0.85` | `6.5` |
| 偏厚棉布 / 制服外衣 | `0.12` | `0.45` | `0.42` | `0.52` | `0.55` | `0.70` | `3.2` |
| 低配零形变模式（保留褶皱感） | `0.30` | `0.76` | `0.96` | `0.38` | `0.00` | `0.92` | `5.2` |

| 常见画面问题 | 优先排查与调整 |
| --- | --- |
| 干态内衣透得太明显 | 降低 `DryTransfer`（`0.12..0.22`），或降低 `T_VeilField.R` |
| 湿透后皮肤发灰、发脏 | 降低 `AbsorbTint`（`0.20..0.38`），检查 `T_VeilUnderColor` 是否误设为 Linear |
| 蓝内衣轮廓太糊或边缘发黑 | 缩小 `DepthRange`（`3.5..4.5`），确认 `T_VeilUnderColor` 做足 16+12 轮扩边且 `DoubleLayer` 已对齐 `CapProj` |
| 抬臂或侧转出现大片白色错误块 | 检查 `CapProj` 是否每帧更新、视口宽高比变化时 `View.ViewToClip` 与 `CapProj` 是否匹配，按 `D` 切到 `DebugVeil=2` 核查 `InnerBuffer` |
| 湿布收紧出现穿模或缝隙裂开 | 降低 `ClothPull`；烘焙检查 `BakeRain.py` 是否保持 `3.8 mm` 安全间隙及分离 UV 缝顶点锁 0 |
| 霓虹夜场残留阳光暖边 | 检查 `SunVisibility` 与角色 `PartAccess.r` 是否归零；确认 `VeilLight.ush` 使用的仍是 `/Game/Veil/Post/M_BloomInk` |

---

## 四、从零制作此类材质的完整生产流程

### 阶段 1：源模型与原画贴图准备

1. 外衣（衬衫）、身体+内衣（`Body`）与下装（`Bottoms`）保持分层独立网格与材质槽，静止姿态下外衣与内层之间建议保留 **≥ 5 mm** 真实间隙，避免未受湿时穿插。
2. `T_V_BodyNew` 上直接绘制皮肤与内衣，可见躯干保持 `Alpha = 1`；若需要从自有 VRM 提取原图，运行：
   ```powershell
   python Pipeline\Veil\pigments.py "角色文件夹路径"
   ```

### 阶段 2：导出主模型与 `VLining` 代理并导入 UE

1. 使用 Blender 5.2（`--factory-startup`）运行 [build.py](../Pipeline/Veil/build.py) 生成 `VOld.fbx`、`VNew.fbx` 与 `VLining.fbx`，自动写入 `UV0`、`RestXZ`、`RestY` 三套 UV 并校验 109 骨骼绑定误差 `< 0.0002 cm`：
   ```powershell
   blender --factory-startup --background --python Pipeline\Veil\build.py -- "角色文件夹路径"
   ```
   仅重导内层代理时，在末尾追加 `VLining`。
2. 在 UE 命令行执行 [Import.py](../Pipeline/Veil/Import.py) 导入到 `/Game/Veil/`（仅重导代理时加 `-OnlyLining`）：
   - 核查主网格 `Tops` 槽位已保留 LOD0 CPU 访问；
   - 核查 `VLining` 仅含 `['Liner', 'Bottoms']` 两槽，骨骼与 `VNew` 完全一致。

### 阶段 3：烘焙五张数据控制图

1. 运行 [BakeVeil.py](../Pipeline/Veil/BakeVeil.py) 生成 `T_VeilField.png`、`T_VeilLining.png`、`T_VeilUnderColor.png`、`T_VeilUnderData.png` 与 `VeilPoints.json`（可选传第二个 VRM 校验几何与 UV 完全一致）：
   ```powershell
   python Pipeline\Veil\BakeVeil.py "角色文件夹/主角色.vrm" "角色文件夹/对照角色.vrm"
   ```
2. 运行 [BakeRain.py](../Pipeline/Veil/BakeRain.py) 生成 `T_VeilPull.png`：
   ```powershell
   python Pipeline\Veil\BakeRain.py "角色文件夹/主角色.vrm"
   ```
3. **关键避坑与美术手绘替代准则**：
   - **禁止 RGBA 整图缩放**：Pillow 对 RGBA 执行双线性缩放时会按 Alpha 预乘，导致 `A=0`（非裙区）的 `R/G/B` 被清零。`BakeVeil.py` 已改为逐通道以 `'L'` 模式独立缩放后堆叠；若美术在 Photoshop/Substance 中导出，务必取消预乘或拆通道导出。
   - **扩边防 Mip 黑边**：`T_VeilUnderColor` 必须在 512 阶段做 16 轮命中色外扩，升采到 2048 后再做 12 轮 UV 岛外扩；其余数据图至少做 9 轮外扩。
   - **水密防撕裂**：`T_VeilPull.R` 对跨 UV 缝拆分顶点必须锁为 `0`，且严格满足 `travel_mm <= max(0, dist_mm - 3.8 mm)`。
   - **手绘替代方式**：若不使用 Python 脚本，可在 Substance Painter/Blender 中按 UV0 直接绘制上述通道——`Field.R` 画双层压暗、`Field.G` 画透光薄度、`Lining.B` 画无缝纤维噪波、`Lining.A` 用纯色不抗锯齿填 `round(zoneID/8*255)`、`Pull.G` 以 `128` 为中性画拉褶明暗、`Pull.B` 在褶脊抬起处画窄白带。

### 阶段 4：构建材质母版、实例与专用后期

1. **重建第一版基座材质与 `M_V_Proxy`**（使用 `UnrealEditor-Cmd.exe` 执行 [CreateLooks.py](../Pipeline/Veil/CreateLooks.py) 并传入 `-ReimportVeil`；若加 `-OnlyShirt` 则跳过代理重建）：
   ```powershell
   UnrealEditor-Cmd.exe Aster\Aster.uproject /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%CD%\Pipeline\Veil\CreateLooks.py" -ReimportVeil
   ```
   > 若改写了 `M_V_Proxy`，请勿在 `CreateLooks.py` 中对 `TextureSampleParameter2D` 的默认 `RGB` 引脚接 `ComponentMask(a=True)`（会导致编译失败回落灰格）；当前已改为直接连接引脚 `'A'` 至 `proxy_mask` 的 `PaintA`。
2. **构建湿态精修材质与专用后期（重跑过 `CreateLooks.py` 后必须最后再跑一次 `CreateRain.py` 恢复湿态后期）**：
   ```powershell
   UnrealEditor-Cmd.exe Aster\Aster.uproject /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%CD%\Pipeline\Veil\CreateRain.py" -ReimportVeil
   ```
   脚本 [CreateRain.py](../Pipeline/Veil/CreateRain.py) 会自动重导 `T_VeilPull`、`T_VeilField`、`T_VeilUnderColor`、`T_VeilUnderData`（带 `-ReimportVeil` 标记），生成 `M_V_RainSkin`、`M_V_RainSingle`、`M_V_RainDouble` 及对应实例，并修补 `/Game/Veil/Post/M_BloomInk`。
3. **色彩标定同步**：若调整了内层皮肤、内衣或裙子色温，需同步检查 [BakeVeil.py](../Pipeline/Veil/BakeVeil.py)（单层/回退：`skin [1.01,0.90,0.84]`、`bra pow(rgb,[1.32,1.14,1.02])*[0.80,0.91,1.00]`、`skirt [0.85,0.87,0.97]`）与 [CreateLooks.py](../Pipeline/Veil/CreateLooks.py) 的 `M_V_Proxy`（实时双层：`skin [1.03,0.90,0.84]`、`bra pow(c,[1.38,1.18,1.05])*[0.70,0.87,1.02]`、`skirt [0.82,0.84,0.96]`），确保单/双层切档色相一致。

### 阶段 5：蓝图 / C++ 接入与事件驱动

在角色上添加 [UAsterVeilComponent](../Aster/Source/Aster/AsterVeilComponent.h)，完整 `BlueprintCallable` 接口如下：

| 函数签名 | 调用时机与说明 |
| --- | --- |
| `bool AttachShirt(USkeletalMeshComponent* InMesh, FName MaterialSlot, USkeletalMesh* LiningOnly)` | 初始化绑定 `Tops` 槽与代理网格（单层可传 `nullptr`），缓存原材质与 `Face`/`Body` 槽 |
| `void SetRainDetail(bool Enabled)` | 切换精修湿态材质（`true`）与第一版对照材质（`false`），自动重置并重绑当前档位 |
| `bool SetMode(EVeilMode NewMode)` | 切换 `Plain` / `Single` / `DoubleLayer`；缺代理时返回 `false` 并保留原状态 |
| `void WaterPlane(bool Enabled, float WorldZ)` | 进入/离开水体时更新世界水位（cm）。离开时**必须**传 `false` |
| `void SplashAt(FVector Position, float RadiusCm=6, float Amount=1, float FlowCm=18, float Speed=10)` | 水枪/雨滴世界空间命中，沿蒙皮表面下坡生成最多 16 条流痕（最近 6 条带亮尖） |
| `void SplashUV(FVector2D UV, float RadiusCm=6, float Amount=1, float FlowCm=18, float Speed=10)` | 已知衬衫 UV0 时的直接命中接口 |
| `bool PickShirt(FVector Origin, FVector Direction, FVector& SurfacePosition)` | 演示用衬衫射线拾取（正式游戏请直接用物理碰撞结果调 `SplashAt`） |
| `void SplashSkin(float FaceAmount, float LeftHandAmount, float RightHandAmount)` | 独立施加一次面部/左右手湿润脉冲（`0..1`），不会从衬衫命中自动扩散到皮肤 |
| `void ClearWater()` | 彻底清空衣料与皮肤水迹、手动分区值并还原干态皮肤材质 |
| `void UpdateVeil(float Dt, UCameraComponent* Camera, float VisibleSun=1)` | 关闭 `AutoUpdate` 时每帧在骨骼与相机刷新完毕后手动调用，传入该角色日照可见度 |

### 阶段 6：新角色与新服装迁移清单

以下 7 处逻辑绑定了参考白衬衫样本的拓扑、UV 与骨架，换角色或换装时需逐项替换：

1. [BakeVeil.py](../Pipeline/Veil/BakeVeil.py)：`mesh_grid()` / `bake()` 中的 UV0 分区阈值、门襟/口袋/过肩坐标及 `folds()` 干褶笔画；`bake_under_layers()` 的内衣蓝色判别式与色温系数。
2. [BakeRain.py](../Pipeline/Veil/BakeRain.py)：胸峰/前胸/后背/袖片/下摆的静止空间高度区间、`stroke()` 湿态拉褶笔画坐标以及门襟/口袋/翻领保护区。
3. [CreateLooks.py](../Pipeline/Veil/CreateLooks.py)（`M_V_Proxy`）：`RestXZ` 裁剪框（`|x| <= 54.5, z ∈ [65, 134.5]`）、蓝色内衣 `braW` 判别与色彩标定系数。
4. [CreateRain.py](../Pipeline/Veil/CreateRain.py)（`M_V_RainSkin`）：手臂遮挡保护 `Covered arm guard` 中的 `arm ∈ [19, 48]` 与 `1 - RestXZ.y <= 0.51`。
5. [RainSkin.ush](../Pipeline/Veil/RainSkin.ush)：脸颊（`y ∈ [131, 146]`）、手部（`|x| >= 54`）、颈部/锁骨与前臂的静止坐标范围，以及 5 枚面部水珠避开眼口的起点。
6. [RainTips.ush](../Pipeline/Veil/RainTips.ush)：袖片与衣身方向判别 `t.y < 0.206`（新图集按袖子 UV 朝向修改）。
7. [AsterVeilComponent.cpp](../Aster/Source/Aster/AsterVeilComponent.cpp)：手部重力积分骨骼名 `J_Bip_L_Hand` / `J_Bip_L_Middle1` / `J_Bip_R_Hand` / `J_Bip_R_Middle1`，以及材质槽名 `Face`、`Body`、`Liner`、`Bottoms`。

---

## 五、调试、回归验证、开销与已知边界

### 1. 交互预览按键与启动参数

导入角色并生成 `M_V_*` 材质后，可通过 `-VeilLab` 启动 [VeilLab.inl](../Aster/Source/Aster/VeilLab.inl) 预览（加 `-VeilMode=2 -VeilAuto` 开启默认双层自动演示）。

| 按键 | 操作 |
| --- | --- |
| `1` / `2` / `3` | 切换 `Plain` / `Single` / `DoubleLayer`（旧版仅支持前两档） |
| `←` / `→` | 切换 5 个预设机位与光照（正午 / 夕阳 / 侧转 / 背面 / 双色霓虹） |
| `空格` / `A` / `R` | 暂停时间 / 重播 8 秒循环演示 / 清空水迹与手动值并回到手动 |
| `鼠标左键` / `Q` / `E` / `F` | 拾取衬衫命中 / 喷左袖 / 喷右袖 / 喷前片下缘 |
| `I` / `O` | 面部 / 双手独立施加一次性水珠脉冲 |
| `P` / `Y` | 切换 `ClothPull`（`0` 与 `0.88`） / 切换新旧湿态材质（`RainDetail`） |
| `W` / `↑` / `↓` | 开关虚拟水面，升降 `3 cm`（初始 `93 cm`） |
| `U` | 一键切换上半身淋雨湿透（前 `0.88` / 后 `0.82` / 双袖 `0.90` + 皮肤水珠 `0.85`） |
| `Z` / `X` / `C` / `V` / `B` / `H` | 依次切换左袖、右袖、前片、后片、翻领、整件手动湿度（`0` / `1`） |
| `D` / `G` | 循环 `DebugVeil`（`0` / `1` / `2`） / 开关双层内层捕获 |

支持通过命令行覆盖本次实例参数（PowerShell 传参请给含 `=` 的参数加引号）：

```powershell
UnrealEditor.exe Aster\Aster.uproject /Game/Maps/Terrace -d3d12 -sm6 -game -windowed -ResX=1440 -ResY=900 -VeilLab "-VeilMode=2" "-VeilRig=1" "-ClothPull=0.92" "-TensionFold=0.92" "-DropSpark=0.90" "-SkinGloss=0.78" "-SkinDrops=0.96"
```

完整 CLI 参数：`-VeilMode=`、`-VeilRig=`、`-VeilAuto`、`-VeilBefore`、`-VeilNoUnder`、`-VeilDebug=`、`-VeilDryGain=`、`-VeilWetGain=`、`-VeilLight=`、`-VeilDepth=`、`-VeilAbsorb=`、`-ClothPull=`、`-TensionFold=`、`-DropSpark=`、`-SkinGloss=`、`-SkinDrops=`、`-SkinDropSpeed=`。

### 2. 编译与回归脚本

1. **编译本地模块**：先设置 `ASTER_UE59`（以及本机需要时的 `UE_SDKS_ROOT`），然后在 `Aster/Aster12/` 运行 [00-Build.cmd](../00-Build.cmd)。
2. **影片合成与校验脚本**：[Pipeline/Veil/Media/](../Pipeline/Veil/Media/) 提供 `RainShow.py`、`RainDetail.py`、`RainReview.html` 等工具，用于将 5 机位 240 帧 `Before`/`After` 序列合成为对比视频与 `QC.json`（不随公开仓库提交实拍影片）。

### 3. 验收清单

- [ ] **五机位光照**：正午干态看薄布轮廓透光与悬空空气感；夕阳看挥手时湿袖实时对齐与暖桃轮廓边；侧转看侧胸内衣绑带视差；背面看肩胛骨与腰线拉褶；双色霓虹确认无阳光暖边残留且 6.33 s 起加速干燥。
- [ ] **多宽高比对齐**：在 `16:10`（`1600 × 1000`）、`16:9`（`1920 × 1080`）与超宽屏 `2.39:1`（`2390 × 1000`）下切 `DoubleLayer` 并按 `D` 查看 `DebugVeil=2`，确认内层肤色/蓝内衣/深裙与外衣轮廓严丝合缝，无大片白色错位块。
- [ ] **零穿模与水密性**：`ClothPull=0.92` 全湿状态下检查胸前、腋下、袖口与下摆接缝无穿插裂口；按 `P` 对比有/无形变。
- [ ] **切换与释放**：从 `DoubleLayer` 切至 `Single` 后 `Captures` 不再增长；切至 `Plain` 后 `Captures` 与 `Uploads` 均停止增长且皮肤恢复原材质。
- [ ] **数据完整性**：`DebugVeil=1` 可清晰区分浸水（R）、流痕（R+G）、命中（B）与分区手动湿度；`DebugVeil=2` 清晰显示真实内层色 × 覆盖率。

### 4. 开销估算与已知边界

| 资源项 | 单人规格 | 备注 |
| --- | --- | --- |
| 静态数据图 | 5 张 `2048²` BC7 | 共享资产，开启 `NeverStream` |
| 动态湿图 `Moisture` | `384²` BGRA8 ≈ `576 KiB` | 仅受湿后创建；30 Hz 全量上传理论峰值 `16.875 MiB/s` |
| 内层捕获 `InnerBuffer` | `960 × 600` `PF_FloatRGBA` ≈ `4.39 MiB` | 仅 `DoubleLayer` 创建；外衣像素着色为 `1 + 5 + 13` 次贴图采样 |

**当前边界与合入主分支前待办**：

- `SUBSURFACE_COLOR` 的 `B = 239..247` 段与通用 AO 载荷位存在潜在冲突，合入默认角色主通道前需改为显式材质标记。
- `RainSpec.ush` 当前按 `GBufferB.b < 0.455` 触发皮肤水珠高光，后续若接入其他低粗糙度皮肤资产，需增加专用掩码隔离。
- 流痕求解器沿单张 UV 岛下坡搜索（最多保留 16 条路线、显示最近 6 枚亮尖），遇到不可跨越的 UV 展开缝会停止；暂不含跨岛流痕、自由落体水滴与飞溅粒子，亦未做布料物理重量与碰撞解算。
- 当前仅在 Windows UE 5.9 编辑器游戏模式、单相机、单主角下完成功能与画质验证；GPU 毫秒耗时、多人预算、打包与其它硬件平台需另测。
