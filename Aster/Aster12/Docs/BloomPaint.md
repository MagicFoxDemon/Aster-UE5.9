# Aster Bloom Skin　身体皮肤默认规范

[Weave 默认规范](Weave.md) 保留本章的重绘贴图。调整高饱和彩灯下的肤色时，先单独比较 -WeaveOff 与默认画面。

默认后期现为 Weave，包含 Balance 调整。复测时请同时运行 [动作回归](Motion.md)。历史 -BloomPaint 与 -BalanceOff 使用 Layers 后期，重绘贴图保持一致。

**常规 Terrace Play 和 Crowd 中的拉塞塔默认使用重绘版。** 生效时机是进入游戏后。原始网格和关卡保留原来的绑定，编辑器里预览静态资产时可能仍显示旧材质。其他角色先按身体规范检查原画。成品贴图可直接沿用，简化底图按需补画。

[三版实拍](../Review/BloomPaint/README.md) · [离线同步放大](../Review/BloomPaint/index.html) · [默认版复测](../Review/BloomDefault/README.md) · [制作技能](../Skills/aster-bloom-skin/SKILL.md) · [身体规范](BodySpec.md)

## 打开与核对

更新旧工程时先在 Aster12 运行 [00-Build.cmd](../00-Build.cmd) 编译项目模块。使用已保存的演示资产时可直接运行 [01-Play.cmd](../01-Play.cmd) 或 [52-CrowdPlay.cmd](../52-CrowdPlay.cmd)，无须重建材质。

| 版本 | 启动选择 | 用途 |
|---|---|---|
| 重绘版 | 常规启动 | 沿用重绘贴图并启用 Weave 后期 |
| 重绘版历史光照 | -BalanceOff 或历史 -BloomPaint | 保留重绘图，使用 Layers 后期 |
| [结构精修版](BloomLayers.md) | -BloomLayers | 核对旧锁骨、肋弓和腰侧位置 |
| [第一版](Bloom.md) | -BloomCompare 或 -BloomSkin | 核对初版血色、光泽与颈影 |
| Bloom 之前 | -BloomOff | 保留原 Crowd 受光，回退到原角色皮肤 |

[59-BloomPaint.cmd](../59-BloomPaint.cmd) 进入穿甲实机预览。左右键切机位，空格控制转头，日光机位按住 L 扫光。传入 First 进入第一版，传入 Before 进入结构精修版。-BloomLayers 与 -BloomPaint 一起使用仍选择重绘版。其他历史专项试验使用各自的控制条件。

## 默认绑定与受影

| 对象 | 运行时实例 | 核对重点 |
|---|---|---|
| LS_Skin 身体 | `/Game/Bloom/Paint/MI_BloomPaint` | SkinControl 指向 SkinPaint，OutfitTouch 指向 PaintAndContact。保留 BodyAO 和独立线宽图 |
| LS_Face 面部及上颈 | `/Game/Bloom/MI_BloomPetal` | 面部使用 SDF，上颈接下颌影。JawShadow 为 0.63，FringeShadowDepth 为 1.15 |
| AsterInk09 后期体积 | `/Game/Bloom/Weave/MI_BloomInk` | 保留唯一的景深前通道与原有 Crowd 编号和测光。第一版的同名实例位于 /Game/Bloom 下 |

下颌影随头骨和主光方向移动，向颈缝收掉。脸部、上颈与躯干共用肤色基准。躯干用蒙皮后的法线和实际太阳可见度决定主影，衣物投影与形体阴影取更深的一次。短距自身 AO 用于限制补光和亮点、轻移分界。已有的暗面不再乘一遍投影或 AO。

局部灯通过 [Lantern](Lantern.md) 选主灯，复用分界宽度与受光结果，再加窄暖色。局部遮挡仍取接收亮度的近似。双色霓虹与弱月光继承 [Azure](Azure.md)。角色各自的受光与测光沿用 [Crowd](Crowd.md)。换装后把所有组件绑定到同一角色。

## 六张分离图与两张运行图

在 [Channels](../Pipeline/Bloom/Layers/Paint/Channels/) 中按需编辑五张灰度图和一张 RGB 乘色图。只在使用此格式时打包，未绘制的通道使用中性值。随工程提供的 [SkinPaint](../Pipeline/Bloom/Layers/Paint/SkinPaint.png) 和 [PaintAndContact](../Pipeline/Bloom/Layers/Paint/PaintAndContact.png) 均为 UV0、2048 × 2048 的线性 RGBA 数据，导入时关 sRGB，使用 BC7、Clamp，保留 Alpha 和 mip。Alpha 承载数据，导出时不要预乘。两张运行图需要按通道查看。

| 分离图 | 运行图与通道 | 画法 |
|---|---|---|
| [Warmth](../Pipeline/Bloom/Layers/Paint/Channels/Warmth.png) | SkinPaint R | 局部血色。已有红润时减弱，足够时置 0。衣缘暖色和 Pigment 需分别检查 |
| [Form](../Pipeline/Bloom/Layers/Paint/Channels/Form.png) | SkinPaint G | 浅起伏。128 中性，低值凹、高值凸。避开固定光向与成对的肌肉线 |
| [Lustre](../Pipeline/Bloom/Layers/Paint/Channels/Lustre.png) | SkinPaint B | 光泽许可。黑色禁亮，亮点强度还取决于主灯、视角和实际遮挡 |
| [Feather](../Pipeline/Bloom/Layers/Paint/Channels/Feather.png) | SkinPaint A | 形体交界柔度。128 沿用基准，高值放软，保留真实投影的边缘 |
| [Outfit](../Pipeline/Bloom/Layers/Paint/Channels/Outfit.png) | PaintAndContact R | 这一套衣装的贴肤暖色范围。黑色关闭，不写固定投影 |
| [Pigment](../Pipeline/Bloom/Layers/Paint/Channels/Pigment.png) | PaintAndContact G、B、A | 依次保存局部固有色的红、绿、蓝乘数，白色中性。只在少数凹处收笔 |

