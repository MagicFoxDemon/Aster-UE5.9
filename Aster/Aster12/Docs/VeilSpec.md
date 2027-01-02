# Aster Veil　通用有色薄布透光与湿布贴肤制作规范

**独立实验模块（不影响现有 Laseta / Weave 默认流程）。** 仅在传入 `-VeilLab` 或显式挂载 `UAsterVeilComponent` 时启用。当前版本已完成**“渲染管线 / 美术资产解耦”与“有色布料保色透湿”重构**：母材质 `M_V_RainSingle` / `M_V_RainDouble` **默认零资产开箱即用**（`UseBakedData = 0`、`LegacyPlacket = 0`），只需常规固有色贴图 `Paint`（及可选 1 张黑白灰度 `WetMask`）即可直接应用于任意有色、深色或黑纱/蕾丝服装；预烘焙实例 `MI_V_RainSingle` / `MI_V_RainDouble` 保持 `UseBakedData = 1`、`LegacyPlacket = 1`，完整兼容高精 5 张 2K 烘焙数据图与顶点安全内收。

> **仓库发布范围说明**：为遵守原始测试模型（VRoid VRM）的许可限制并控制仓库体积，本公开仓库仅包含 Veil 的 **C++ 运行时组件、HLSL 着色器、Python/Blender 烘焙与材质生成脚本、16×16 合成纯白兜底图**（`T_VeilWhiteMask.png`）、**通用后期材质**（`/Game/Veil/Post/M_BloomInk`、`MI_BloomInk`）及本技术文档；**不包含**源自测试 VRM 的角色模型（`*.fbx` / `VNew` / `VOld` / `VLining`）、原画贴图（`T_V_*`）、烘焙控制图（`T_VeilField` / `T_VeilLining` / `T_VeilUnderColor` / `T_VeilUnderData` / `T_VeilPull`）以及本地实拍视频（`Review/`、`ReviewRain/`）。请按第四章流程接入自有角色模型。

仅在 Windows、DX12、SM6、UE 5.9 AsterEditor 开发分支验证。本仓库是独立维护的 Unreal Engine 修改分支，使用引擎源码与资产遵循 [Epic EULA](../../../LICENSE.txt)。

[工程说明](../README.md) · [Weave 规范](Weave.md) · [衣装规范](WardrobeSpec.md) · [身体规范](BodySpec.md) · [初版烘焙与流痕说明](../Pipeline/Veil/VeilBake.md)

## 设计目标、管线/美术边界与档位对比

### 渲染管线 vs 美术资产职责边界

| 归属 | 负责内容 | 说明 |
| --- | --- | --- |
| **渲染管线与通用母材质**<br>（解决美术难以单独实现的能力） | 实时双层内层捕获与任意宽高比深度对齐（`InnerBuffer` + 13-tap 滤波）、有色布料光学模型（染料滤色 `DyeFilter` / 孔隙黑纱 `Porosity` / 湿润提饱和压深 `WetDeepen` / 按色相逆光）、统一 `0..1` 灰度湿度场 `WetField`（毛细干湿边界、锐利液膜高光、动态 `SPECULAR`）、动态 `Moisture` 水迹与流痕求解、皮肤水珠高光 | 保证挥臂/侧转视差准确、任意色相不发灰洗白、湿润边界与高光符合赛璐璐风格 |
| **美术资产与材质实例**<br>（美术完全自由可控） | 固有色/印花/门襟/领口结构（常规 `Paint`）、**湿润形状灰度遮罩 `WetMask`**（黑干白湿，支持全衣、上下半身、胸前水斑、垂直水渍或任意手绘形状）、可选厚薄/拉褶/孔隙贴图及高精 5 张烘焙控制图 | 无需修改 Shader 即可通过画图或调参自由决定“哪里湿、湿成什么形状、有多薄、是不是黑纱” |

### 三档运行模式对比

| 档位 | `EVeilMode` | 依赖资产 | 额外捕获 | 推荐用途 | 实际工作 |
| --- | --- | --- | --- | --- | --- |
| 普通干布 | `Plain` | 角色原材质或 `MI_V_Plain` | 无 | 远景、普通衣物 | 原生 Weave 布料，释放动态湿图与内层代理 |
| 真实单层 | `Single` | `M_V_RainSingle`（零资产默认）或 `MI_V_RainSingle` + 5 张 2K 数据图 | 无 | 常规游玩、多人中景、躯干被裁切的外部模型 | 零资产模式下使用默认光学估算与 `WetField` 灰度驱动；预烘焙模式下 GPU Mipmap 采样 `T_VeilUnderColor`（LOD `1.1..4.8`）与 `T_VeilUnderData` |
| 真实双层 | `DoubleLayer` | `M_V_RainDouble`（零资产默认）或 `MI_V_RainDouble` + 内层代理（可选 5 张数据图） | 每帧 1 次 `960 × 600` `PF_FloatRGBA` | 主角、近景特写、换装 | 实时渲染同骨架代理网格的线性内层色与深度，经投影对齐与 13-tap 距离自适应双边滤波合成，抬臂与侧转具有真实视差 |

> 切换 `Plain` 时暂停组件 Tick 并释放 `Moisture` 动态图与内层代理；`Single` 与 `DoubleLayer` 互切保留已有动态水迹。若将 `RainDetail` 设为 `false`，组件回退至第一版 `MI_V_Single` / `MI_V_Double`（仅用 `UnderTint` / `BorderTint` 纯色衬布近似，不支持形变、拉褶、有色染料滤色与皮肤水珠）。

---

## 一、所需资产与交付规范

Veil 支持两级资产交付：**最小零资产交付**（无需任何烘焙脚本，任意有色衣服立即可用）与 **高精预烘焙交付**（用于主角级近景白衬衫等需要厘米级内收形变与手绘褶皱的场景）。

### 0. 最小零资产交付（推荐起步方案）

| 资产 | 是否必需 | 色彩空间 / 格式 | 规格说明 |
| --- | --- | --- | --- |
| 服装原画 `Paint` | **必需** | sRGB（`true`） | 常规基础色贴图，Alpha 通道乘 `MaskGain` 驱动 `OpacityMask`；无需去色或单独绘制门襟/褶皱 |
| 自定义湿润遮罩 `WetMask` | 可选 | **Linear（`false`）**，Clamp，Bilinear | 按 `UV0` 绘制的黑白灰度图（R 通道：`0.0` 纯干、`1.0` 随主湿度完全湿透、中间灰度自动生成毛细干湿边界）。未提供时母材质默认绑定 16×16 合成纯白图 `T_VeilWhiteMask`（配合 `WetMaskMode = 0..4` 程序区域使用） |
| 实时内层代理网格 | 仅 `DoubleLayer` 需要 | 同骨架 `SkeletalMesh` | 渲染在布料内侧的身体/内衣/裙底等部位，用于 `InnerBuffer` 实时捕获 |

