# Aster Weave　逆光织物与彩光肤色

**常规 Play、Crowd 和 Motion 默认采用 Weave。** 拉塞塔继续穿象牙色百褶裙。使用 -InkSkirt 可以在同一角色上检查深色布料。两种配色都能用 -WeaveOff 回退至 Balance。

[实机对照与数据](../Review/Weave/README.md) · [22 秒动态对照](../Review/Weave/Compare.mp4) · [离线播放器](../Review/Weave/index.html) · [服装分区](WardrobeSpec.md) · [身体控制图](BloomPaint.md) · [动作回归](Motion.md)

![拉塞塔在夕阳及双色灯下的同色对照](../Review/Weave/Keyframes.jpg)

## 看哪几处

- **夕阳逆光**　先看第 289 帧的裙腰、胯甲和下摆，再看第 367 帧的侧弯。背光时，深色褶面有偏冷的宽反光，靠太阳的一侧有窄暖边。反褶内仍能看到布的底色。腰带、扣件、鞋底和银甲各自保持原有的反光形状。
- **双色霓虹**　看第 108 帧上臂与脸颊，再从第 310 帧连续看到第 367 帧。下颌、颈侧与腹部保留底色，蓝灯和玫红灯的区别在转面和轮廓上最明显。保留脸部的距离场分界、刘海投影深度 1.15 和身体本来的微弱暖色。
- **日常光线**　用原色正午、树影、室内暖灯检查颜色与明暗分区。暗室关灯检查全黑，近景检查眼睛，高速移动检查细线和纹理闪烁。多人各自选灯，单独记录每个角色的接收编号。

## 参数与回退

景深前体积 AsterInk09 保留一个权重为 1 的实例。运行时载入 /Game/Bloom/Weave/MI_BloomInk，原有 Balance、Bloom Skin、Silk 珍珠和 Aster Eye 保持启用。下表前五项位于后期实例的 Aster | Weave 分组。后两项在裙装实例。所有标量的美术调整范围为 0 至 1。

| 参数 | 默认 | 调整依据 |
|---|---:|---|
| FabricReturn | 1 | 逆光布料总强度。整块暗布被抬成灰色时先降低它。为 0 时连同新增绒光与暖边一起关闭 |
| FabricNap | 1 | 纤维在掠射角的宽反光。绒布偏宽，较光滑的缎边保留紧一些的光带 |
| FabricWrap | 1 | 布料外轮廓接收远处亮背景的程度。面对暗背景不补光，贴近另一个角色时不借对方的颜色 |
| SkinChroma | 1 | 高饱和主灯与双色灯下的肤色回补和高亮压缩。为 0 时同时关闭下半身亮度调整 |
| SkinFocus | 1 | 仅改变强彩灯下身体的纵向明度。想保留原有腿部亮度时调低。脸部和上颈不使用这项衰减 |
| FoldDepth | 1 | 控制裙褶法线和粗糙度起伏。优先按布料厚度和褶距调整。衬布无需套用主裙控制图 |
| InkDye | 0 | 拉塞塔专用试色。靛蓝测试的两侧均为 1，保留原纹样和滚边 |

- [01-Play.cmd](../01-Play.cmd)、[52-CrowdPlay.cmd](../52-CrowdPlay.cmd) 和 [62-MotionLab.cmd](../62-MotionLab.cmd) 均可传入 -InkSkirt。交互动作可使用 -MotionScene=2 从夕阳开始，左右换灯、空格暂停、逗号和句号逐帧移动。
- -WeaveOff 保留 Balance 和 Bloom 重绘版，关闭 Weave 后期与新增褶皱。-InkSkirt -WeaveOff 使用同一靛蓝染色和零 FoldDepth。-BalanceOff 回到 Layers，同时关闭 Balance 与 Weave。-BloomOff 回到引入 Bloom Skin 前的组合。
- 正常启动时只接管拉塞塔的原装 LA_Pleats 槽和已知的 Weave 裙装实例。原始网格和关卡没有写回。编辑器打开关卡时仍可能看到历史绑定，请以运行时 WEAVE_BIND 和 BLOOM_BOUND 为准。

## 织物制作与接入

