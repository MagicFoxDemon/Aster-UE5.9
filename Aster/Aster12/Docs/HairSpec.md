# Aster 头发与眉眼透显制作规范

**[Lantern](Lantern.md) 与 [Azure](Azure.md) 默认规范**　脸与发束共用主灯方向，辅灯补色。用双灯交接检查发束亮带与眉眼透显。

**默认采用 Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光、Lantern、Azure 和 [Crowd](Crowd.md)。** J 对照局部光，N 切换测光模式，P 切换整体画风，K 对照 Chroma 藏色，R 复位。　[光影规范](Chroma.md) · [发丝与珍珠预设](Silk.md) · [实拍](../Review/Silk/README.md)

**[Nocturne 默认规范](Nocturne.md)**　自动适配保留珍珠预设。在低照度下检查发梢反光、刘海投影和眼睛透显的分界。

**Aster Eye 默认规范**　新角色按眼白、虹膜、瞳孔、高光分区交付 EyeID，沿用单层受影和面部环境光保护。拉塞塔已接入，E 键对照旧版。 [眼部材质与验收](EyeSpec.md)　[12 秒实拍与逐帧对照](../Review/Eye/index.html)

**0.12 默认后期规范**　本章材质随 0.12 后期一起验收。常规镜头沿用面部保护与合并受影。旧版参数仅用于复现历史对照。 [后期参数与验收](PostSpec.md)

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

**0.11.1 默认受光规范**　头发的间接光颜色混合系数起点为 0.760。眉眼透显跟随接收发束的现场亮度，仍受遮挡、深度和眨眼门限约束。原固定提亮仅在旧版对照开启。 [接入与验收](LightSpec.md)

[制作手册](index.html)　[面部图集](FaceSpec.html)　[主光与 AO](ShadowStandard.html)

先让刘海在正面、两侧和俯视角度下贴合头部，再烘焙数据。耳朵可藏在侧发内，外侧轮廓不露耳。拉塞塔的发束、双角和发绳共用 `LH_Hair` 槽，分区必须在烘焙前确定。

## 四张图各管一件事

| 图集与输入 | 规格 | 检查位置 |
| --- | --- | --- |
| LH_Hair → Paint | 4096²，RGB，sRGB | 底色、色带、设计线、发梢颜色。把强反光留在可关闭图层 |
| [HairFlow](../Pipeline/Flow/HairFlow.png) → FlowAtlas | 2048²，RGBA8，线性 BC7，Clamp | 发根至发尖、横向位置、眉眼透显许可、头发分区 |
| [BangCaster](../Pipeline/Fringe/BangCaster.png) → FringeSections | 2048²，线性灰度，Clamp，最近点，无 mip | 头发 UV 上白色的 21 束前发在投影深度路径中剔除。显示路径仍完整遮挡 |
| [HairAO](../Pipeline/AO/Hair/HairAO.png) → SelfAO | 2048²，线性灰度，Clamp，保留 mip | 只在 83 束发与发帽之间计算局部遮蔽，角、发绳保持白色 |

**落脸的阴影另有一张图。** [LS_Bangs03_SDF](../Pipeline/Fringe/LS_Bangs03_SDF.png) 属于脸部 UV，按左、中、右来光分别存入 RGB。发束投影、眉眼透显、头发自身遮蔽各用独立范围。常规 Play 的落脸发影在 `MI_BloomPetal` 里调，`FringeShadowDepth` 默认 1.15。调深浅时保持头发的透显范围不变。见[面部规范](FaceSpec.md)和[九组实拍](../Review/Fringe/README.md)。禁投影的发束也会失去对其它接收物的该路阴影。

## 建模、UV 与烘焙顺序

1. 按前发、贴脸发、侧发、后发、发帽、饰品分组并保留可复现的物件名。每束确认根梢方向、截面和连续蒙皮。检查停在脸侧的发梢、被包住的耳朵、后脑及辫子的穿插。
2. 后发尽量并排成长条，UV 的 V 轴随根梢延伸。拉塞塔脚本假设前发与后发使用逐环截面、正面中线在各岛局部 U=0.5。逐岛矩形边界需隔离。若新角色使用不规则片发或重叠岛，改用逐三角形栅格化或先解开冲突。
3. 在源角色中性姿势运行 [export_data.py](../Pipeline/Fringe/export_data.py)，读取头部表面、发束与 UV0，导出 mesh_data.npz。脚本已把 V 轴转换为图像向下。确认对象名与单位，勿二次翻转。
4. 给 [bake_flow.py](../Pipeline/Flow/bake_flow.py) 配置发帽、发束与配件名单，再按[发流烘焙说明](../Pipeline/Flow/README.md)验证。当前脚本检查 88 个 UV 岛，保留至少 5 个纹素的扩边。
5. 确认[投影分组](../Pipeline/Fringe/sections.json)，依照[落脸影说明](../Pipeline/Fringe/README.md)重烘投影区和距离场。换脸型、发型、模型尺度或 UV 时重新标定。
6. 依据[发束 AO 说明](../Pipeline/AO/Hair/README.md)做短距自身 AO。拉塞塔按模型原尺寸取 9 mm、每个有效纹素 256 个半球方向。辫子、发绳等会相对移动的部件应评估是否需要独立分组。换发型后重新导入同名贴图。

