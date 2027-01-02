# Aster 0.12　角色材质与场景制作手册

**[Aster Weave](Weave.md) 已纳入默认规范。** 原色五场和同色靛蓝逆光使用同一条动作。用 -WeaveOff 单独回退至 Balance。[实机与采样](../Review/Weave/README.md) · [65 号回归](../65-WeaveRegression.cmd)

**[Aster Veil 薄布与湿布贴肤](VeilSpec.md)（独立实验模块）。** 支持干态薄布轮廓透光、湿态贴肤/内衣/裙布透色、安全内收形变、动态重力流痕与任意宽高比双层实时捕获对齐。公开仓库仅提供代码、着色器、脚本、通用后期材质与规范文档（不含源自测试 VRM 的角色模型、贴图与录屏视频）。

**[Aster Apparel 通用风格化 PBR 服装](ApparelSpec.md)（Refs #8）。** 将碧蓝档案干净图形化阴影（`AsterClothMacroNL` 宏/微法线解耦、两级闭塞阴影、克制中性色温与暗部天光轮廓提亮）与风格化 PBR 质感融合。提供标准 `Normal + ORM` 直通及零贴图五档程序微纹母材质 `M_Aster_Apparel`，可作为常规服装基底与 `Aster Veil` 分层配合。

**[Aster Balance](Balance.md) 已纳入默认规范。** Weave 延续了原有的 Balance 调整。低角度逆光金属、室内暖灯皮肤、双色灯肤色协调三项默认值均为 1。传入 -BalanceOff 可保留重绘贴图并回到 Layers 后期。 [实拍与结果](../Review/MotionLight/README.md) · [基准录像](../Review/MotionLab/README.md)

**[Aster Motion 默认回归](Motion.md)**　角色着色和受光调整须跑 22 秒动作与五种光照，保留日光检查、多人和全黑验证。[播放前后对照](../Review/MotionLight/index.html) · [结果](../Review/MotionLight/README.md) · [64 号历史对照](../64-MotionRegression.cmd)

**[Bloom Skin 身体皮肤](BloomPaint.md)**　拉塞塔在常规 Play 与 Crowd 中默认加载重绘版。看[三版实拍](../Review/BloomPaint/README.md)和[默认版复测](../Review/BloomDefault/README.md)。成品贴图优先保留原画，已有血色的区域减弱或关闭额外暖色。自制简化底图按需补画控制图。[皮肤贴图技能](../Skills/aster-bloom-skin/SKILL.md) · [Tripo 角色制作技能](../Skills/tripo-anime-character/SKILL.md)

**[Crowd 多角色独立受光](Crowd.md)**　常规模式默认启用。使用 AsterCrowd 标签或注册接口为每名角色分配编号，共用一个后期通道。[多人实拍](../Review/Crowd/README.md) · [视频](../Review/Crowd/Laseta-Crowd.mp4) · [图板](../Review/Crowd/Scenes.jpg)

**[Lantern](Lantern.md) 与 [Azure](Azure.md) 默认规范**　新角色先验证密闭暖灯和双灯交接，再核对霓虹分界与月光转头。见 [13 组局部光](../Review/Lantern/README.md) 和 [16 组夜景与日照](../Review/Azure/README.md)。

**默认采用 Aster Weave、Balance、Bloom Skin、Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光、Lantern、Azure 和 [Crowd](Crowd.md)。** J 对照局部光，N 切换测光模式，P 切换整体画风，K 对照 Chroma 藏色，R 复位。　[光影规范](Chroma.md) · [发丝与珍珠预设](Silk.md) · [实拍](../Review/Silk/README.md)

**[Nocturne 默认规范](Nocturne.md)**　从拉塞塔正午进出书屋开始。观察进门、原地开关阅读灯、返回室外三个阶段，再检查霓虹和全黑机位。 [拉塞塔实拍](../Review/Nocturne/README.md) · [正午往返视频](../Review/Nocturne/Crossing.mp4)