### 1. 高精预烘焙骨骼网格与三套 UV 通道（进阶可选）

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
| `0` | `UV0` | 原始贴图 UV（V 翻转 `1 - v`） | 直接采样 | 原画贴图、`WetMask` 灰度遮罩、5 张烘焙数据图、动态 `Moisture` 湿图与流痕求解 |
| `1` | `RestXZ` | `(x / 200 + 0.5, z / 200)` | `x = (RestXZ.x - 0.5) * 200`<br>`z = (1 - RestXZ.y) * 200` | `M_V_Proxy` 剔除头手（`\|x\| <= 54.5` 且 `z ∈ [65, 134.5]`）、`M_V_RainSkin` 手臂穿插保护、[RainSkin.ush](../Pipeline/Veil/RainSkin.ush) 部位定位 |
| `2` | `RestY` | `(y / 200 + 0.5, 0.5)` | `z_fwd = (0.5 - RestY.x) * 200` | `RainSkin.ush` 脸颊正前向深度判别与手掌水珠坐标 |

> 说明：在 [build.py](../Pipeline/Veil/build.py) 的 Z-up 坐标系中，角色左右为 `X`、前后为 `Y`、高度为 `Z`；进入 `RainSkin.ush` 时将 `RestXZ` 与 `RestY` 还原到绑定空间厘米向量 `p = (x, height, z_fwd)`。

### 2. 原画贴图清单（高精预烘焙角色）

源图由 [pigments.py](../Pipeline/Veil/pigments.py) 从自有 VRM 提取至 `Pipeline/Veil/Color/`（不随公开仓库提交），导入 `/Game/Veil/Maps/T_V_*`：

- `T_V_Tops`：衬衫固有色与裁边遮罩（Alpha 通道乘 `MaskGain` 驱动 `OpacityMask`）。
- `T_V_BodyNew`：身体贴图，包含皮肤与内衣实绘像素，Alpha 控制可见躯干区域（用于烘焙过滤与 `MI_V_Liner` 裁剪）。
- `T_V_Bottoms`：深色格纹百褶裙贴图（兼用于 `MI_V_SkirtID` 与内层烘焙）。
- `T_V_Face`、`T_V_BodyOld`、`T_V_Mouth`、`T_V_Iris`、`T_V_Highlight`、`T_V_White`、`T_V_Brow`、`T_V_Eyeline`、`T_V_Shoes`、`T_V_Tie`、`T_V_Hair1..4`：角色其余部位原画。注意 `MI_V_RainBodyNew` 的 `Coverage` 槽位复用 `T_V_BodyOld` 作为身体可见遮罩。

### 3. 五张 Veil 专用烘焙数据图（2048 × 2048，BC7，仅 `UseBakedData = 1` 需要）

按第四章进阶流程烘焙后导入 `/Game/Veil/Maps/`，统一设置：`Compression = TC_BC7`、`AddressX/Y = TA_CLAMP`、`NeverStream = true`、`MipGenSettings = TMGS_SIMPLE_AVERAGE`、**禁止 Alpha 预乘**。另附随仓库提供的 `T_VeilWhiteMask.png`（`16 × 16` 合成纯白线性图，供 `WetMask` 默认槽位绑定）。

| 贴图资产 | 色彩空间（UE `sRGB`） | R | G | B | A |
| --- | --- | --- | --- | --- | --- |
| `T_VeilField` | Linear（`false`） | `clothTransferAllow`：允许混入内层的程度（单层衣片 ~0.98；门襟/口袋/过肩双层压低至 0.14–0.20；翻领/袖口 ≤ 0.08） | `backlightThinness`：逆光薄度许可（叠 3D 纤维噪声并避开褶脊） | 干态手绘大褶（`0.5` 中性，`<0.5` 偏冷凹褶，`>0.5` 亮转面） | `crest`：干态外褶窄亮边权重 |
| `T_VeilLining` | Linear（`false`） | 旧版单层内衬权重（保留兼容） | 旧版静态径向裙布混合权重（保留兼容） | `fiber`：静止 3D 空间无缝 `fbm` 纤维吸水偏好（跨袖缝与后中缝连续） | `zoneID / 8.0`：分区编号（见下表） |
| `T_VeilUnderColor` | **sRGB（`true`）** | 经色温标定的真实内层色 R（暖桃肤色 / 天蓝内衣 / 深格纹裙） | 同左 G | 同左 B（经 16 轮命中色外扩 + 12 轮 UV 岛外扩防黑边） | `bodyCoverage`：5 射线 18° 内向锥体覆盖率 × 28–62 mm 间隙衰减 |
| `T_VeilUnderData` | Linear（`false`） | 静止态最短内层间隙 `dist_mm / 45.0`（像素端 `gapCm = R * 4.5`） | `skinMask`：皮肤类别权重 | `braMask`：蓝色内衣类别权重 | `skirtMask`：深裙类别权重（降低裙区褶脊泛白权重） |
| `T_VeilPull` | Linear（`false`） | 湿布安全内收上限 `travel_mm / 10.0`（硬约束 `travel_mm <= max(0, dist_mm - 3.8 mm)`，分离 UV 缝顶点锁 0） | `tensionFold`：带正负湿态拉褶（`0.502` 中性，`<0.5` 冷紫贴肤凹谷，`>0.5` 抬起折脊） | `relief`：洁白抬起褶脊/空气囊遮罩 | `band`：断续水膜反光带遮罩 |