## 发流通道

| 通道 | 拉塞塔约定 | 常见故障 |
| --- | --- | --- |
| R | 0 发根、1 发尖。按发束截面中心的累计弧长归一，帽底用归一半径 | 反向会使根部透眉、发尖不透 |
| G | 从一侧 0 经中部 0.5 到另一侧 1，背面连续折返 | 发丝横着跑或接缝突变时检查截面方向 |
| B | 9 束额前刘海为 1，其余为 0 | 侧发漏出远侧眉眼时先查分组，勿直接复用 21 束投影区 |
| A | 发束和发帽为 1，两个角和两个发绳为 0 | 忽略 Alpha 会让角和发绳出现发丝亮带 |

## 上色与透显

本版使用 /Game/Silk/MI_Ribbon_Pearl，主带参数见下表。Petals 为 1，CounterLight 为 0.92。拉塞塔的 GridPhase 为 1，新图集先核对 13 × 6 分区。0.6 历史基准实例为 `/Game/AO051/MI_AO_Silk`。在 [AOLab.py](../Pipeline/AOLab.py) 的 hair 函数与 [SilkAO.ush](../Pipeline/AO/SilkAO.ush) 中调节。后续若更新共用槽，先查[本版材质回读](../Review/Stats/editor.json)，保留原有发区与透显信号。

| 调整顺序 | 初值 | 目标 |
| --- | --- | --- |
| HeadSize、Rounding | 12 cm、0.71 | 让大块阴影沿头形转面，发束保留局部法线 |
| Border、Feather | 0.135、0.138 | 控制主光形体分界的位置与柔度 |
| PaintLift、Tips | 0.46、0.88 | 降低底图固定高光影响，校准发尖颜色 |
| RingLevel、RingWidth | 0.565、0.053 | 先确定发顶亮带所在位置与宽度 |
| Gloss、Rim、Lines | 1.26、0.82、1.18 | 交替检查分束高光、光侧窄边和远景细线稳定性 |
| ArtFill、Bloom | 0.124、0.091 | 仅用于旧版对照，当前默认关闭固定补色 |
| VeilStart、VeilEnd、Veil | 0.36、0.97、1 | 用 HairFlow.R 渐变并受 B 限制。根部遮挡，尖端逐渐出现眉眼 |

0.6 的发区标记为 R8=197，G8=32–223 存头部明暗，B8 存透显量。可见发片写深度。运行时只在 `LS_Features` 槽叠加 `/Game/Hair04/MI_BrowInk`。该额外绘制发生在景深之前，读取最近像素的发区标记与深度差，无背景采样。详见 [Ink.ush](../Pipeline/Ink.ush) 和 [HairLab.py](../Pipeline/HairLab.py)。

- Brow、Line、Iris、White 分别为 0.75、0.61、0.34、0.135。MaxGap 为 10.5 cm，需随关卡中的头部尺度调整。侧视时按视线与头部前向的点积淡出。眨眼量由 CPD 30、31 驱动，闭眼时保留眉与睫毛。
- CPD 0–2 为头心。拉塞塔从头骨位置加上随头旋转的 (2.10, 0, 11.70) cm 偏移。CPD 16 和 20 传入头部前方与正面观察者右方。换头骨、朝向和比例时同步校准，避免亮带在头上滑脱。
- 运行 [HairLab.py](../Pipeline/HairLab.py) 会重建早期头发与叠加材质。先备份手调实例，再按版本恢复 AO 与专用分区。旧版脚本不能直接覆盖后续版共用槽。

## 验收

- [ ] 偏转约 43°、俯拍约 15°，以高对比背景检查实际被挡住的眉尾与上眼线。0.6 中用 T 切换透显，Y 切换发丝亮带，H 切换脸部刘海影。
- [ ] 单眼、半闭、全闭、闭眼笑时无眼神光残留。侧面和背面无远眼穿出。在多人近景中检查发梢、眉眼和相邻角色的受光归属。
- [ ] 固定主光转动头骨，固定机位扫光，最后检查远景 mip 和发束物理。静态发影与 AO 在大幅动作下可能保留初始形态的印迹。
