# Aster 0.8　龙尾与尾饰制作规范

**[Nocturne 默认规范](Nocturne.md)**　鳞片、角质与金属保留各自的材质响应。与自动测光一起检查尾部对比和透光。

**0.12 默认后期规范**　本章材质随 0.12 后期一起验收。常规镜头沿用面部保护与合并受影。旧版参数仅用于复现历史对照。 [后期参数与验收](PostSpec.md)

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

**0.11.1 默认受光规范**　鳞片、角质与尾饰使用装备类环境光系数 0.900，保留角质透光项。ArtFill 仅在旧版对照生效。检查高饱和侧光和尾巴进入树荫时的过渡。 [接入与验收](LightSpec.md)

[制作手册](index.html)　[龙翼与龙角](index.html#drake)　[主光与自身 AO](ShadowStandard.html)　[卷尾对照](../../Aster08/Review/index.html#Curl)　[动作预览](../../Aster08/Review/Laseta-Tail08.mp4)

本页保留 0.8 的预览按键、动作和样例。请在同级 [Aster08 工程](../../Aster08/README.md) 中复现。0.9 的 B、U、C、D 改为检查[角色描边](InkSpec.html)。

**先看整条尾巴的明暗和弧度，再看单片鳞的亮点。** 翼膜靠成片的逆光表现薄度，龙角沿根部到尖端逐渐透光。尾巴弯曲时也应看清鳞片朝向与腹甲分节，只有背棘和尾刃的薄处借用角质透光。尾端的金属与红宝石各自保留反射。

## 材质槽与观感

三套实例位于 `/Game/Tail08/`。原有底色通过 `Paint` 读取，附加数据按 UV0 采样。保持原网格、蒙皮和材质槽。

| 槽名 | 实例 | 主要响应 |
| --- | --- | --- |
| LD_Scales | MI_LacquerScale | 红鳞用宽亮带和局部小亮点表现釉光。淡金腹甲的表面更平缓，反光更宽、更轻 |
| LD_Ridge | MI_HoneyRidge | 背棘沿各自的根尖方向过渡到蜜金色。背光从薄尖透出，根部保留接触阴影 |
| LD_Gold | MI_GildedBlade | 尾刃沿用角质透光。镶座和尾环用黄铜反射，红宝石由视角相关的红色内亮和窄高光表现 |

先看[侧光红鳞](../../Aster08/Review/index.html#Scales/Flat/New/detail)和[腹甲](../../Aster08/Review/index.html#Belly/Flat/New)，然后切到[全身](../../Aster08/Review/index.html#Hero)检查高光面积。尾刃和镶座虽然都偏金色，前者看[背光边缘](../../Aster08/Review/index.html#Sunset/Off/New/detail)，后者看[正面反光与宝石](../../Aster08/Review/index.html#Blade/Old/New/detail)。

## 数据图与 UV

底色使用 sRGB。以下四张图关闭 sRGB，使用 Clamp 和平均 mip。RGBA 数据保留 Alpha，使用 BC7。单通道 AO 使用 Grayscale。Alpha 用于分区或缝线，所有表面保持不透明。

| 数据图 | 分辨率 | 通道与读法 |
| --- | --- | --- |
| [ScaleField](../Pipeline/TailMaps/Scales/ScaleField.png) | 4096 × 1024 | RG 为切线空间微法线 XY，按 `RG × 2 − 1` 解码。B 为每片固定的变化量，以 0.5 为中心。A 的低值侧为红鳞，高值侧为腹甲，越靠近 0.5 越接近缝隙 |
| [ScalesAO](../Pipeline/TailMaps/Geometry/ScalesAO.png) | 4096 × 1024 | 单通道自身可见度，白色开放，黑色遮挡。原模型烘焙半径 6 mm |
| [RidgeField](../Pipeline/TailMaps/Geometry/RidgeField.png) | 2048 × 1024 | R 为 6 mm 自身可见度，G × 32 为原模型横向厚度，单位 mm。B 从每根背棘根部 0 到尖端 1，A 对应分区 1 |
| [GoldField](../Pipeline/TailMaps/Geometry/GoldField.png) | 1024 × 1024 | R 为 5 mm 自身可见度，G × 32 为厚度，单位 mm。B 沿各自部件的轴向变化。A 按 `round(A × 255 / 64)` 解码，1 尾刃、2 镶座、3 宝石、4 尾环 |

**鳞片的绘制与重烘。** [鳞片脚本](../Pipeline/TailMaps/Scales/bake.py)从 `LD_Scales.psd` 的「01 固有色」取腹甲边界，从「03 节理暗边」取凹槽，从「04 纹样与刻线」取鳞缘。背缝两侧属于同一片鳞的部分共用变化量。当前图集按 374 个鳞格和 21 段腹甲生成。导入时保留 G 方向以及 A 最小值 1/255。详见[鳞片数据说明](../Pipeline/TailMaps/Scales/README.md)。

**几何与接触。** 在直尾姿态下，仅用尾身、背棘和尾端饰件烘焙短距 AO。剔除身体、衣裙、龙翼和背景，卷起后尾段之间的大范围遮挡由太阳投影处理。调整棘根、尾环和镶座位置后，重烘[几何数据](../Pipeline/TailMaps/Geometry/README.md)，并核对[各岛记录](../Pipeline/TailMaps/Geometry/report.json)。

**换 UV 时同步改材质。** 近处依照鳞片 A 通道混合腹甲边界，远处按拉塞塔的 UV 曲线重建。尾饰分区在采样编号与岛界冲突时优先采用岛界。新图集需要更新 [TailLab.py](../../Aster08/Pipeline/TailLab.py) 中的腹甲曲线与尾饰岛界。重查背缝、跨缝宝石的反光，以及远处红鳞与腹甲是否串色。

## 调整表面与光照

| 控制项 | 调整方法 |
| --- | --- |
| ScaleRelief、PlateRelief | 分别调红鳞与腹甲的微法线幅度。看侧光下的鳞缘，再转到腹面检查分节。轮廓仍由网格决定 |
| FlakeVariation | 同时微调每片的底色与粗糙度。缝隙和端盖附近逐渐回到中值。远处通过 UV 像素覆盖范围减弱微法线、逐片变化和细缝 |
| KeratinTint、EdgeStart | 先定角质的蜜金色混合量，再定透光从根尖轴的什么位置开始。提高 EdgeStart 会让透光更靠近尖端 |
| MaxDepth、TipGain | MaxDepth 控制透光衰减到零时的原模型厚度，单位 mm。TipGain 控制增益。先定厚度范围，再调亮度。两套角质实例可分开设置 |
| Brass | 调镶座和尾环的金属度。红宝石保留独立的粗糙度和反光，靠视角变化模拟内部亮色 |
| CavityGain、ArtFill | 前者控制接缝遮挡量，后者仅用于旧版补色对照。当前采用实时环境光 |

**主光与 AO。** [AsterLighting.ush](../../../Engine/Shaders/Private/AsterLighting.ush) 取形体受光量和太阳可见度的较小值，只映射一次亮暗色。红鳞、腹甲、镶座、尾环与宝石的局部 AO 轻推明暗分界并削弱缝内高光。背棘与尾刃用局部 AO 限制透光。三套材质都减量使用环境遮蔽，避免把 AO 再乘到最终暗面色。

**背光与遮挡。** 透光量由根尖位置、厚度、背光角度、观察方向和太阳可见度共同决定。虚拟阴影贴图的[页标记](../../../Engine/Shaders/Private/VirtualShadowMaps/VirtualShadowMapPageMarking.usf)和[投影](../../../Engine/Shaders/Private/VirtualShadowMaps/VirtualShadowMapProjection.usf)沿用角质采样路径。背光像素沿光线前移采样起点，最多 4.8 cm，原网格的深度和投影轮廓保持不变。该近似按 Terrace 中的 1.5 倍缩放标定，极近的遮挡物可能被越过。改变尺度或让尾段靠得很近时，复查掠射角与漏光。

**着色器标记。** 经典延迟路径使用 Cloth 的 CustomData，按 8 位值回读。R 为 244 时，G 依次以 11、22、33、44、55 标识红鳞、腹甲、镶座、红宝石、尾环，B 保存局部可见度。R 为 245 或 246 时分别表示背棘或尾刃，G 在 90 至 160 之间编码阴影采样偏移，B 保存透光权重。材质图、主光分支和虚拟阴影的识别条件需要同步维护。

## 直尾与卷尾

[骨链说明](../Pipeline/TailPose/README.md)　[姿态数据](../Pipeline/TailPose/TailCurl.json)　[导出脚本](../Pipeline/TailPose/export_tail.py)　[引擎旋转数组](../../Aster08/Aster/Source/Aster/TailCurl.inl)　[预览代码](../../Aster08/Aster/Source/Aster/Aster.cpp)

保留直尾绑定姿态。卷尾取自 Blender 的 `Laseta_TailCurl` 动作，使用 `LD_Tail01` 至 `LD_Tail12` 共十二节。`LD_TailAim` 保持原位，`LD_TailEnd` 继承末节。预览按实际父骨的参考朝向把世界旋转差转换到局部，再逐节做四元数球面插值，保留局部位移与缩放。

[直尾](../../Aster08/Review/index.html#Straight)、[半卷](../../Aster08/Review/index.html#Bend)、[卷尾](../../Aster08/Review/index.html#Curl)分别取卷曲度 0、0.5、1。当前预览动画从参考姿态出发，仅驱动尾骨。接入正式角色动画时，需把尾骨控制叠加到已有姿态，并另行设置碰撞或动力学。保留角色转身和走动时的父骨运动。

## 预览和检查

在 Aster08 工程根目录运行 `01-Play.cmd`，或在编辑器中打开 Terrace 并点击 Play。以下按键适用于 0.8 的 UE 预览。B、U、C、D 共用 CPD 8，互斥切换，再按同一键回到默认值。网页只提供已安排的同机位对照。

| CPD 8 | 按键与模式 | 对照内容 |
| --- | --- | --- |
| 0 | 默认 · New | 三个槽使用 0.8 材质 |
| 1 | B · Old | [切回 0.7 的三个尾部实例](../../Aster08/Review/index.html#Curl/Old/New)。预览代码会切换三个槽的材质实例，单改 CPD 8 无法恢复旧材质 |
| 2 | U · Flat | [关闭鳞片微法线和逐片变化](../../Aster08/Review/index.html#Scales/Flat/New/detail)，保留分区、底色和缝线 |
| 3 | C · Off | [关闭背棘与尾刃的透光](../../Aster08/Review/index.html#Ridge/Off/New/detail)，保留表面反光 |
| 4 | D · Dry | [关闭龙尾局部 AO](../../Aster08/Review/index.html#Blade/Dry/New/detail)，保留实际投影和其他部位的 AO 设置 |

X 切换卷尾与直尾。J 检查 Aster 实际主光投影，F5 关闭全局自身 AO，F9 恢复综合 AO。单独检查尾部 AO 前先按 F9，再用 D。R 恢复整体卷尾机位与默认效果。

空格轮换 16 个预设，切换预设时同步切换尾部姿态。V 看卷尾背面，7 看尾刃，8 看侧光鳞片，9 看逆光尾刃，G 看侧面直尾全身。左右键环绕，Q 和 E 转动太阳，上下键调节太阳高度。网页中左右键切换机位，拖动白线比对同一位置。

## 重建与验收

在 Aster08 中先另存手调实例，再运行 `15-TailLab.cmd`。它调用 [TailLab.py](../../Aster08/Pipeline/TailLab.py) 重建三个父材质，清空对应实例覆盖，并写回 `/Game/Laseta/Laseta_A` 的三个尾部槽。缺失的数据图会自动导入。已存在的同名图重烘后需先重新导入。构建日志位于 `Logs/tail-lab.log`。

- [ ] 用同一机位、曝光和姿态检查亮暗交界。J 切换投影时，投影进入完整暗面后应保持原暗面色。
- [ ] 对照直尾、半卷和卷尾，检查背缝连续、腹甲分节、棘根贴合，以及尾刃与宝石的蒙皮跟随。
- [ ] 侧光与背光下分别切换 U、C 和 D，检查鳞片亮点是否沿表面移动、厚处是否漏光、缝内遮蔽是否过重。
- [ ] 拉回全身，检查远处细缝闪烁、尾饰材质串色、尾巴与裙摆或龙翼的穿插。加入正式动作后重新检查运动、碰撞和各级 LOD。