`T_VeilLining.A` 的离散分区编号（仅 `UseBakedData = 1` 且 `WetMaskMode = 0` 时读取；着色器按零级点采样 `(floor(UV0 * 2048.) + .5) / 2048.` 取 `round(A * 8.)`，严禁跨区插值）：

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
| `/Game/Veil/Post/M_BloomInk`、`MI_BloomInk` | **已提供** | Veil 专用后期 | 克隆自 `/Game/Bloom/Weave/`（含完整 `PairSkin` / `EyeBalance` / `DuoLight` 块，10 项标量均为 `1.0`），在锚点 `float litPlane=0.;` 前注入色相感知 [VeilLight.ush](../Pipeline/Veil/VeilLight.ush) 与 [RainSpec.ush](../Pipeline/Veil/RainSpec.ush) |
| `/Game/Veil/Maps/T_VeilWhiteMask` | **已提供** | `WetMask` 默认兜底图 | `16 × 16` 合成纯白线性图（`Pipeline/Veil/T_VeilWhiteMask.png`），零资产默认安全绑定 |
| `/Game/Veil/Looks/M_V_RainSingle` | 脚本生成 | **零资产通用单层母材质** | 默认 `UseBakedData = 0`、`LegacyPlacket = 0`，新增 `WetField` 共享节点与动态 `SPECULAR`（`0.253 → 0.62`） |
| `/Game/Veil/Looks/MI_V_RainSingle` | 脚本生成 | VNew 预烘焙单层实例 | 显式设置 `UseBakedData = 1`、`LegacyPlacket = 1` |
| `/Game/Veil/Looks/M_V_RainDouble` | 脚本生成 | **零资产通用双层母材质** | 默认 `UseBakedData = 0`、`LegacyPlacket = 0`，接入共享 `WetField` + `InnerProbe`（13-tap 滤波）与动态 `SPECULAR` |
| `/Game/Veil/Looks/MI_V_RainDouble` | 脚本生成 | VNew 预烘焙双层实例 | 显式设置 `UseBakedData = 1`、`LegacyPlacket = 1` |
| `/Game/Veil/Looks/M_V_RainSkin`、`MI_V_RainFace`、`MI_V_RainBodyNew`、`MI_V_RainBodyOld` | 脚本生成 | 湿态皮肤材质 | 受湿时替换 `Face`/`Body` 槽；新增 `ArmGuard` 标量（默认 `1.0`）动态开关手臂遮挡裁剪 |
| `/Game/Veil/Looks/M_V_Plain`、`MI_V_Plain` | 脚本生成 | 普通干布档（`Plain`） | 仅含 [BaseFabric.ush](../Pipeline/Veil/BaseFabric.ush)，无湿态与内层输入 |
| `/Game/Veil/Looks/M_V_Proxy`、`MI_V_Liner`、`MI_V_SkirtID` | 脚本生成 | 内层代理材质 | `MSM_UNLIT` Masked Two-Sided，`IsSkirt=0` 绑 `T_V_BodyNew`，`IsSkirt=1` 绑 `T_V_Bottoms` |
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
| 衬衫厚结构（领、袖口、门襟、口袋） | `226 / 122` | `239`（`thinSrc < 0.14`，关闭透光） |
| 背后有身躯的薄布（及零资产通用服装） | `226 / 122` | `240..243`（主体保持实体，仅叠柔和轮廓边） |
| 悬空空气间隙薄布（仅 `UseBakedData = 1`） | `226 / 122` | `244..247`（逆光下叠奶油金透亮发光；零资产模式下强制 `airFactor = 0` 以消除蓬裙腿缝亮块） |
| 脸部皮肤（`Part=0`） | `185 / 19` | `255 * min(lit, fringe)`（保留 SDF 脸部明暗与刘海投影） |
| 身体皮肤（`Part=3`） | `209 / 39+16*tier` | `57`（高光允许档） |

- **薄度连续化防色斑**：[CreateRain.py](../Pipeline/Veil/CreateRain.py) 的 `Single cel receiver` 计算 `thinSrc = UseBakedData > .5 ? Field.g : saturate(ClothThinness)` 与 `vThin = smoothstep(.12, .72, thinSrc) * saturate(Transmission * SunAccess)`，消除低角度夕阳下噪声跨越整数 `240..243` 造成的量化斑块。
- **水珠高光尖端（[RainSpec.ush](../Pipeline/Veil/RainSpec.ush)）**：在后期通道检查 `tagged && (face || id==209.)` 且 `GBufferB.b < 0.455`（[RainTone.ush](../Pipeline/Veil/RainTone.ush) 仅在微小水珠尖端将粗糙度压低至 `0.112`），叠加随日光与局部灯门控的高光反射。
- **描边线宽**：通过 `u.AsterTools.wire_zero` 编码 `-1 - saturate(Width)`，写入 `GBufferD.a = 160..191`。
- **CPD 槽位（[Receiver.ush](../Pipeline/Veil/Receiver.ush) 与着色器读取）**：`0` 头部中心 `Center`、`2.yzw` 局部主灯方向、`3.y/.z` 暗度/局部灯占比 `LocalShare`、`16` 角色前向 `Forward`、`20` 角色右向 `Side`。在 `WetMask.ush` 与 `RainOffset.ush` 中，当 `Center` 未写入（`dot(Center, Center) <= 1.0`）时自动回落至 `ObjectPositionWS + float3(0., 0., 138.)`，无 CPD 驱动也可独立运行。

### 3. `DoubleLayer` 预曝光抵消与任意宽高比投影对齐

1. **预曝光抵消**：UE `BasePass` 会对 `Unlit` 自发光乘以预曝光。`Capture` 强制使用 `AEM_Manual`、`AutoExposureApplyPhysicalCameraExposure = false`、`AutoExposureBias = 0`；同时 `M_V_Proxy` 的 `EMISSIVE_COLOR` 输出乘以 `ResolvedView.OneOverPreExposure`，使 `InnerBuffer` 保存真实线性反照率。暗部裙色兜底 `max(..., 0.008)`，保证深格纹裙严格高于 `Layers.ush` 的有效色阈值 `0.004`。
2. **动态投影匹配（修复非 16:10 / 2.39:1 超宽屏白块错位）**：项目默认 `AspectRatio_MaintainYFOV`，[AsterVeilComponent.cpp](../Aster/Source/Aster/AsterVeilComponent.cpp) 每帧通过 `FMinimalViewInfo::CalculateProjectionMatrixGivenViewRectangle` 读取真实视口宽高与 `AspectRatioAxisConstraint`，计算覆盖主视口 100% 范围的水平角与投影系数：

   ```text
   MainMx = abs(Proj.M[0][0]), MainMy = abs(Proj.M[1][1]), RtAspect = 960 / 600 = 1.6
   TanHalfX = max(1 / MainMx, RtAspect / MainMy)
   CapHFOV  = clamp(2 * atan(TanHalfX) in deg, 5, 170)
   CapMx    = 1 / tan(CapHFOV / 2), CapMy = CapMx * RtAspect
   CapProj  = (CapMx, CapMy, 0, 0)
   ```

   着色器 [Layers.ush](../Pipeline/Veil/Layers.ush) 与 [CreateRain.py](../Pipeline/Veil/CreateRain.py) 的中心深度读取按 `sampleV = saturate(0.5 + (uvMain - 0.5) * projRatio)` 精确对齐 `InnerBuffer`。

3. **两阶段 13-tap 距离自适应双边滤波**（[Layers.ush](../Pipeline/Veil/Layers.ush)，由共享上游 `InnerProbe` 节点计算一次同时供给 `RainCloth.ush` 与 `Single cel receiver`）：
   - **Stage 1**：中心 + 上下左右 `±2 px` 共 5 点采样，用 `d = pr.a - OuterDepth` 在 `[-0.35 cm, max(6.5, DepthRange * 2.2)]` 区间内估算局部表面间隙 `estGap`，计算自适应半径 `blurStep = lerp(3.5, 2.0, wetA * (1 - smoothstep(0.6, 3.0, estGap)))`（相比旧版 `3.2 → 1.8` 略微柔化边缘以消除锯齿）。
   - **Stage 2**：13 点加权高斯/泊松盘（中心 `1.0`、近十字 `0.82`、对角 `0.56`、远十字 `0.35`）过滤真实内层色与有效覆盖率 `liveCov = smoothstep(0.14, 0.94, validW / totalW) * smoothstep(0.02, 0.22, nvP)`。当 `InnerReady <= 0.5` 或未捕获有效像素时，安全回退到烘焙 `UnderColor`（或零资产默认估算）。

