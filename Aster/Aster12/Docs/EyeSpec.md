# Aster Eye · 眼部默认规范

**默认采用 Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光、Lantern、Azure 和 [Crowd](Crowd.md)。** J 对照局部光，N 切换测光模式，P 切换整体画风，K 对照 Chroma 藏色，R 复位。　[光影规范](Chroma.md) · [发丝与珍珠预设](Silk.md) · [实拍](../Review/Silk/README.md)

**[Nocturne 默认规范](Nocturne.md)**　眼白、虹膜、瞳孔与高光继续交给 Aster Eye。切换测光模式时，复核眼睑遮挡与全黑输出。

[打开实机演示](../Review/Eye/index.html)　[新版视频](../Review/Eye/Laseta-Eyes.mp4)　[同步对照](../Review/Eye/Compare.mp4)　[返回制作手册](index.html)

Aster 0.12 起，新角色与拉塞塔默认使用 Aster Eye。眼白、虹膜、瞳孔和反光分别受控。眉毛、睫毛、口腔继续使用原来的五官绘制方式。保持一套骨骼网格、同一曝光、同一场景光和现有的单层阴影合并规则。暗处仍可分辨眼神，完全关灯时眼睛随场景熄灭。

## 美术交付

- 交付带原始图层的眼部彩稿、UV0 底色和线性 RGBA 数据图 EyeID。四个通道依次标记 R 眼白、G 虹膜、B 瞳孔、A 高光。每个像素最多一个通道为 1，其余为 0，眉、睫毛和口腔四通道都为 0。A 是分类数据，导出时保留透明像素中的 RGB。
- 眼内件应有独立可选几何、互不冲突的 UV 岛及边距。上下眼皮与睫毛同向闭合，眼内件随表情回收。眼白若与脸共材质，应将眼区分配给眼部材质，或在脸部母材质中接入相同的眼区分支。全脸不能都套用五官光照。
- 眼白的上睑阴影画成一条连贯色带。虹膜保留上深下浅、边缘深色与下部弧光，瞳孔要能从虹膜中分辨。主反光由美术定形，视角仅驱动一层弱反射。高光不写在皮肤上。眼球与高光排除面部 AO，禁止第二层头模、穿透眼皮的绘制和常亮底色。
- 记录左右眼的 UV 方向、虹膜中心与半径、眼睛形态键和骨骼坐标系。拉塞塔以 U 0.5 为分界，图集左半对应角色右眼。其他布局需要改分眼逻辑。应检查所有使用中的 LOD 和实际眨眼曲线。

## 着色模块

[独立材质构建](../Pipeline/AsterEye/__init__.py)　[表面着色](../Pipeline/AsterEye/Surface.ush)　[环境响应](../Pipeline/AsterEye/Resolve.ush)　[角色接入](../Pipeline/EyeLab.py)

- 默认母材质为 /Game/AsterEye/M_AsterEye。拉塞塔的 LS_Features 绑定 /Game/AsterEye/MI_AsterEye_Laseta。常规 Play 的 LS_Face 使用 MI_BloomPetal，历史对照保留 MI_AO_Petal。E 键只切换新旧五官槽，复测时不要同时切换 B 键后期。
- 拉塞塔采用 [专用遮罩](../Pipeline/AsterEye/LasetaEyeID.png)，1024²、线性 BC7、保留 Alpha、最近点采样、无 mip、Clamp。按已核对的 UV 岛编译，脚本在 [atlas_mask.py](../Pipeline/AsterEye/atlas_mask.py)。更换数据图后在编辑器中重导对应纹理。材质构建器只负责首次导入，重建时保留已有实例参数。
- 新角色可使用 AsterEye.build 的独立图集、ID 图和描边图输入。省略 portrait_source 时直接保留自绘底色。拉塞塔接入 [PrismEye](../Pipeline/PrismEye.ush) 保留蓝青色纹理、虹膜细线和原有眉睫笔触。不同图集要重设 SplitU、LeftU、RightU、CenterV、RadiusU、RadiusV，并同步校准前发透显。
- 头部朝前与侧向向量分别从 CPD 16 和 20 起写入。CPD 30、31 存双眼闭合量。拉塞塔实测将右侧形态键写入 30、左侧形态键写入 31，合并 Blink、SmileEye 和各自的单侧键。反射随闭合逐步减弱，闭合量达到 0.973 后仅裁掉眼内件。实际闭眼形状依靠骨骼网格形态键，旧有的前发透显仍单独受头发遮挡和眨眼控制。
- 使用经典延迟渲染的 Cloth 路径。GBuffer D 的 R/G 为 185/143，A 为 185、186、187、188 时分别代表眼白、虹膜、瞳孔、反光。只在可见眼区复用线宽字段。眼区不画屏幕描边，原画的深色虹膜边和睫毛直接保留，其他部位沿用原编码。
- 当前 /Game/Bloom/Balance/MI_BloomInk 沿用 MI_SilkInk 的眼部响应，执行顺序在色彩处理之后、景深和时域重建之前。通过深度和脸部标签筛选眼下及两侧的 12 个邻点，用真实 HDR 受光估计局部亮度和色相。弱光保护眼白和亮点，强光限制眼白和虹膜，给高光留出空间。采样不足时减弱修正。不追加全屏通道或重复乘阴影。该模块依赖 Aster 的 GBuffer 与后期接口。