## 人体定位与换装

先在中性素体上定位骨点和皮肤表面，再穿回衣装检查。高领、护肩、腰带和裙子可以遮住结构。画面里被挡住的细节无需移到露肤处。下表为拉塞塔源模型的竖向毫米坐标，换角色后按新骨架、比例和 UV 重新标定。

| 部位 | 本角色的落笔依据 |
|---|---|
| 锁骨与肩峰 | 颈根约 809，前侧短弧在 802–806 附近。浅窝靠颈根，外端消失，高领盖住大部分锁骨 |
| 肩腋与胸廓 | 腋下约 774，沿跨岛的前折叠一小段暖色，胸侧顺曲面融入腋窝，胸骨中央向上渐隐 |
| 腰腹 | 脐点约 626.5，保留短暖棕弧、软晕与下缘反光。腰侧只留宽缓的体积变化，避免成对斜纹 |
| 骨盆与四肢 | 骨盆至大腿的蒙皮权重交界约 505–535。腿根转折在腰带以下，肘膝少量暖色，上臂与大腿留完整色块 |

换装先把 GarmentWarmth 设为 0。需要衣缘暖色时，按 [接触图重烘说明](../Pipeline/Bloom/SkinControl.md) 从相同绑定姿态重新测距。只更新 Outfit，再重新打包。保留 Pigment 的 RGB 乘数。原套装在 2.8 mm 内权重为 1，到 13 mm 衰减至 0，运行时跟着皮肤 UV 变形。换装和衣物滑动不会自动重测距离。

## 参数与验收

| 位置 | 重绘版起点 | 检查 |
|---|---|---|
| MI_BloomPaint | Rose 1.065，Anatomy 1.28，Lines 0.37 | 血色与浅窝分开调，缩到全身时细节不应抢过脸 |
| MI_BloomPaint | ShadeDetail 0.47，Sheen 0.97，GarmentWarmth 0.284 | 霓虹背光侧没有灰斑，换装后没有上一套护具的色痕 |
| MI_BloomPaint | Details 0 | 关闭旧脐点，避免和新笔触重叠 |
| Weave/MI_BloomInk | BloomRolloff 1，BloomLustre 0.92 | 强光保留暖色，小亮点跟随灯光和视角 |

- [ ] 校对颈肩法线、权重和 UV 岛。颈缝的 SkinPaint 回到 (0,128,0,128)，PaintAndContact 回到 (0,255,255,255)。[源图检查记录](../Pipeline/Bloom/Layers/Paint/atlas.json) 覆盖 62 个颈缝点和 299 个跨岛顶点。压缩、远景和动画仍需在引擎里复核。
- [ ] 看正午、树影、窗边与暖灯，检查颈缝、下颌影、上臂和腰侧。换装前后保持脸颈同色，扫光时影形与高光能移动。
- [ ] 看霓虹、月光与全黑。暗面保持连贯，衣缘暖色不复写阴影。多人交错时同一名角色的脸和身体应响应自己的灯。
- [ ] 运行 [61-BloomVerify.cmd](../61-BloomVerify.cmd) 核查当前默认。单独传 -BloomAudit 时，结果写入 Aster/Saved/BloomDefault/After。核对运行时实例、相机、曝光、头姿和黑场。

## 重烘与复拍

1. 只改图时，先在副本中编辑 Channels。进入 Pipeline/Bloom/Layers/Paint，运行 `python paint_channels.py pack`，再运行 `python paint_channels.py check` 逐字节检查。split 会覆盖分离图，只在明确从打包图恢复时使用。
2. 要从中性网格重建时，按 [导出说明](../Pipeline/Bloom/SkinControl.md) 准备 skin_data.npz，运行 `python bake_paint.py 路径/skin_data.npz --out 新目录`。先检查输出，再替换运行图。脚本按拉塞塔的拓扑和地标编写，只复用栅格化、扩边和校验函数。采用其他角色时按 [美术技能](../Skills/aster-bloom-skin/SKILL.md) 调整。
3. 首次从较早阶段重建时，先恢复主体、描边、眼睛和灯光。依次使用 [55-BloomBuild.cmd](../55-BloomBuild.cmd)、[58-BloomLayersCapture.cmd](../58-BloomLayersCapture.cmd) Rebuild、[60-BloomPaintCapture.cmd](../60-BloomPaintCapture.cmd) Rebuild。前两套材质均已存在时，仅重导重绘版贴图时可直接执行第 60 号脚本的 Rebuild。若更新过 Silk、Bloom 或 Layers 后期，先运行 [64-MotionRegression.cmd](../64-MotionRegression.cmd) Rebuild，生成上游的 [Balance](Balance.md)。最后运行 65-WeaveRegression.cmd Rebuild。重建会重设脚本列出的参数，先保留自调实例。
4. 60 号脚本省略 Rebuild 时只复拍重绘版，读取 Review/BloomLayers 的两组历史原图作为基准。三版原图、网页与指标位于 Aster/Saved/BloomPaint。预览工具需 Python、Pillow 与 NumPy。保留 Review 下的发布样片，只有在重新验收后再更新。

穿甲样片只能验证可见区域。盔甲下的结构还要核对中性网格和分离图。多人预算、动作、其他骨架、打包或目标设备的实际成本需要另测。