### 4. 统一 `WetField` 灰度驱动与光学合成链

```mermaid
flowchart LR
    W["共享节点 WetField<br/>(WetMask.ush)<br/>x=wetness y=film z=border w=noise"] --> B["像素阶段 InnerProbe<br/>(Layers.ush 实时 13-tap 或 Single Mipmap)"]
    W --> C["RainCloth.ush 有色布光学合成<br/>白布留白 / 湿润压深 / 染料滤色 / 黑纱孔隙 / 毛细边"]
    W --> D["RainGlint.ush (EMISSIVE)<br/>6 枚跟踪亮尖 + 锐利液膜高光"]
    W --> S["动态 SPECULAR<br/>0.253 → 0.62"]
    A["顶点阶段 RainOffset.ush<br/>(UseBakedData=1 时同步 WetMaskMode 内收)"] --> B
    B --> C
    C --> E["后期 M_BloomInk<br/>色相感知 VeilLight.ush + RainSpec.ush"]
    D --> E
```

#### `WetMaskMode` 六种统一灰度控制模式

`WetMask.ush` 统一将静态区域/灰度图与动态 `Moisture` RT（`eventsV = wetV.rgb * WetMix.rgb`）取 `max` 合并为 `soakedV`，并在 `0.025..0.78` 的任意灰度梯度上自动生成毛细干湿边界 `wetBorderV`；水膜 `filmV` 严格绑定至 `soakedV`（干区绝不出现水膜高光）。

| `WetMaskMode` | 名称 | 遮罩逻辑与 `WetParams` 语义 |
| --- | --- | --- |
| `0` | 全衣 | `UseBakedData > 0.5` 时按 `Lining.A` 离散分区查表（兼容 VNew 手动分区）；否则取 `masterWet`。中湿度段叠加 3D 无缝噪声起伏 |
| `1` | 上半身淋雨 | 自上而下带有机滴落前沿；`WetParams.x`（`0..1`）控制截止高度 `cutU = lerp(-84, -18, x)`（cm，相对 `Center`） |
| `2` | 下半身涉水 | 自下而上带毛细爬升前沿；`WetParams.x`（`0..1`）控制水位高度 `cutU = lerp(-88, -18, x)`（cm） |
| `3` | 局部水斑 | 3D 噪声扰动有机水渍；`WetParams.x` 横向偏移（`±17 cm`），`WetParams.y` 纵向高度（`lerp(-76, -16, y)`），`WetParams.z` 基准半径（有效半径 `max(5, z * 0.72)` cm） |
| `4` | 向下水渍流痕 | 前侧半球生成 2 条蜿蜒下流的水渍（末端带膨大水滴头）；`WetParams.x` 横向起点偏移（`±14 cm`），`WetParams.y` 下流长度（`uEnd = lerp(-32, -78, y)`） |
| `5` | 自定义灰度图 | 采样 `WetMask`（`UV0`）的 R 通道并乘 `masterWet`，黑干白湿，支持任意美术手绘水渍形状 |

> 顶点阶段 [RainOffset.ush](../Pipeline/Veil/RainOffset.ush) 仅在 `UseBakedData > 0.5` 时生效（零资产模式直接返回 `0`，避免未烘焙安全间隙的通用模型穿模）；启用时同步遵循 `WetMaskMode` / `WetParams` / `WetMask`，确保干区顶点完全静止。`WorldPosition` 使用 `WPT_EXCLUDE_ALL_SHADER_OFFSETS` 消除 WPO 循环依赖。

#### 有色布料保色透湿光学模型

1. **纯白留白压缩（[BaseFabric.ush](../Pipeline/Veil/BaseFabric.ush)）**：移除对所有衣服无条件乘灰 `(0.827, 0.828, 0.898)` 的旧逻辑，改为计算 `whiteRoll = smoothstep(.74, .96, rawLum) * (1. - smoothstep(.06, .22, rawSat))`，仅对纯白棉布柔和压至 `(0.84, 0.845, 0.90)`，彩色/深色布料保留 100% 原始固有色。
2. **湿润提饱和压深（`WetDeepen`）**：真实水填满纤维间隙后减少漫反射白光、色彩更浓郁。使用 `wetPow = pow(max(dryBase, .003), 1. + deepenW * (.55 + .55 * clothSat))` 与 `wetDim` 按彩度/暗度混合 `colorAmt`，防止有色湿布发灰。
3. **Beer-Lambert 染料滤色透射（`DyeFilter`）与深色干态抑制**：
   - `lumTrans = smoothstep(.04, .68, rawLum)`；零资产模式下干态透射乘以 `dryLumGate = lerp(smoothstep(.14, .68, rawLum), 1., Porosity)`，保证深色实织干裙不透腿。
   - `solidPass = lerp(1., lumTrans * lumTrans * .94 + .06, dyeW)`，`dyeTint = pow(max(clothRaw, .015), lerp(.45, .85, dyeW))`：白衬衫保持高透与蓝内衣/格纹裙清晰透出；深紫灰/藏青制服自然吸光，不被暖肤色染褐。
4. **织物孔隙度 / 黑纱模式（`Porosity`）**：`effPass = lerp(solidPass, 1., poreW)`，允许高孔隙网眼直穿底色，同时 `sheerAngle = lerp(angleV, pow(saturate(nvV), 1.25), poreW * .78)` 让黑纱/黑丝在掠射轮廓角自动变厚变浓。
5. **消除蓬裙硬边与亮块**：
   - 零资产模式下 `CreateRain.py` 的 `Single cel receiver` 始终连续编码 `240..243`（`airFactor = 0`）；
   - `silEdge` 与 `airOpen` 在 `UseBakedData <= 0.5` 时按 `whiteBack` 柔和衰减，彻底消除实时双层在腿缝/裙摆外侧产生的亮框与白色竖条；
   - [RainCloth.ush](../Pipeline/Veil/RainCloth.ush) 降低 BaseColor 广域加白水雾，将主要液膜反光移至 [RainGlint.ush](../Pipeline/Veil/RainGlint.ush)（`EMISSIVE_COLOR`：`pow(nh, 28.)` 核心高光 + `pow(nh, 8.)` 柔和宽光 + `pow(1-nv, 3.2)` 水膜边光，严格乘 `WetField.y * FilmGloss * (sun * VisibleSun + local * .45)`），同时将湿区粗糙度降至 `0.15`、动态 `SPECULAR` 抬升至 `0.62`。