保留原色图的纹样、滚边和缝线。分区图按最近邻读取，粗糙度和褶皱图保留 mip。宽反光随蒙皮后的折面移动，细节由原有织纹、切线法线和粗糙度决定。拉塞塔的控制图从静止网格烘焙，记录 32 道外脊、16 道凹谷和沿 UV0 横向的坡度。[褶裙控制图及烘焙方法](../Pipeline/Weave/Pleats.md)

1. 检查服装的 Regions。该项目仅将 226.122 识别为布料，也就是 4 号区。226.203 属于暗皮革和鞋底。LA_Pleats 图集里的腰带、胯甲与银扣不参与布面着色。缎边根据布区内部粗糙度收紧光带。
2. [Pleats.ush](../Pipeline/Weave/Pleats.ush) 在低角度太阳、背光视角、非密闭且局部灯较弱时调节法线和粗糙度。对远景和浅色底图减弱。更换衣物需按自己的褶向与 UV 重画控制图，参考图集的几何提取脚本只适用于拉塞塔。
3. [Weft.ush](../Pipeline/Weave/Weft.ush) 结合实际太阳、视角、接收者躯干日照可见度、局部灯和像素实收亮度，给深色布面增加有限的天空反光与顺光暖边。保留原生漫反射和 GGX 细节。自身 AO 只约束新增反射，不再压暗已有阴影。
4. [Wrap.ush](../Pipeline/Weave/Wrap.ush) 复用描边邻域，只在外缘选取深度落后超过 42 厘米且未标记为角色的背景。满足条件时最多追加一次背景颜色读取。避免第二层网格与额外的全屏通道。

## 彩灯下的皮肤

[ChromaticSkin.ush](../Pipeline/Weave/ChromaticSkin.ush) 在 Lantern 的脸部和皮肤分支内工作。保留原来的亮暗面、交界藏色及投影合并。单灯看主灯的通道饱和度和强度，双色灯结合 Azure 权重。弱月光减弱这项修正。使用每个像素自身的底色比例限制染色，适度压缩亮面，在掠射角、补光一侧保留更多原灯色。眼睛、眉睫、头发和金属不进入此分支。

[角色测光表](../Aster/Source/Aster/CrowdLighting.inl) 保持每个接收者六个纹素。第 3 列 W 为角色组件原点到头部采样点的垂直距离，第 4 列 Z 为组件原点相对相机的高度，列号从 0 起。第 4 列 W 仍为 Nocturne 权重。用重建的像素位置计算相对高度，保留各角色独立响应。无有效行或高度不足 5 厘米时跳过纵向衰减。新骨架要核对组件原点、头骨与站高。

## 复测与交付

1. 更新已有工程先运行 [00-Build.cmd](../00-Build.cmd)。已附 UE 5.9 材质和控制图。用 [65-WeaveRegression.cmd](../65-WeaveRegression.cmd) 录制原色五场加靛蓝逆光，每边 3960 帧。预留约 22 GiB 临时空间。运行环境需要 Windows、DX12、SM6、Python 3.10 以上、NumPy、Pillow、imageio-ffmpeg 和中文字体。可设置 ASTER_UE59 与 ASTER_PYTHON。
2. 传入 Rebuild 会执行 [WeaveLab.py](../Pipeline/Weave/WeaveLab.py)，恢复默认参数并重建褶裙材质。先保存手调实例。修改上游着色时依次更新 Wardrobe 与 Ink、Bloom 与 Layers、[Balance](Balance.md)，最后重建 Weave。修改褶裙几何后先重新烘焙。
3. 连续录制按固定 60 Hz 驱动、30 fps 采集，使用同一动作、相机、灯光与曝光。原始帧保存到 Aster/Saved/MotionLab 下的 WeaveOld 和 WeaveNew，复拍会覆盖同名临时文件。保留帧与日志后传入 Report 可重新核验并输出两条影片，结果位于同目录 WeaveReport。公开的 Review/Weave 不随复拍覆盖。
4. 使用 [采样方法](../Pipeline/Weave/WeaveQA.md) 分开看纯裙布、腰带与胯甲、上身皮肤和腿部，再运行 [61-BloomVerify.cmd](../61-BloomVerify.cmd) 检查普通启动、17 个固定镜头、多人受光、全黑和历史回退。动作录像只用于比较画面，性能与打包另测。
