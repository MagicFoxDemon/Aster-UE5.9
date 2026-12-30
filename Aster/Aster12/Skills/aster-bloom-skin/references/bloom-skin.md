# Bloom Skin 身体控制图制作

适用于 Aster 身体材质和需要这套控制图的美术资产。仅做 VRM、头发、绑定或面部贴图时，保持已有目标平台流程。脚本路径相对当前技能目录。Python 工具依赖 Pillow，Blender 脚本使用内置 NumPy。

## 从用户现有资产开始

1. 先确认身体母版、姿态、UV 通道和材质范围。复用素体时先查两张成品图或 Channels 中的六张图。有手调层就复制到工作目录再编辑。同一套装的衣缘由单独通道承担。
2. 需要定位时，在工作副本里隐藏服装和配件，按身体轮廓、真实关节、骨架、权重过渡与截面看正侧视图。确认颈根、肩峰、腋窝、肘、胸骨、脐点、骨盆到大腿的过渡和膝部。先按中性网格画，再穿回服装。高领、胸甲、腰带和裙摆可以遮住笔触，不为露出笔触把它们移到衣口。
3. 可用下面的命令生成 UV.png 与 landmarks.json。替换实际物体名、材质名与路径。--uv 是从 0 开始的通道索引或名称。--evaluated 读取当前姿态和视口修改器，仅在与实际导出网格一致时启用。输出用新目录。工具读取单张 0–1 图集。多材质模型应指定身体材质，多图块先分开处理。权重中心仅作定位提示，不能凭这个数值自动确定落笔点。

~~~powershell
& $blender --background --factory-startup --disable-autoexec $blend --python-exit-code 1 --python "$skillDir/scripts/bloom_uv.py" -- --object $body --material $skin --uv 0 --size 2048 --out $guide
~~~

## 绘制六张源图

同一工作目录的 Channels 中使用下列 8 位 PNG。单通道为 L 模式。保持 UV 方向、尺寸和线性数值一致，编辑时分开数据通道与透明度。底图、控制图、遮蔽、描边宽度和衣缘分别保留。

| 源图 | 打包位置 | 落笔方法 |
|---|---|---|
| Warmth.png | SkinPaint.R | 黑色起步。肩头、肘膝、指节以低频暖色为主。腋下顺真实折角收尖。暗侧收窄色差。 |
| Form.png | SkinPaint.G | 128 中性，浅窝低于 128，凸面高于 128。用短弧和分离的柔和色面提示体积。 |
| Lustre.png | SkinPaint.B | 黑色禁用，白色允许。肩峰和膝前少量短笔，腿部宽缓，左右高光大小和间距略有变化。高光由视角和受光决定。 |
| Feather.png | SkinPaint.A | 128 沿用原柔度。肘尖略收，上臂与大腿略放，保留赛璐璐主影。 |
| Outfit.png | PaintAndContact.R | 无衣物或未标定时全黑。只对实际贴肤的部件在绑定姿态下计算近接程度，悬垂部件和其他遮挡物排除。换装时换这一张。 |
| Pigment.png | PaintAndContact.GBA | 三通道 RGB，白色为中性乘数。只给脐窝、腋下等少数处补短而有色的凹痕。这里的蓝通道在打包后占用 Alpha。 |

**把结构画轻。** 锁骨靠颈根，由肩峰和胸骨位置决定，向外渐隐。腋下至胸侧留宽暖晕，主折只占一小段。胸骨中央向上消失。腹部中间留白，避免两条对称肋弓线和脐高处的 V 形斜纹。骨盆与腿根的折痕放在实际权重交界附近。脐部用短暖棕弧、外围浅晕和下缘小亮点，检查近景与远景。不要把主光、衣物投影、方向性高光或 AO 乘进固有色。四肢有大块柔软色面，避免逐条勾画肌肉。

**颈缝与 UV。** 沿接头渐退至 SkinPaint 的 (0,128,0,128) 和 PaintAndContact 的 (0,255,255,255)，保持脸与身体的肤色基准、法线及权重连续。跨岛优先在绑定空间绘制或投射。按实际边距扩边，拉塞塔 2048 图集使用 18 像素作为参考。核对 mip 远景串色和活动姿态。

## 打包与换装

以下三种入口择一使用。先设脚本路径，$work 使用独立工作目录，$baseline 指向带有两张已验收打包图的母版目录。写入默认拒绝覆盖。check 逐字节检查六个通道和两张打包图。

~~~powershell
$maps = Join-Path $skillDir 'scripts/bloom_maps.py'
~~~

**新绘。** 已有六张分离图时跳过 init。完成绘制后执行 pack 和 check。

~~~powershell
python $maps init $work --size 2048
# 在 Channels 中完成绘制后继续
python $maps pack $work
python $maps check $work
~~~

**局部重画。** 复制两张打包图到 $work，执行 `python $maps split $work`。编辑分离图后，在工作副本执行 `python $maps pack $work --replace` 和 `python $maps check $work`。

**只换装。** 传入新的灰度接触图，工具从母版恢复五张皮肤图，在全新目录交付两张打包图和六张源图。没有标定数据时将 --contact $newContact 换成 --clear-contact，并将材质的 GarmentWarmth 设为 0。旧灰度 OutfitTouch.png 可以作为接触通道的来源。不可直接将该灰度图绑定到新版四通道插槽。静态接触图不会重算动态布料间距。

~~~powershell
python $maps outfit $work --baseline $baseline --contact $newContact
python $maps check $work --baseline $baseline
~~~

## 技术检查与交付

- 重新运行 UV 工具，输出到另一个空目录，追加 --maps "$work/SkinPaint.png" "$work/PaintAndContact.png"。检查图集大小、共享材质边界、跨岛差异最大顶点。仅共享顶点能自动识别，分离头身还要在空间配对颈环。数值通过后仍要看实机。
- UE 导入两张图关闭 sRGB，使用线性 BC7 并保留 Alpha、Clamp 和 mip。重绘版以 SkinControl 读取 SkinPaint，以 OutfitTouch 读取 PaintAndContact。后者的 GBA 乘入 Base Color。Details=0 关闭程序脐点，避免重影。拉塞塔 MI_BloomPaint 起始值为 Rose 1.065、Anatomy 1.28、Lines 0.37、Sheen 0.97、ShadeDetail 0.47、GarmentWarmth 0.284。新角色先校准图集分区、颈部渐变和现有材质中的 UV 假设。
- 固定机位与曝光，对比日光、树影、暖灯、双色霓虹、弱月光、黑场以及转头、抬臂和换装。检查暗面没有灰斑，投影重合不加深，材料边界不跳色，遮住的笔触不移位，低照无常亮。保留母版、六张源图、两张打包图和相关对照。明确哪些机位、服装与引擎状态实际测过。