6. **色相感知后期逆光（[VeilLight.ush](../Pipeline/Veil/VeilLight.ush)）**：白衬衫（`vWhiteMode ≈ 1`）数值 100% 不变（奶油金 / 暖桃边）；有色布使用归一化色相 `vClothNorm` 调制逆光并去掉深色亮度地板 `+.20`，确保红/蓝/深色薄布透出自身色相。
7. **毛细干湿边界**：`surfaceV *= 1. - wetBorderV * lerp(float3(.14, .12, .09), float3(.24, .21, .18), colorAmt) * saturate(AbsorbTint * 1.1 + .35)`，在任意平滑灰度梯度边缘自动形成色相安全的湿润压深线。

---

## 三、完整参数手册

### 1. 薄布、有色光学与透色外观（`UAsterVeilComponent` · `Veil|Look`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `DryTransfer` | `float` | `0.30` | `0..1` | 干态薄布轮廓透色强度（零资产深色实织布自动受 `dryLumGate` 抑制） |
| `WetTransfer` | `float` | `0.76` | `0..1` | 湿态贴合后的透色增量，与 `DryTransfer` 相加后按 `effPass` 调制 |
| `ThroughLight` | `float` | `0.96` | `0..1` | 逆光透射与轮廓散射边总强度（同时影响 `vThin` 后期编码） |
| `PanelContrast` | `float` | `1.00` | `0..1` | 干态手绘大褶与褶顶亮边对比度（仅 `UseBakedData = 1` 生效） |
| `AbsorbTint` | `float` | `0.38` | `0..1` | 湿布吸水压暗与毛细干湿边界深度。过高会让浅色布边缘偏重 |
| `DyeFilter` | `float` | `0.82` | `0..1` | **有色布染料滤色与吸光强度**。高值保留深色/彩色衣服真实吸光，低值偏向无色透明膜 |
| `Porosity` | `float` | `0.00` | `0..1` | **织物孔隙度（黑纱/蕾丝/黑丝模式）**。`0` 为实织布；调至 `0.55..0.85` 允许网眼直穿肤色并在边缘加厚 |
| `WetDeepen` | `float` | `0.48` | `0..1` | **湿润提饱和压深强度**。控制有色布料吸水后变深变浓郁的程度（不发灰） |
| `FilmGloss` | `float` | `0.82` | `0..1` | 液膜高光与粗糙度响应（湿区粗糙度降至 `0.15`，`SPECULAR` 抬至 `0.62`） |
| `Droplet` | `float` | `0.52` | `0..1` | 跟踪水珠亮尖总体强度倍率（传入 `RainTips.ush`） |
| `DepthRange` | `float` | `5.2` | `1.01..12.0` cm | 内层间隙透色衰减上限，同时决定双层深度过滤窗 `max(6.5, DepthRange * 2.2)` |
| `UnderTint` | `FLinearColor` | `(0.20, 0.63, 0.76, 1)` | 线性 RGB | **仅旧版 `M_V_Single`/`M_V_Double` 使用**的纯色打底布衬色；新版不读此项 |
| `BorderTint` | `FLinearColor` | `(0.082, 0.082, 0.19, 1)` | 线性 RGB | **仅旧版材质使用**的纯色裙布衬色 |

### 2. 湿布形变、拉褶与皮肤水珠（`Veil|Rain`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `RainDetail` | `bool`（只读） | `true` | `true` / `false` | 是否启用雨湿精修版（`MI_V_Rain*` + 有色光学 + 皮肤水珠）。通过 `SetRainDetail(bool)` 切换 |
| `bManageSkinMaterials` | `bool` | `true` | `true` / `false` | 是否允许组件在受湿/干燥时自动替换与还原 `Face` / `Body` 槽材质 |
| `ClothPull` | `float` | `0.92` | `0..1` | 顶点级湿布内收幅度（仅 `UseBakedData = 1` 生效，乘 `T_VeilPull.R * 1.0 cm`） |
| `TensionFold` | `float` | `0.92` | `0..1` | 湿态拉褶暗谷、洁白抬起褶脊与断续反光带总强度（仅 `UseBakedData = 1`） |
| `DropSpark` | `float` | `0.90` | `0..1` | 6 枚移动水珠头部高光尖端强度 |
| `FaceWater` / `LeftHandWater` / `RightHandWater` | `float` | `0.00` | `0..1` | 面部 / 左手 / 右手持续湿度下限（与一次性 `SplashSkin` 脉冲取较大值） |
| `SkinGloss` | `float` | `0.78` | `0..1` | 皮肤（脸、手、颈部锁骨、前臂）水膜光泽强度 |
| `SkinDrops` | `float` | `0.96` | `0..1` | 脸颊与手部滑动水珠强度（颈部与前臂仅水膜，无滑滴） |
| `SkinDrying` | `float` | `0.23` | `>= 0` `/s` | 短暂皮肤湿度的每秒指数衰减率（半衰期约 `3.01 s`）；`0` 为永不干 |
| `SkinDropSpeed` | `float` | `1.00` | `0..3` | 脸颊与手部水滴下滑速度倍率（手部根据腕到中指根高差自动决定流向） |

### 3. 统一湿度区域、遮罩、动态水迹与干燥（`Veil|Water` & `Veil|Drying`）

| 参数名 | 类型 | 默认值 | 有效范围 / 单位 | 说明与调参建议 |
| --- | --- | --- | --- | --- |
| `WetMaskMode` | `int32` | `0` | `0..5` | 统一湿度模式：`0` 全衣、`1` 上半身淋雨、`2` 下半身涉水、`3` 局部水斑、`4` 向下水渍流痕、`5` 自定义灰度图 |
| `WetParams` | `FLinearColor` | `(0.52, 0.72, 14.0, 1.0)` | — | 模式参数：`x` 高度/横向位置（`0..1`）、`y` 水斑高度/流痕长度（`0..1`）、`z` 水斑半径（cm） |
| `WetMaskTex` | `UTexture2D*` | `nullptr` | Linear 灰度图 | 仅 `WetMaskMode = 5` 时采样；为 `nullptr` 时自动绑定内部 2×2 纯白线性图 `DefaultWhiteMask` |
| `Wetness` | `float` | `0.00` | `0..1` | 整件服装主湿度下限（也是 `WetMask` 与程序形状的峰值倍率） |
| `Front` / `Back` / `Collar` | `float` | `0.00` | `0..1` | 前片 / 后片 / 翻领手动湿度下限，写入 `ZoneWet.xyz` |
| `LeftSleeve` / `RightSleeve` | `float` | `0.00` | `0..1` | 左袖（含左袖口）/ 右袖（含右袖口）手动湿度下限，写入 `SleeveWet.xy` |
| `ImmersionGain` / `SplashGain` / `TrailGain` | `float` | `1.00` | `0..1` | `Moisture` R/G/B 通道显示增益，写入 `WetMix.xyz` |
| `FilmLevel` | `float` | `1.00` | `0..1` | 表面水膜强度倍率（`saturate(FilmLevel * max(wetV.a, soakedV * .84))`） |
| `WickHeight` | `float` | `1.65` | `0..4.0` cm | 水面浸入时的毛细吸水爬升上限。设为 `0` 可得到平直水位线 |
| `ImmersionDecay` | `float` | `0.16` | `>= 0` `/s` | 浸水衰减率（半衰期 ≈ `4.33 s`；`FVeilWet` 初值 `0.12`，运行时以组件为准） |
| `SplashDecay` | `float` | `0.105` | `>= 0` `/s` | 命中水斑衰减率（半衰期 ≈ `6.60 s`；初值 `0.14`） |
| `TrailDecay` | `float` | `0.16` | `>= 0` `/s` | 流痕衰减率（半衰期 ≈ `4.33 s`；初值 `0.20`） |
| `FilmDecay` | `float` | `0.57` | `>= 0` `/s` | 表面水膜衰减率（半衰期 ≈ `1.22 s`；初值 `0.55`） |

