# Aster 身体皮肤制作规范

**[Bloom Skin 重绘版](BloomPaint.md) 是当前默认。** 常规 Terrace Play 和 Crowd 中的拉塞塔使用同一版贴图。制作其他角色时复用通道语义和受光规则，再按实际几何、UV 和肤色单独标定。

[制作手册](index.html) · [三版实机](../Review/BloomPaint/README.md) · [面部规范](FaceSpec.md) · [主光与自身 AO](ShadowStandard.md) · [默认复测](../Review/BloomDefault/README.md)

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

## 画法和交付

1. 先在中性素体上核对颈根、肩峰、腋窝、肘尖、脐点、骨盆和膝部。按骨架与实际皮肤表面定位，穿回服装后允许高领盖住锁骨、腰带和裙摆盖住腿根。保留手调副本与输入网格。
2. 脸、上颈与身体共享肤色基准。面部与上颈沿用脸部材质，躯干及四肢根据蒙皮法线和实际受光分色。在转折处保留窄暖边，细节在暗面和远景减弱。只用少数短亮点提示光泽。
3. [六张分离图](../Pipeline/Bloom/Layers/Paint/Channels/) 分开保存血色、形体、光泽、柔度、服装接触和局部固有色。打包为两张线性 RGBA 图，使用 UV0，保留 Alpha 与 mip。不要把明暗交界、固定投影、环境光或镜头高光画入底色。
4. 自身遮蔽沿用单独的 [BodyAO](../Pipeline/AO/Skin/BodyAO.png)。与面部一起烘焙，拉塞塔使用 2048² 线性 Grayscale、Clamp 与 mip。按 [重烘说明](../Pipeline/AO/Skin/README.md) 校准模型尺度和活动分组。线宽仍由 [LS_Skin](../Pipeline/InkMaps/Portrait/LS_Skin.png) 单独控制。

## 拉塞塔的实施

| 范围 | 当前运行时入口 | 任务 |
|---|---|---|
| 面部和上颈 | `/Game/Bloom/MI_BloomPetal` | 面部 SDF、下颌影、刘海影深度 1.15 |
| 身体 | `/Game/Bloom/Paint/MI_BloomPaint` | SkinControl 读 SkinPaint，OutfitTouch 读 PaintAndContact |
| 后期 | `/Game/Bloom/Layers/MI_BloomInk` | 复用原有景深前通道，在描边前处理角色明暗与色彩 |

- 颈缝的 62 个共享顶点用中性通道值。基础色参考为 sRGB 254、230、219，在线性空间约为 0.991、0.791、0.708。检查 UV 岛两侧的蒙皮权重和法线。躯干颈缝沿 V=0.010–0.056 过渡。新网格需重新标定 [身体分区](../Pipeline/Bloom/Layers/LayerPigment.ush)、[下颌影承接区](../Pipeline/Bloom/BloomJaw.ush) 与 [分界编码](../Pipeline/AOLab.py)。
- GBuffer 的 Cloth 自定义通道解码后，身体常规标记为 209，G8 为 32–223，记录分界偏移和宽度，B8 记录光泽许可。仅乘法限深对照在需要约束亮度时使用 210，以 5 位编码 AO、3 位编码高光。按 [Crowd](Crowd.md) 保留角色编号与独立测光，勿占用其数据位。
- [主光](../../../Engine/Shaders/Private/AsterLighting.ush) 对形体和遮挡的可见度取小。AO 用于补光、分界和亮点限制，暗面终点保持统一。[Lantern](Lantern.md) 和 [Azure](Azure.md) 沿用实际主灯和接收亮度的近似。Lumen 间接光的面部与身体过渡依赖相同的分界偏移档位，微调宽度时先保留偏移。
- 旧版 `MI_AO_BlossomSkin`、`MI_AO_Petal` 和 `MI_SilkInk` 仍可在原始资产或历史试验中看到。用 -BloomOff 单独比较接入 Bloom 前的 Crowd。检查重绘效果时，以 Play 的动态绑定为准。

## 在编辑器调色

先在固定曝光下核对脸颊、下颌和颈缝，随后调局部肤色、柔度和光泽。按 [重绘版参数与制作技能](BloomPaint.md) 查看通道顺序、试验切换、重烘流程及检查项。

| 实例参数 | 拉塞塔起点 | 调整方向 |
|---|---|---|
| Tint | 线性 RGB 1、0.733、0.655 | 躯干肤色，颈缝平滑回到脸部参考色 |
| BreakPoint / Softness | 0.12 / 0.135 | 明暗分界偏移和柔度。偏移范围 0–0.22，每档 0.02。柔度范围 0.055–0.205，每档 0.01 |
| Anatomy / Lines / ShadeDetail | 1.28 / 0.37 / 0.47 | 结构、短线和暗部细节。细纹在全身镜头抢眼时先收低 |
| Rose / Sheen | 1.065 / 0.97 | 暖色和光泽独立调整 |
| Details / GarmentWarmth | 0 / 0.284 | 关闭旧脐点。换衣时把衣缘暖色调为 0，再按新装重烘接触区 |

## 验收清单

- [ ] 检查绑定、控制图、固有色和接缝，先用中性光扫向两侧，再换树影与暖灯。投影压进暗面时不应产生第二层暗带。
- [ ] 对照低角度日照、霓虹、弱月光和全黑，检查肤色、亮点、腋下和膝甲附近的笔触。核对 [Nocturne](Nocturne.md) 自动适配与独立受光。
- [ ] 换装只覆盖 Outfit 灰度图，保留 Pigment 三通道。重打包后复测抬臂、转头和屈膝，检查遮挡、线宽及衣缘是否跟随。
- [ ] [多人实拍](../Review/BloomDefault/README.md) 与单人样片结合检查。动作、不同骨架、LOD、远景、移动端和打包性能需按实际项目另测。