## 调整顺序

1. 先核对 EyeID 与头部坐标。在全黑、单灯、正午和夕阳场景检查眼白与脸颊关系，再调整细节。所有线性增益都是相对起点。
2. 五官实例的 WhiteLevel、IrisLevel、GlintLevel 均从 1 开始，PupilLevel 为 0.78，Sheen 为 0.82。先校准瞳孔与虹膜的明度差，再调点状高光和弱反射。UsePortraitArt 控制原有绘画层。
3. 当前 MI_BloomInk 与历史 MI_SilkInk 的 EyeBalance 和 EyeGlint 默认都是 1。前者混合环境修正，后者影响高光目标。要与完整旧版对照请使用 E。头发投影、角色受影与场景曝光独立调试。

## 拉塞塔实测

[逐帧数据](../Review/Eye/stats.json)　[静帧校验](../Review/Eye/stills.json)　[编码回读](../Review/Eye/video-check.json)　[编辑器回读](../Review/Stats/editor.json)

- 0 至 4 秒为[拂晓连眨](../Review/Eye/index.html#blink)。快速连眨两次，再普通眨眼和闭眼笑。4 至 8 秒为[落日转头](../Review/Eye/index.html#turn)，固定相机，颈骨与头骨约按 29% 和 71% 分配旋转，偏航约 ±49°、俯仰约 ±4°，回正时再眨眼一次。8 至 12 秒为[正午变距](../Review/Eye/index.html#distance)，水平视场角 38°，相机到构图目标的距离从 0.76 米至 5.28 米再返回。变距时目标点也从面部移至全身构图中心。
- 两条轨迹每条 288 帧、24 帧每秒，1920 × 1080。新版保留完整画面，另加画外标题。对照视频前两段中心裁切，远景段等比缩放显示全身。新旧镜头参数、眨眼曲线及头部姿态记录一致。额外检查 12 组 2560 × 1440 静帧，含窗边、双色霓虹、闭眼和暗室。关灯后两版全帧最大 RGB 均为 0。
- 眼眶随实际头骨姿势投影，用局部颜色和邻域亮度筛查。五次完全闭合共 12 个采样帧，未发现肉眼可见的瞳孔或白色高光穿出。按 0 起始编号，第一轮第 15 帧在睫毛下缘有 1 个暗青像素，下一帧变暗。第 80 至 83 帧的暖色候选落在睫毛与眼皮褶线之间，放大复核为肤色。该筛查不等同于精确的材质 ID 读回。
- 变距最远时虹膜约 16 像素宽，主色与眼神光仍可辨，细线会合并。极限转角时远眼收为窄蓝边，新旧版均可见。多角色脸部重叠、遮挡眼下皮肤、画面贴边时仍要留意邻点误采。测试为定轨录制，每个运动姿势保留 4 个引擎更新步，反映的是导出帧效果。实际帧率、其他 LOD、快速甩头与多人性能需另测。

## 复现

- 运行 01-Play.cmd，V 切换近景，E 切换五官，M 按住闭眼笑，R 回到默认状态。
- 修改 C++ 后运行 00-Build.cmd。更新眼部表面或接入逻辑后运行 22-EyeLab.cmd。仅修改环境响应可运行 20-PostLab.cmd。完成后执行 28-SilkLab.cmd，再用 05-Audit.cmd 与 32-SilkAudit.cmd 回读校验。
- 23-EyeStills.cmd 复拍静帧，24-EyeMotion.cmd 采集并验证动画。已有原始帧可用 24-EyeMotion.cmd -EncodeOnly 重做编码。需要 Python、NumPy、Pillow 与 imageio-ffmpeg。录制输出在 Aster/Saved/Eye，审片页与验证结果在 Review/Eye。复拍会刷新对应文件。
- [面部规范](FaceSpec.html)　[前发与眉眼](HairSpec.html)　[主光合并](ShadowStandard.html)　[后期处理](PostSpec.html)　[工程说明](../README.md)　[Epic EULA](../../../LICENSE.txt)