### 4. 运行控制与调试（`Veil`）

| 参数名 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `Mode` | `EVeilMode`（只读） | `Plain` | 当前运行档位（由 `SetMode` 切换；`-VeilLab` 默认设 `DoubleLayer`） |
| `AutoUpdate` | `bool` | `true` | 为 `true` 时在 `TG_PostUpdateWork` 自动使用本地首玩家相机更新；程序驱动/录制时设为 `false` |
| `bArmGuard` | `bool` | `true` | 控制 `M_V_RainSkin` 手臂穿插保护开关（`ArmGuard` 标量），脱下外套时可关闭 |
| `EnableUnderCapture` | `bool` | `true` | 开关双层内层捕获（关闭时保留材质并安全回退） |
| `SunVisibility` | `float` | `1.00` | 角色主日照可见度（门控逆光透射与 `RainGlint` 液膜高光） |
| `WaterSpeed` | `float` | `1.00` | 动态水迹、衰减与皮肤滑滴的时间倍率 |
| `DebugVeil` | `float` | `0.00` | `0` 最终成片；`>0.5` 输出 `(wetnessV, wetBorderV, filmV)` 湿度/边界调试热图；`>1.5` 输出底层真实色 × 覆盖率 |
| `Uploads` / `Captures` | `int32`（只读） | `0` | 累计 `Moisture` 纹理上传次数 / 双层内层视图捕获次数 |

### 5. 材质专属与内部同步参数

**通用服装母材质（`M_V_RainSingle` / `M_V_RainDouble`）**：

- 静态开关与零资产默认参数：
  - `UseBakedData = 0.0`（母材质默认 `0` 零资产开箱即用；`MI_V_RainSingle` / `MI_V_RainDouble` 实例覆盖为 `1.0`）
  - `LegacyPlacket = 0.0`（是否绘制 VNew 专属 `UV0.x = 0.503` 门襟暗线；仅 VNew 实例设为 `1.0`）
  - `ClothAllow = 0.92`（零资产模式下允许透色系数）
  - `ClothThinness = 0.78`（零资产模式下逆光薄度系数）
  - `MaskGain = 0.76`（Alpha 裁边系数）、`Specular = 0.253`（干态基础高光，湿态动态升至 `0.62`）、`InkWidth = 0.366`
- 贴图参数槽：`Paint`（必需）、`WetMask`（默认 `T_VeilWhiteMask`）、`Moisture`、`FabricField`、`BackingMap`、`UnderColor`、`UnderData`、`PullMap`、`InnerBuffer`（仅 Double）。
- 运行期自动写入参数：`FieldReady`、`InnerReady`、`CapProj`、`VisibleSun`、`WetMix`、`ZoneWet`、`SleeveWet`、`WetMaskMode`、`WetParams`、`DyeFilter`、`Porosity`、`WetDeepen`、`Tip0..Tip5`；以及 CPD 向量 `Center`(0)、`Forward`(16)、`Side`(20)。

**湿态皮肤母材质（`M_V_RainSkin`）**：

- 实例配置：`Paint`、`Coverage`、`Part`（`0` 脸 / `3` 身体）、`EyeID`（`0` 常规）、`Gain`（`1.0`）、`SkipShadow`（脸 `1.0` / 身体 `0.0`）、`Stroke`（脸 `0.33` / 身体 `0.31`）、`Dielectric`（脸 `0.06` / 身体 `0.19`）、**`ArmGuard`（默认 `1.0`）**。
- 运行期同步：`SkinWater = (Face, LeftHand, RightHand)`、`RainTime = (SkinClock, HandDownL, HandDownR)`、`SkinGloss`、`SkinDrops`、`ArmGuard`。

**内层代理母材质（`M_V_Proxy`）**：`Paint`（`T_V_BodyNew` / `T_V_Bottoms`）、`IsSkirt`（`0` = Liner / `1` = SkirtID）。

### 6. 典型配方与调参排错表

| 风格预设 | `UseBakedData` | `DryTransfer` | `WetTransfer` | `DyeFilter` | `Porosity` | `WetDeepen` | `AbsorbTint` | `ClothPull` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 标准湿透白衬衫（VNew 预烘焙） | `1` | `0.30` | `0.76` | `0.82` | `0.00` | `0.48` | `0.38` | `0.92` |
| 有色实织棉 / 深色制服（零资产） | `0` | `0.30` | `0.76` | `0.82–0.92` | `0.00` | `0.48–0.62` | `0.38` | `0.00` |
| 黑纱 / 黑丝 / 蕾丝（零资产） | `0` | `0.30` | `0.76` | `0.82` | `0.65–0.85` | `0.42` | `0.30` | `0.00` |
| 极薄白纱 / 轻透夏装 | `0/1` | `0.42` | `0.88` | `0.65` | `0.20` | `0.28` | `0.24` | `0.00/0.95` |
| 局部水渍 / 自定义灰度图演示 | `0/1` | `0.30` | `0.76` | `0.82` | `0.00` | `0.48` | `0.38` | `0.00/0.92` |

| 常见画面问题 | 优先排查与调整 |
| --- | --- |
| 有色衣服开启透湿后发灰、洗白 | 确认未使用旧版 `SharedNeutralField`（`R=0,B=0,A=255`）；调高 `DyeFilter`（`0.82..0.95`）与 `WetDeepen`（`0.48..0.65`），降低 `Porosity` |
| 深色制服湿透后偏褐、干态裙摆透出腿影 | 确认 `UseBakedData=0`、`DyeFilter >= 0.80` 且 `Porosity = 0`；检查是否已重跑最新版 `CreateRain.py` |
| 蓬裙腿缝或左右外侧出现白色亮块/硬边 | 确认 `UseBakedData=0`（避免跳入 `vAir` 编码 `244..247`），并使用新版 `RainCloth.ush` 与 `Layers.ush` |
| 黑纱/黑丝不够通透或边缘不够浓 | 调高 `Porosity`（`0.65..0.85`），可同步略提高 `DryTransfer` |
| 自定义 `WetMask` 灰度图不生效 | 确认 `WetMaskMode = 5`、`Wetness > 0`，且贴图设置为 **Linear（`sRGB = false`）**、Clamp |
| 抬臂或侧转出现大片白色错误块 | 检查 `CapProj` 是否每帧更新、视口宽高比变化时 `View.ViewToClip` 与 `CapProj` 是否匹配，按 `D` 切到 `DebugVeil=2` 核查 |
| 霓虹夜场残留阳光暖边 | 检查 `SunVisibility` 与角色 `PartAccess.r` 是否归零；确认后期仍是 `/Game/Veil/Post/M_BloomInk` |

