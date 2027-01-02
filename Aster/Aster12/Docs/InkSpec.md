# Aster 0.9 / 0.12　角色描边制作规范

**[0.12 现代清透线稿升级（#12 & #5）](#012-现代清透线稿升级12--5)**　现行 `/Game/Veil/Post/M_BloomInk` 与 `/Game/Bloom/Weave/M_BloomInk` 已升级为通用色トレス轻线稿（参考碧蓝档案风格），支持精准凹角积墨与凸尖角收细、受光断线（抜き）、四级粗细主次、内部平坦像素哨兵早退以及 `mode = 5` 纯线稿检查纸面。

**默认采用 Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光、Lantern、Azure 和 [Crowd](Crowd.md)。** J 对照局部光，N 切换测光模式，P 切换整体画风，K 对照 Chroma 藏色，R 复位。　[光影规范](Chroma.md) · [发丝与珍珠预设](Silk.md) · [实拍](../Review/Silk/README.md)

**[Nocturne 默认规范](Nocturne.md)**　直接读取原始标签的描边采样要先还原材质编号。测光权重与线宽分开传递，沿用已有禁画区。

**Aster Eye 默认规范**　新角色按眼白、虹膜、瞳孔、高光分区交付 EyeID，沿用单层受影和面部环境光保护。拉塞塔已接入，E 键对照旧版。 [眼部材质与验收](EyeSpec.md)　[12 秒实拍与逐帧对照](../Review/Eye/index.html)

**0.12 默认后期规范**　本章材质随 0.12 后期一起验收。常规镜头沿用面部保护与合并受影。旧版参数仅用于复现历史对照。 [后期参数与验收](PostSpec.md)

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

**0.11.1 默认受光规范**　描边使用当前已受光的前景颜色限制亮度。关闭 0.11 的海面常量补色和夜蓝叠色，避免在无光处留下边线。眉眼透显同样检查熄灯状态。 [接入与验收](LightSpec.md)

**0.11 沿用本章的默认描边。** 在[海岸街景](CoastSpec.html)中可查看[全身投影](../../Aster11/Review/index.html#Noon/Hero/Sunset)和[树下近景](../../Aster11/Review/index.html#Afternoon/Portrait/Night)。 本页的描边检查按键和五种模式对照来自 [Aster09](../../Aster09/README.md)。在 [0.10 工程](../../Aster10/README.md)中，请按[天空与大气](SkySpec.html)切换机位和时段，查看[落日与正午](../../Aster10/Review/index.html#Sunset/West/Noon)、[人物近景](../../Aster10/Review/index.html#Night/Portrait/Afternoon)和[天空实机视频](../../Aster10/Review/Laseta-Sky10.mp4)。

**生产默认使用可变宽度彩色描边（New）。** 新角色沿用原网格和材质槽，在景深前合成一次轮廓，不为描边增加第二套网格。线宽按槽绘制，颜色随局部材质与受光变化。全局宽度、各槽倍率和色板可按角色调整。

同机位对照中的 Off（关闭）、Black（等宽黑线）、Uniform（等宽彩线）和 Mask（线宽遮罩）只用于检查。定稿和后期调色以 [New 全图](../../Aster09/Review/index.html#Portrait/Off/New/B) 为准。两种等宽模式仍保留禁画区、远近缩放与遮挡。

## 画线宽图

先从[正面近景](../../Aster09/Review/index.html#Portrait)看整体，再点[刘海线宽](../../Aster09/Review/index.html#Bangs/Mask/New/detail)。在灰度图上涂黑可以留白，局部往白色提亮可以加粗笔触。**线宽图只控制已经形成的轮廓**。要在平面中间画衣褶、发丝、刻线或眼线，请保留在原始绘制层。

1. 按原网格材质槽找到同名图片。打开[脸、发与皮肤](../Pipeline/InkMaps/Portrait/README.md)或[衣装、翼与尾](../Pipeline/InkMaps/Costume/README.md)。先备份要改的 PNG。以 UV0 为准，不改图幅和岛的位置，导出单通道 8 位灰度 PNG。

2. 在 UE 的 `/Game/Ink09/Widths` 找到同名纹理并重新导入，保存资源。检查 Grayscale、关闭 sRGB、Clamp、Bilinear、NoMipmaps。很小的黑色禁画岛容易被普通 mip 平均到邻近灰度，现版使用原级采样。请给小图岛留黑色外扩，避免高频噪点。

3. 材质实例的 `InkWidthMap` 指向该图，`InkWidthScale` 控制这个槽的倍率。在 0.9 中按 D 查看线宽分区，按 B 检查开关。原图未改时只调倍率即可。面部内件与宝石还有单独的材质保护。

| 8 位灰度 | 效果 | 建议用途 |
| --- | --- | --- |
| 0 | 完全禁画 | 眼线、瞳孔、口腔、鼻尖内衬、宝石和部分细纹 |
| 32–96 | 细线或收尖 | 前发发尖、翼爪尖、细小饰物 |
| 96–160 | 轻至中等 | 翼膜、身体和腹甲、亮色甲片 |
| 160–215 | 明确的外轮廓 | 发束主体、翼骨、手套和皮靴 |
| 255 | 全局基准宽度 | 留给需要特别加强的轮廓 |

前发靠近眉眼的部分逐渐收线。眉眼本身用原先的透显和线稿。脸和身体按连续皮肤处理。布料折痕、鳞片微法线、眼睛高光和 SDF 明暗边界都不会单凭颜色或法线跳变自动加线。

## 调粗细与颜色

常规 Play 调整 `/Game/Bloom/Weave/MI_BloomInk`，旧版对照使用 `/Game/Silk/MI_SilkInk`。在 0.9 中用 U 和 C 对比等宽黑线与彩线，先定线色。再切回 New 检查收笔。用 D 查黑色禁画区，用 B 对照原有线稿。

| 参数 | 预设 | 用途 |
| --- | --- | --- |
| LinePixels | 2.86 | 1080 高度时白色线宽图的标称像素宽度。按实际内部渲染高度换算，当前搜索半径上限为 4 像素 |
| InkWidthScale | 1.0 | 各材质实例单独调整，0 关闭该槽。乘积钳制到 0–1 |
| [ 和 ] | 每档 12.5% | 0.9 运行时调整全局倍率，范围 0.125 至 1.875，R 重置 |
| Interior | 0.81 | 角色内部遮挡线的浓度 |
| LightTaper | 0.82 | 受光面适度收细，背光面加重 |
| LineOpacity | 0.965 | 线条的整体覆盖强度 |
| AlbedoMix | 0.267 | 材质底色对线色的贡献 |

线宽先由灰度与局部倍率相乘，再写入 32 个档位。合成时再乘全局宽度、调试倍率、分辨率、距离衰减和受光修正。黑色永远保留。远处线条会变细，亚像素覆盖通过透明度过渡。编辑器里看到的灰度预览经过色调映射，不适合作为线性数值回读。

`SkinInk` 控制皮肤的暖棕色，`HairInk` 控制粉发的莓红色，`SteelInk` 控制银甲的冷蓝灰。`FabricInk`、`AmberInk` 和 `ScaleInk` 分别用于织物、暖色角质与金饰、红色翼骨与鳞片。皮革单独取深棕。线色混合局部底色和当前受光量，限制最高亮度，避免暗部反而出现发光线。

## 渲染与接入

沿用原有的 15 个材质槽。基础绘制通过 [InkLab.py](../Pipeline/InkLab.py) 将负值 `-1 - saturate(灰度 × InkWidthScale)` 接到 Cloth 的 CustomData0，正常材质求值时 Cloth 强度仍为零。在 [BasePassPixelShader.usf](../../../Engine/Shaders/Private/BasePassPixelShader.usf) 写入 MRT 前，用 GBufferD.a 的 160–191 保存线宽。[GBufferHelpers.ush](../../../Engine/Shaders/Private/GBufferHelpers.ush) 解码识别 Aster 的材质标签，将照明和 VSM 读取的 Cloth 强度还原为零。请为这套标签预留对应编码，避免其他自定义 Cloth 使用同一组合。

[0.9 描边合成](../../Aster09/Pipeline/Ink09.ush) 由 Terrace 中的 `Aster · Ink 09` 无界后处理体积调用，位置为 Scene Color Before DOF。先验证当前像素的 Cloth 类型与标记，再从原始 GBufferD.a 取宽度，在屏幕上查找更远的深度或前后相交的材质边界。只在可见前景内侧落笔，不向天空或遮挡物扩张。无需额外绘制角色 Custom Depth。保留先前单独的眉眼叠加。

`PostVolumeUserFlags` 的位 22–24 取值 0、1、2、3、4 分别对应 New、Off、Black、Uniform 和 Mask，位 25–28 控制倍率。在 0.9 中按 B 会停用这个专用体积。[0.9 场景驱动](../../Aster09/Aster/Source/Aster/Aster.cpp) 保留阴影诊断位 20–21。0.10 用 [SkyInk.ush](../../Aster10/Pipeline/SkyInk.ush) 合成角色光色和描边。检查天空变化时保持该体积开启。

先恢复原有 Aster 各部位，再用 `16-InkLab.cmd` 写入每个父材质和实例。仅在 0.9 中，单独更新描边合成可以用 `16-InkLab.cmd -InkPostOnly`。0.10 重建描边后，用完整的 `17-SkyLab.cmd` 恢复该版的合成材质。0.11 按[海岸制作规范](CoastSpec.html)核对环境与合成。修改 PNG 后单独重新导入资源，构建脚本只自动导入缺失项。重建前请另存手调副本。

## 验收和限制

在 0.9 中按 R 恢复默认模式和运行时倍率，再从[全身](../../Aster09/Review/index.html#Hero/Off/New/B)切到[逆光半身](../../Aster09/Review/index.html#Rim/Off/New/B)。检查角色与背景交界处有没有向外溢色，皮肤和发梢在亮背景前能否辨认。完成曝光、辉光和景深调整后，保持 New 开启，重查[运动中的轮廓](../../Aster09/Review/Laseta-Ink09.mp4)与当前场景的转头、眨眼和拉远镜头。

[脸部侧面](../../Aster09/Review/index.html#Profile/Off/New/detail)检查鼻尖与下巴。[闭眼笑](../../Aster09/Review/index.html#Smile/Off/New/detail)检查睫毛和嘴角。[金属与宝石](../../Aster09/Review/index.html#Plate/Black/New/detail)检查镶座、肩甲。[翼骨和翼膜](../../Aster09/Review/index.html#Wing/Uniform/New/detail)检查轻重。[远景](../../Aster09/Review/index.html#Far)检查缩小后是否粘连。

屏幕空间内描边会占用少量角色自身的颜色面积，极细发丝或远处亚像素轮廓可能在运动中变淡或轻微闪动。重叠而等深的面可能缺少结构线。禁画限制的是描边来源，最终画面仍会受时域抗锯齿、景深和半透明层影响。新角色、不同屏幕百分比与多角色重叠场景需要复测。

参考 [lilToon 轮廓设置](https://lilxyzw.github.io/lilToon/ja_JP/advanced/outline) 的可绘制线宽与色线控制，结合[此前的美术调研](../../Aster59/ArtDirection/index.html)中《罪恶装备 Xrd》的局部断线、内外线分工，以及《鸣潮》等项目在多光照下保持读形的目标。上述屏幕空间实现为 Aster 自有方案。

## 0.12 现代清透线稿升级（#12 & #5）

在保留原有前景内侧落笔与 `InkWidthMap` 禁画机制的前提下，针对插画韵律（Issue #12）与采样性能（Issue #5）做了以下升级：

1. **通用色トレス（Color Tracing）**：线色主要从当前像素局部线性底色提纯加深（`pow(safeBase, ~1.5)`），仅少量混合预设色板锚点，避免单角色色板串色。皮肤取柔暖浅褐，发丝随原色加深且浅发自动偏向冷灰，织物/金属分别适配白衣冷灰与冷蓝钢灰。
2. **精准闭塞积墨（墨溜まり）与凸尖角收细**：环采同时追踪 `farMask`（更远背景/后层）与 `nearMask`（更近的遮挡部件）并结合 `GBufferC.a` AO。只在 **T 型交叠角与多方向凹槽**（发叉根、领口/袖口交叠、裙褶深缝、腋下）轻度蓄墨加粗加深；**发梢、翼尖、指尖等凸尖角**自动收细，避免形成黑疙瘩。
3. **强受光侧断线消融（抜き）**：结合 `dot(N, L)`、`shade` 与 `luma`，在强直射高光侧自然收细并微融暖光；暗侧与闭塞角保持扎实收形。高明度白衣外轮廓保留安全底线（`maxFade *= 0.65`）防止丢形。
4. **四级粗细主次与紧贴材质接缝**：外轮廓（`1.0`）> 跨材质交叠（`Interior`）> 同部件内线（`Interior * 0.74`）> 面部/皮肤轻线（`0.78 / 0.84`）。微放宽跨材质紧贴接缝（领口/缎带/背带）的深度差阈值，**不做**屏幕空间法线求边以避免微纹与低模噪点。
5. **内部平坦像素哨兵早退（Issue #5）**：当 `maxR >= 2` 且 `aoOcc <= 0.45` 时，进入 4 环精细搜索前先做 4 轴近环 + 4 轴外环预判；若深度连续且材质标签一致则直接跳过，大幅降低角色平坦内部像素的深度采样开销。
6. **`mode = 5` 纯线稿检查模式**：`SetInk(5)`（将 `PostVolumeUserFlags` 位 22–24 设为 `5`）在干净亮白纸面上单独渲染随色可变宽度线稿（测试时建议关闭 Bloom），便于脱离填色单独审查线稿韵律与收笔。

### 现行脚本与源码

- 独立源码：[`Pipeline/Coast/HarbourInk.ush`](../Pipeline/Coast/HarbourInk.ush)
- `M_BloomInk` 核心尾段：[`Pipeline/Ink/InkCore.ush`](../Pipeline/Ink/InkCore.ush)
- 幂等资产补丁脚本：[`Pipeline/Ink/UpgradeInk.py`](../Pipeline/Ink/UpgradeInk.py)（更新 `/Game/Veil/Post/M_BloomInk` 与 `/Game/Bloom/Weave/M_BloomInk` 及对应 `MI_BloomInk`）

```powershell
UnrealEditor-Cmd.exe "<Project>\Aster.uproject" `
  -ExecutePythonScript="<PathTo>\Pipeline\Ink\UpgradeInk.py" `
  -AllowCommandletRendering -unattended -nop4 -nosplash `
  -abslog="<Project>\Logs\upgrade-ink.log"
```