**Aster Eye 默认规范**　新角色按眼白、虹膜、瞳孔、高光分区交付 EyeID，沿用单层受影和面部环境光保护。拉塞塔已接入，E 键对照旧版。 [眼部材质与验收](EyeSpec.md)　[12 秒实拍与逐帧对照](../Review/Eye/index.html)

**0.12 默认后期规范**　新建角色、服装与关卡默认使用 0.12 后期。沿用 0.11.1 的 Lumen 受光、面部颜色保护、单层受影、短距自身 AO 和前景描边。常规模式关闭旧版旁路，开启光晕与描边。场景和角色分别调色，最后共用一套镜头。 [后期参数与验收](PostSpec.md)

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

**0.11.1 默认受光规范**　从 0.11.1 起，新角色和换装默认接收 Lumen 间接漫反射与局部灯。面部保护、投影合并、自身 AO 和随光描边一起验收。起步先看环境光规范，旧版参数仅用于复现对应时期的画面。 [接入与验收](LightSpec.md)

[潮汐街道](../../Aster11/Review/index.html#Afternoon/Street)　[午后与落日对照](../../Aster11/Review/index.html#Afternoon/Street/Sunset)　[实机视频](../../Aster11/Review/Laseta-Coast11.mp4)　[本版工程说明](../README.md)

## 0.12 · 海岸余晖

[后期处理和参数](PostSpec.md)　[40 组前后对照](../Review/index.html#Sunset/Wide)　[20 秒实机视频](../Review/Laseta-Afterlight12.mp4)

以 0.11.1 受光规则为基础。重建完角色与环境后执行 20-PostLab.cmd -ChromaRig 和 28-SilkLab.cmd 恢复珍珠与 Chroma，再运行 48-LanternBuild.cmd 同步脸、发和后期，用 32-SilkAudit.cmd 检查。只改夜间调色可用 33-NocturneLab.cmd 重建 Silk 后期，37-NocturneAudit.cmd 复核。B 切换版本，V 轮换镜头。以下各版按键说明对应各自的历史工程。

## 0.11.1 · 环境光与受影

[制作规范](LightSpec.md)　[前后对照](../../Aster111/Review/index.html#Eaves/Close)　[同步环绕视频](../../Aster111/Review/Laseta-Light111.mp4)

重建材质后最后运行 `19-LightLab.cmd`。以下各版本操作说明及预览对应各自的历史工程。

## 0.11 · 海岸街景

从[海岸制作规范](CoastSpec.html)查阅街道、植被与海面设置。先在[午后街道](../../Aster11/Review/index.html#Afternoon/Street)确认阳光和树荫的位置，再分别看[玻璃立面](../../Aster11/Review/index.html#Afternoon/Glass)、[清水混凝土](../../Aster11/Review/index.html#Morning/Wall)、[路面积水](../../Aster11/Review/index.html#Sunset/Road/Noon)和[树荫与花丛](../../Aster11/Review/index.html#Afternoon/Leaves)。观察同一片天空如何影响反光、墙体暗面和树下光斑。

看[海面碎光与浪花](../../Aster11/Review/index.html#Sunset/Water/Noon)时固定机位切换时段。再从[防波堤与灯塔](../../Aster11/Review/index.html#Dawn/Beacon)拉到[海湾鸟瞰](../../Aster11/Review/index.html#Afternoon/Bay)，检查海天交界和远处建筑能否看出层次。

**0.11 实时操作。** 数字 1–6 依次选择日出、清晨、正午、午后、落日、晴夜。空格轮换十个机位，G 看角色全身，P 看树下近景。按住 Q 调早、E 调晚，T 播放或暂停昼夜变化，W 切换风与水波。按 R 回到午后街道。

**人物与环境一起验收。** 保留默认彩色描边，比较[全身在正午与落日下的投影](../../Aster11/Review/index.html#Noon/Hero/Sunset)。切到[树下近景](../../Aster11/Review/index.html#Afternoon/Portrait/Night)，看眼睛高光、肤色和发梢在午后和晴夜的变化。光照转暗时，确认皮肤、头发和铠甲仍能区分。

## 0.10 · 天空与大气

[0.10 工程说明](../../Aster10/README.md)　[午后积云](../../Aster10/Review/index.html#Afternoon/Tower)　[正午与落日](../../Aster10/Review/index.html#Sunset/West/Noon)　[晴空日记视频](../../Aster10/Review/Laseta-Sky10.mp4)

先从[天空与大气制作规范](SkySpec.html)查阅 0.10 的设置。预览页提供九个时段和六个机位。固定机位切换时段，先看[海湾的天际线](../../Aster10/Review/index.html#Afternoon/Bay)，再看[日出时的东侧天空](../../Aster10/Review/index.html#Dawn/East)。留意云顶亮边、云底层次和远处建筑的明暗变化。

**以下操作仅用于 0.10 工程。** 数字 1–9 从拂晓切到晴夜，空格轮换机位。G 看角色全身，P 看人物近景。按住 Q 或 E 调早或调晚，T 播放或暂停时间变化，W 切换云层飘动。R 恢复午后仰望积云的默认画面。

**0.10 角色对照。** 保持默认彩色描边开启。先比较[全身在落日和正午下的轮廓](../../Aster10/Review/index.html#Sunset/Hero/Noon)，再比较[晴夜与午后的脸部近景](../../Aster10/Review/index.html#Night/Portrait/Afternoon)。检查发梢能否从亮云中辨认，面部暗侧和眼睛高光能否保留层次，肩甲能否反映环境的冷暖。

从 0.9 起，角色默认启用**可变宽度彩色描边（New）**。历史 0.9 演示的面部、身体、衣装和主光沿用 0.6 的规范。头发与角共用的槽按 0.7 设置，尾巴的三个槽按 0.8 设置。各版本的演示按键会复用，操作时以当前工程为准。

## 0.9 · 角色描边

[描边制作规范](InkSpec.html)　[0.9 默认效果](../../Aster09/Review/index.html#Portrait/Off/New/B)　[0.9 材质回读](../../Aster09/Review/Stats/editor.json)　[验收与限制](InkSpec.html#verify)　[线宽图与材质接入](../Pipeline/InkLab.py)　[0.10 合成着色器](../../Aster10/Pipeline/SkyInk.ush)

沿用角色原网格，各材质槽用线性灰度图调线宽，黑色禁画。只在角色可见轮廓内侧合成一次，不为描边复制模型或添加外壳。线色随材质与受光变化，发梢收细，保留眉眼、鼻尖、口腔和宝石的原有细节。

**仅在 [Aster09 工程](../../Aster09/README.md) 中使用以下描边检查按键。** B 关闭描边，U 显示等宽黑线，C 显示等宽彩线，D 查看线宽遮罩。这四种模式只用于对照，再按同一个键返回 New。用左右方括号调整全局倍率。按 R 恢复默认设置后再验收。

## 0.8 · 龙尾与尾饰

[制作规范](TailSpec.html)　[卷尾背视](../../Aster08/Review/index.html#Curl)　[侧光红鳞](../../Aster08/Review/index.html#Scales/Flat/New/detail)　[逆光尾刃](../../Aster08/Review/index.html#Sunset/Off/New)　[局部 AO](../../Aster08/Review/index.html#Ridge/Dry/New/detail)

[0.8 工程说明](../../Aster08/README.md)　[0.8 尾刃透光实验](../../Aster08/Review/light.html)

先让直尾和卷尾时的红鳞与淡金腹甲都能看清分节，再调整背棘、尾刃、镶座和宝石。主光扫过红鳞时，微法线和逐片变化控制细碎高光。腹甲保留较宽、较轻的反光。透光仅给角质背棘和尾刃的薄处。

**仅限 0.8 工程的实时预览。** 按 B 切换新旧尾部材质，U 关闭鳞片微法线和逐片变化，C 关闭薄边透光，D 关闭尾部局部 AO。这四项互斥。按 X 在卷尾和直尾间切换，J 检查主光投影，R 恢复默认机位和效果。详细说明见[预览和检查](TailSpec.html#controls)。

## 按章节查阅

| 制作项 | 本页可查 |
| --- | --- |
| [01　面部与眼睛](FaceSpec.html) | 分件、图集、两类 SDF、法线、面部 AO、五官和表情驱动。刘海影深度默认 1.15，见[九组实拍](../Review/Fringe/README.md) |
| [02　身体皮肤](BodySpec.html) | Bloom Skin、身体分区、皮肤 AO、换装与接缝验收 |
| [03　头发与眉眼透显](HairSpec.html) | 发流四通道、发束分组、投影分区、透眉、天使环 |
| [04　衣装与配饰](WardrobeSpec.html) | 六套图集、七类材质、金属与皮革、裙摆定位、宝石反光 |
| [05　主光与自身 AO](ShadowStandard.html) | 默认配方、分界与环境分工、单层阴影、检查模式 |
| [06　龙翼与龙角](index.html#drake) | 翼膜厚度、翼骨与翼爪、角质生长方向、背光遮挡 |
| [07　龙尾与尾饰](TailSpec.html) | 鳞片高光、腹甲分节、背棘与尾刃透光、镶座与红宝石、卷尾姿态 |
| [08　角色描边](InkSpec.html) | 线宽灰度图、禁线区、材质线色和同机位对照 |
| [09　天空与大气](SkySpec.html) | 0.10 的九个时段、六个机位、云层变化及角色与环境的光色关系 |
| [10　海岸街景](CoastSpec.html) | 0.11 的六个时段、十个机位、建筑与路面、植被、海面和人物光色检查 |
| [11　环境光与受影](LightSpec.html) | Lumen、局部灯与受光标定 |
| [12　角色与场景后期](PostSpec.html) | 曝光、空气色、光晕与镜头 |
| [13　Aster Eye](EyeSpec.html) | 眼部分区、闭合量和视线 |
| [14　Chroma 光影](Chroma.html) | 明暗分区、交界藏色与反射色 |
| [15　Silk 珍珠](Silk.html) | 发束高光、分区与预设 |
| [16　夜间着色与测光](Nocturne.html) | 自动适配、角色受光与室内外过渡 |
| [17　Lantern 局部光](Lantern.md) | 主灯选择、补光与双灯交接 |
| [18　Azure 夜景肤色](Azure.md) | 霓虹分界、暗部反射与月光 |
| [19　Crowd 独立受光](Crowd.md) | 角色编号、独立测光、同屏走位与开销 |
| [20　Bloom Skin](BloomPaint.md) | 重绘版默认绑定、六图绘制与打包、分区受影、三版实拍 |
| [21　Motion 动作回归](Motion.md) | 八段动作、五组光照、日光检查、低角度金属反光与局部光肤色 |
| [22　Balance 受光](Balance.md) | 钢银反光、暖灯皮肤和双色灯肤色协调 |
| [23　Weave 织物与肤色](Weave.md) | 布料褶面、绒光、轮廓暖边、彩灯下的固有色与相对高度 |
| [24　通用风格化 PBR 服装](ApparelSpec.md) | 碧蓝档案干净影型与风格化 PBR 融合、宏微法线解耦、标准 PBR 贴图直通与五档零贴图微纹预设 |

## 0.7 · 龙翼与龙角

[龙翼和龙角制作说明](../../Aster07/README.md)　[翼膜数据](../Pipeline/DrakeMaps/Wing/README.md)　[角质数据](../Pipeline/DrakeMaps/Horn/README.md)　[0.7 挡光实验](../../Aster07/Review/index.html#Sail/Block/BlockFree)

0.8 沿用 `/Game/Drake07/` 的两套实例。两张数据图均为 UV0、2048² 线性 RGBA，使用 BC7 和 Clamp，保留 mip 与 Alpha。R 为原模型 8 mm 内的自身可见度，A 为材质分区。表中的毫米数按关卡缩放之前的尺寸计算。

| 部位与槽位 | 实例和数据 | 调整重点 |
| --- | --- | --- |
| 翼膜、翼骨和爪 · LD_Wings | MI_SunsetWing · [WingField](../Pipeline/DrakeMaps/Wing/WingField.png) | G × 3 为翼膜厚度，B 控制到翼指和前缘梁的距离。用 Density 和 Transmission 调整背光穿过翼膜的范围和亮度，红色翼骨与深色翼爪保持不透光 |
| 头发、角和发绳 · LH_Hair | MI_Ribbon_Pearl · [HornField](../Pipeline/DrakeMaps/Horn/HornField.png) | G × 45 为截面直径，B 为从根到尖的弧长比例。用 TipGain 调角尖透光、HornGrain 调节细纹。更换图集时同时核对角区、发流图和 UV 边界，保留头发响应 |

翼膜允许较宽的透光区域，角根保持厚实。主光从背面照射时，虚拟阴影贴图沿光线调整采样起点，以估计厚度之外的遮挡。网格仍写入原有深度。换模型、缩放或调整近处遮挡物时，应重查掠射角和贴近表面的漏光。

**仅在 0.7 工程中**，B 切换 0.6 和 0.7 的翼角，U 关闭透射，C 检查均匀透光，D 关闭细纹，X 忽略透射遮挡。上方两个 0.7 历史链接依赖同级 Aster07 目录。

## 新角色的交付顺序

1. **导入前确认尺度。** 保存可编辑 Blender 源、A Pose 的 FBX、法线、蒙皮、UV0 和形态键。记录头骨名、局部轴、模型与关卡缩放、材质槽名、图集分区和左右镜像关系。
2. **分开底色、数据与灯光。** 底色按 sRGB 读取，数据图用线性空间。底色里把强反光、固定的发影和换装接触影单独分层。形体影随光向变化，短距自身 AO 按活动范围烘焙。
3. **一起校准临近表面。** 同时检查脸与颈、眼皮与睫毛、前发与眉眼、腰带与衣服。普通投影与背光面重合时只取较深的一层。面部的 `FringeShadowDepth` 默认 1.15，让发梢轮廓在暗面仍可辨认。衣物和身体之间不烘固定投影。
4. **按默认描边验收。** 检查线宽图与各材质槽的对应关系。对照 [0.9 线宽遮罩](../../Aster09/Review/index.html#Bangs/Mask/New/detail)核对禁画区。回到 0.11，保留 New，在日光、树荫和逆光下检查侧脸、颈缝、发尖和细金属件。
5. **复核自动测光。** 固定正午时刻，测试角色进出暗室和原地开灯。检查出门后恢复日照、熄灯时没有残光，换装后所有组件同步更新。
6. **复核局部光。** 用 47 号脚本看暖灯和双灯交接，用 50 号脚本检查霓虹分界、月光转头和日照回退。用 52 号脚本观察多人交错时的光色与投影归属。
7. **保存并重新打开。** 确认材质实例、颜色图、分区图和控制参数均已保存。核对静止、转头、闭眼、极端视线、换装、扫光和远景。静态截图不能替代动作或平台验收。

## 常见版本差异

| 对象 | 旧入口 | 当前槽位 |
| --- | --- | --- |
| 面部 | 0.3 的 M_Petal | /Game/Bloom/MI_BloomPetal。五官使用 MI_AsterEye_Laseta，口腔跳过眼部响应 |
| 头发 | 0.4 的 M_Silk | /Game/Silk/MI_Ribbon_Pearl。眉眼的局部叠加沿用 /Game/Hair04/MI_BrowInk |
| 身体 | 0.5 的 MI_BlossomSkin | /Game/Bloom/Paint/MI_BloomPaint。读取两张控制图，保留 BodyAO 和蒙皮法线受光 |
| 衣装 | 0.5.1 及更早的通用材质 | /Game/Wardrobe06/MI_W06_ 加槽名。原装 LA_Pleats 在运行时使用 MI_Weave_Pleats。CPD 6 控制演示状态，0 为新版 |
| B 键 | 0.3 脸部、0.4 头发、0.4.1 投影、0.5 皮肤、0.5.1 自身 AO | 0.12 常规 Play 比较后期版本。0.6 中切换衣装，F5 / F9 控制自身 AO 的关与综合模式 |

## 迁移和重建

[0.11.1 运行时控制](../Aster/Source/Aster/Aster.cpp)　[海岸构建](../Pipeline/CoastLab.py)　[材质构建](../Pipeline/AOLab.py)　[服装构建](../Pipeline/WardrobeLab.py)　[翼角构建](../Pipeline/DrakeLab.py)　[龙尾构建](../Pipeline/TailLab.py)　[场景校验](../Pipeline/audit.py)

旧脚本有独立的目录和绑定目标。重跑 [FaceLab.py](../Pipeline/FaceLab.py)、[HairLab.py](../Pipeline/HairLab.py) 或 [SkinLab.py](../Pipeline/SkinLab.py) 会写回早期材质。更换实例前先另存美术调参。AOLab 会一起更新脸、发和身体三个槽，WardrobeLab 只更新六个衣装槽。如果重建了头发或整套材质，再用 `14-DrakeLab.cmd` 恢复翼角和头发的共用槽。尾部由 `15-TailLab.cmd` 单独构建。运行历史重建脚本之后请恢复描边、眼部和发丝绑定，按顺序执行 16-InkLab.cmd、22-EyeLab.cmd、28-SilkLab.cmd 和 48-LanternBuild.cmd，恢复 Nocturne、Lantern、Azure 和 Crowd，再运行 32-SilkAudit.cmd 回读检查。按 [Bloom 重建顺序](BloomPaint.md) 同步皮肤，依次重建 Balance 和 Weave，再运行 61-BloomVerify.cmd。

角色父材质重建后，用 `16-InkLab.cmd` 恢复线宽图接入。0.11 的海岸场景按[海岸制作规范](CoastSpec.html)重建，再按[描边制作规范](InkSpec.html#verify)检查禁画区和默认效果。0.10 的 `17-SkyLab.cmd` 会写入旧版的环境与角色合成，重现旧版时请在 [Aster10 工程](../../Aster10/README.md) 中操作。

参数缩写中，CPD 指 Custom Primitive Data，即随网格组件传入的运行时数据。0–2 存头心。3 保存 Crowd 编号，1–4095 由注册表分配，0 保留单人兼容路径。4 用于检查皮肤细节，5 控制自身 AO，6 控制衣装对照，7 保留给翼角，8 控制龙尾对照。9–11 写入指向主灯的世界空间方向。12 写入 Nocturne 测光结果，0 保留给未接入的资产，1–40 表示权重 0–100%。13 表示密闭遮光，14 为局部光形体权重，15 为霓虹分界弧度权重。16–23 预留给头部朝向，24–27 用于调试，28 控制闭口，29 控制发丝反光，30、31 记录闭眼量。专用区另查当前版本，新增控制前检查索引冲突。

UE 5.9.0 的这套开发工程使用 DX12、SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。着色器挂载仅针对开发环境。迁移到其他工程或打包前核对引擎版本、源补丁、材质数据编码和烹饪结果。