---

## 四、制作与接入流程

### 快速通道：零额外烘焙资产接入任意有色服装（3 步）

1. 将目标服装材质切换为 `M_V_RainSingle`（单层）或 `M_V_RainDouble`（双层）的材质实例，**保持 `UseBakedData = 0`、`LegacyPlacket = 0`**，仅绑定服装原画 `Paint`。
2. （可选）导入一张黑白灰度图作为 `WetMask`（Linear，`sRGB = false`）并将 `WetMaskMode` 设为 `5`；不导入贴图时直接切换 `WetMaskMode = 0..4` 即可获得全衣、上下半身、局部水斑或垂直水渍流痕。
3. 通过 `Wetness` 控制总含水量，按面料调整 `DyeFilter`（实织染色）、`Porosity`（黑纱/蕾丝）与 `WetDeepen`（湿润加深）。双层模式下将同骨架内层身体/裙底绑到 `InnerBuffer` 捕获取色即可。

### 进阶通道：预烘焙全功能精修流程（VNew 级主角）

#### 阶段 1：源模型与原画贴图准备

1. 外衣（衬衫）、身体+内衣（`Body`）与下装（`Bottoms`）保持分层独立网格与材质槽，静止姿态下外衣与内层之间建议保留 **≥ 5 mm** 真实间隙，避免未受湿时穿插。
2. `T_V_BodyNew` 上直接绘制皮肤与内衣，可见躯干保持 `Alpha = 1`；若需要从自有 VRM 提取原图，运行：
   ```powershell
   python Pipeline\Veil\pigments.py "角色文件夹路径"
   ```

#### 阶段 2：导出主模型与 `VLining` 代理并导入 UE

1. 使用 Blender 5.2（`--factory-startup`）运行 [build.py](../Pipeline/Veil/build.py) 生成 `VOld.fbx`、`VNew.fbx` 与 `VLining.fbx`，自动写入 `UV0`、`RestXZ`、`RestY` 三套 UV 并校验 109 骨骼绑定误差 `< 0.0002 cm`：
   ```powershell
   blender --factory-startup --background --python Pipeline\Veil\build.py -- "角色文件夹路径"
   ```
   仅重导内层代理时，在末尾追加 `VLining`。
2. 在 UE 命令行执行 [Import.py](../Pipeline/Veil/Import.py) 导入到 `/Game/Veil/`（仅重导代理时加 `-OnlyLining`）：
   - 核查主网格 `Tops` 槽位已保留 LOD0 CPU 访问；
   - 核查 `VLining` 仅含 `['Liner', 'Bottoms']` 两槽，骨骼与 `VNew` 完全一致。

#### 阶段 3：烘焙五张数据控制图

1. 运行 [BakeVeil.py](../Pipeline/Veil/BakeVeil.py) 生成 `T_VeilField.png`、`T_VeilLining.png`、`T_VeilUnderColor.png`、`T_VeilUnderData.png` 与 `VeilPoints.json`：
   ```powershell
   python Pipeline\Veil\BakeVeil.py "角色文件夹/主角色.vrm" "角色文件夹/对照角色.vrm"
   ```
2. 运行 [BakeRain.py](../Pipeline/Veil/BakeRain.py) 生成 `T_VeilPull.png`：
   ```powershell
   python Pipeline\Veil\BakeRain.py "角色文件夹/主角色.vrm"
   ```
3. **关键避坑**：
   - **禁止 RGBA 整图缩放**：Pillow 对 RGBA 执行双线性缩放时会按 Alpha 预乘，务必逐通道以 `'L'` 模式独立缩放后堆叠。
   - **扩边防 Mip 黑边**：`T_VeilUnderColor` 在 512 阶段做 16 轮命中色外扩，升采到 2048 后再做 12 轮 UV 岛外扩；其余数据图至少做 9 轮外扩。
   - **水密防撕裂**：`T_VeilPull.R` 对跨 UV 缝拆分顶点必须锁为 `0`，严格满足 `travel_mm <= max(0, dist_mm - 3.8 mm)`。

#### 阶段 4：构建材质母版、实例与专用后期

1. **重建第一版基座材质与 `M_V_Proxy`**（使用 `UnrealEditor-Cmd.exe` 执行 [CreateLooks.py](../Pipeline/Veil/CreateLooks.py)）：
   ```powershell
   UnrealEditor-Cmd.exe Aster\Aster.uproject -ExecutePythonScript="%CD%\Pipeline\Veil\CreateLooks.py" -ReimportVeil -AllowCommandletRendering -unattended -nop4 -nosplash
   ```
2. **构建通用有色布湿态母材质、VNew 实例与专用后期（改过 `CreateLooks.py` 后必须最后再跑一次 `CreateRain.py`）**：
   ```powershell
   UnrealEditor-Cmd.exe Aster\Aster.uproject -ExecutePythonScript="%CD%\Pipeline\Veil\CreateRain.py" -ReimportVeil -AllowCommandletRendering -unattended -nop4 -nosplash
   ```
   > 若已有 `M_V_RainSkin` 不需重建，可追加 `-SkipSkin`。脚本会自动重导 `T_VeilWhiteMask.png`，生成默认 `UseBakedData=0, LegacyPlacket=0` 的 `M_V_RainSingle` / `M_V_RainDouble` 以及 `UseBakedData=1, LegacyPlacket=1` 的 `MI_V_RainSingle` / `MI_V_RainDouble`，并修补验证 `/Game/Veil/Post/MI_BloomInk` 的 10 项 DuoLight/Skin/Eye 标量参数。
3. **色彩标定同步**：若调整了内层皮肤、内衣或裙子色温，需同步检查 [BakeVeil.py](../Pipeline/Veil/BakeVeil.py) 与 [CreateLooks.py](../Pipeline/Veil/CreateLooks.py) 的 `M_V_Proxy`，确保单/双层切档色相一致。

#### 阶段 5：蓝图 / C++ 接入与事件驱动

在角色上添加 [UAsterVeilComponent](../Aster/Source/Aster/AsterVeilComponent.h)，完整接口如下：

| 函数签名 | 调用时机与说明 |
| --- | --- |
| `bool AttachShirt(USkeletalMeshComponent* InMesh, FName MaterialSlot, USkeletalMesh* LiningOnly)` | 初始化绑定服装槽与代理网格（单层可传 `nullptr`），缓存原材质与 `Face`/`Body` 槽 |
| `void SetRainDetail(bool Enabled)` | 切换精修湿态材质（`true`）与第一版对照材质（`false`） |
| `bool SetMode(EVeilMode NewMode)` | 切换 `Plain` / `Single` / `DoubleLayer`；缺代理时返回 `false` 并保留原状态 |
| `void WaterPlane(bool Enabled, float WorldZ)` | 进入/离开水体时更新世界水位（cm）。离开时**必须**传 `false` |
| `void SplashAt(FVector Position, float RadiusCm=6, float Amount=1, float FlowCm=18, float Speed=10)` | 水枪/雨滴世界空间命中，沿蒙皮表面下坡生成最多 16 条流痕（最近 6 条带亮尖） |
| `void SplashUV(FVector2D UV, float RadiusCm=6, float Amount=1, float FlowCm=18, float Speed=10)` | 已知服装 UV0 时的直接命中接口 |
| `bool PickShirt(FVector Origin, FVector Direction, FVector& SurfacePosition)` | 演示用射线拾取（正式游戏请直接用物理碰撞结果调 `SplashAt`） |
| `void SplashSkin(float FaceAmount, float LeftHandAmount, float RightHandAmount)` | 独立施加一次面部/左右手湿润脉冲（`0..1`） |
| `void ClearWater()` | 彻底清空衣料与皮肤水迹、手动分区值并还原干态皮肤材质 |
| `void UpdateVeil(float Dt, UCameraComponent* Camera, float VisibleSun=1)` | 关闭 `AutoUpdate` 时每帧在骨骼与相机刷新完毕后手动调用，同时同步 `DyeFilter`/`Porosity`/`WetDeepen`/`WetMaskMode`/`WetParams`/`WetMaskTex` |
| `void SetProxySlotVisible(int32 SlotIdx, bool bVisible)` | 动态开关内层代理的指定材质槽（隐藏/脱卸部位时避免残留内影） |
| `UTextureRenderTarget2D* GetInnerBuffer() const` / `FVector2f GetCapProj() const` | 获取双层内层捕获 RT 与当前帧投影系数，供同角色其余衣物共享 |
| `void SetSkinArmGuard(bool bEnable)` / `void SetSkinFullBody(bool bFull)` | 动态开关皮肤手臂遮挡保护与完整身体覆盖遮罩 |

#### 阶段 6：新角色高精迁移清单（仅 `UseBakedData = 1` 需要）

零资产模式（`UseBakedData = 0`）**无需**下列迁移；若要为新角色制作 VNew 级预烘焙控制图与顶点内收，需按需调整以下 7 处：

1. [BakeVeil.py](../Pipeline/Veil/BakeVeil.py)：`mesh_grid()` / `bake()` 中的 UV0 分区阈值、门襟/口袋/过肩坐标及 `folds()` 干褶笔画；`bake_under_layers()` 的内衣判别式与色温系数。
2. [BakeRain.py](../Pipeline/Veil/BakeRain.py)：胸峰/前胸/后背/袖片/下摆高度区间、`stroke()` 湿态拉褶笔画以及保护区。
3. [CreateLooks.py](../Pipeline/Veil/CreateLooks.py)（`M_V_Proxy`）：`RestXZ` 裁剪框与蓝色内衣色彩标定系数。
4. [CreateRain.py](../Pipeline/Veil/CreateRain.py)（`M_V_RainSkin`）：手臂遮挡保护 `Covered arm guard` 坐标范围（运行时可通过 `ArmGuard` 关闭）。
5. [RainSkin.ush](../Pipeline/Veil/RainSkin.ush)：脸颊、手部、颈部/锁骨与前臂的静止坐标范围，以及 5 枚面部水珠起点。
6. [RainTips.ush](../Pipeline/Veil/RainTips.ush)：袖片与衣身方向判别 `t.y < 0.206`。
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

- [ ] **白衬衫零回归**：VNew（`UseBakedData=1`）全湿透出蓝内衣与格纹裙清晰自然，垂直水渍流痕与外部灰度 `WetMask` 边界准确。
- [ ] **有色布保色 & 黑纱**：深色制服（`UseBakedData=0, DyeFilter=0.82, Porosity=0`）干态不透腿、湿态加深保色无发褐；黑纱模式（`Porosity=0.65..0.85`）正面透肤、边缘浓深且蓬裙外侧无白块/霓虹硬边。
- [ ] **五机位光照与多宽高比对齐**：正午/夕阳/侧转/背面/双色霓虹均无阴影死角假亮，在 `16:10` / `16:9` / `2.39:1` 下切 `DoubleLayer` 内层轮廓严丝合缝。
- [ ] **零穿模与切换释放**：`ClothPull=0.92` 全湿状态无穿插裂口；切至 `Single` 后 `Captures` 停止增长；切至 `Plain` 后 `Captures` 与 `Uploads` 均停止增长且皮肤恢复原材质。

### 4. 开销估算与已知边界

| 资源项 | 单人规格 | 备注 |
| --- | --- | --- |
| 静态贴图 | 零资产仅 `Paint`（+可选 `WetMask`）；高精 5 张 `2048²` BC7 | 共享资产，开启 `NeverStream` |
| 动态湿图 `Moisture` | `384²` BGRA8 ≈ `576 KiB` | 仅受湿后创建；30 Hz 全量上传理论峰值 `16.875 MiB/s` |
| 内层捕获 `InnerBuffer` | `960 × 600` `PF_FloatRGBA` ≈ `4.39 MiB` | 仅 `DoubleLayer` 创建；外衣像素着色为 `1 + 5 + 13` 次贴图采样 |

**当前边界与合入主分支前待办**：

- `SUBSURFACE_COLOR` 的 `B = 239..247` 段与通用 AO 载荷位存在潜在冲突，合入默认角色主通道前需改为显式材质标记。
- `RainSpec.ush` 当前按 `GBufferB.b < 0.455` 触发皮肤水珠高光，后续若接入其他低粗糙度皮肤资产，需增加专用掩码隔离。
- 流痕求解器沿单张 UV 岛下坡搜索（最多保留 16 条路线、显示最近 6 枚亮尖），遇到不可跨越的 UV 展开缝会停止；暂不含跨岛流痕、自由落体水滴与飞溅粒子，亦未做布料物理重量与碰撞解算。
- 当前仅在 Windows DX12 SM6 下完成功能与画质验证（`PCD3D_SM5` 存在 FXC 对 `0.xxx` 简写的兼容回落诊断，DXC SM6 零错误）；多人 GPU 毫秒耗时与移动端平台需另测。
