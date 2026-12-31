# Aster 0.12 · 海岸余晖

**[Aster Weave 默认规范](Aster12/Docs/Weave.md)**　拉塞塔沿用象牙色原裙，夕阳下以褶面和粗糙度控制织物反光，强彩灯下保留脸与身体的固有色。另有同色靛蓝裙逆光测试。[实机对照](Aster12/Review/Weave/README.md) · [全画幅](Aster12/Review/Weave/Laseta.mp4) · [同步对照](Aster12/Review/Weave/Compare.mp4) · [复测脚本](Aster12/65-WeaveRegression.cmd)

**[Aster Veil 薄布与湿布贴肤](Aster12/Docs/VeilSpec.md)**　新增独立实验模块（不影响默认 Laseta 流程），含 C++ 运行时组件、着色器、烘焙/材质脚本、通用后期材质与技术制作规范（不含测试 VRM 派生模型、贴图与视频）。

**[Aster Balance](Aster12/Docs/Balance.md) 已纳入默认规范。** Weave 延续了原有的 Balance 调整。低角度逆光金属、室内暖灯皮肤、双色灯肤色协调三项默认值均为 1。传入 -BalanceOff 可保留重绘贴图并回到 Layers 后期。 [实拍与结果](Aster12/Review/MotionLight/README.md) · [基准录像](Aster12/Review/MotionLab/README.md)

**[Aster Motion 默认回归](Aster12/Docs/Motion.md)**　角色着色和受光调整须跑 22 秒动作与五种光照，保留日光检查、多人和全黑验证。[播放前后对照](Aster12/Review/MotionLight/index.html) · [结果](Aster12/Review/MotionLight/README.md) · [64 号历史对照](Aster12/64-MotionRegression.cmd)

### Bloom Skin · 拉塞塔皮肤重绘

**普通 Play 和 Crowd 默认使用重绘版。** 身体读取 SkinPaint 与 PaintAndContact。按素体地标绘制的肤色和起伏可与衣缘接触分开更新。使用 `-BloomOff` 可回到加入 Bloom Skin 之前的材质。

[默认规范](Aster12/Docs/BloomPaint.md) · [16 组实拍与三版对照](Aster12/Review/BloomPaint/README.md) · [多人复验](Aster12/Review/BloomDefault/README.md) · [制作技能](Aster12/Skills/aster-bloom-skin/SKILL.md) · [六张源图](Aster12/Pipeline/Bloom/Layers/Paint/Channels/)

### 多人、环境光与其他默认效果

**Crowd 默认启用。** 普通模式保留原按键。[52-CrowdPlay.cmd](Aster12/52-CrowdPlay.cmd) 打开拉塞塔多人演示。

[多人独立受光规范](Aster12/Docs/Crowd.md) · [拉塞塔多人实拍](Aster12/Review/Crowd/README.md) · [同屏动态视频](Aster12/Review/Crowd/Laseta-Crowd.mp4) · [场景图板](Aster12/Review/Crowd/Scenes.jpg)

**Lantern 与 Azure 已纳入角色默认光照。** Lantern 让脸和发束共用一个主灯方向，其余灯光补色。Azure 只在双色霓虹和弱月光下调整肤色与交界藏色。保留 Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光和刘海影深度 1.15。

[局部光规范](Aster12/Docs/Lantern.md) · [夜景肤色规范](Aster12/Docs/Azure.md) · [13 组局部光实拍](Aster12/Review/Lantern/README.md) · [16 组夜景与日照对照](Aster12/Review/Azure/README.md) · [双灯交接](Aster12/Review/Lantern/Handoff.mp4) · [连续转头](Aster12/Review/Azure/Turn.mp4)

**默认启用 Nocturne 与自动测光。** 日照充足时保留原有画风。拉塞塔走进暗处后，脸颊和发束逐渐恢复底色，衣料在彩灯下仍有层次。常规模式按 N 依次切到关闭、仅昼夜、自动。

[夜间着色与自动测光规范](Aster12/Docs/Nocturne.md) · [拉塞塔 12 组实拍](Aster12/Review/Nocturne/README.md) · [12 秒进出书屋](Aster12/Review/Nocturne/Crossing.mp4)

**基础画风**　Chroma 处理角色受光与明暗交界，Silk 头发默认使用珍珠精修预设，保留 Aster Eye。普通启动即可使用。按 P 对照整体画风，K 单独切换藏色，R 恢复默认。

面部材质的 `FringeShadowDepth` 默认 **1.15**。对照[刘海影实拍](Aster12/Review/Fringe/README.md)，检查暗面上的发影和[主光合并规则](Aster12/Docs/ShadowStandard.md)。

[Chroma 规范](Aster12/Docs/Chroma.md) · [Silk 珍珠规范](Aster12/Docs/Silk.md) · [11 组光影实拍](Aster12/Review/Chroma/README.md) · [14 组发丝实拍](Aster12/Review/Silk/README.md) · [移动投影](Aster12/Review/Chroma/LightSweep.mp4) · [发丝动态演示](Aster12/Review/Silk/Silk.mp4)

**Aster Eye 已默认启用。** 拉塞塔使用四通道眼部分区。按 E 切换眼睛新旧效果。 [制作与验收规范](Aster12/Docs/EyeSpec.md) · [12 秒实机](Aster12/Review/Eye/Laseta-Eyes.mp4) · [新旧同轨对照](Aster12/Review/Eye/Compare.mp4)

[当前版本运行说明](Aster12/README.md) · [后期规范](Aster12/Docs/PostSpec.md) · [20 秒前后对比](Aster12/Review/Laseta-Afterlight12.mp4)

**默认工程为 Aster/Aster12。** 在 0.11.1 的环境光、主光合并、AO 和描边基础上叠加 0.12 后期。Aster 是独立维护的 Unreal Engine 修改分支。引擎及修改适用 [Unreal Engine EULA](../LICENSE.txt)。

[制作手册](Aster12/Docs/index.md) · [全部 40 组实拍](PostReview.md) · [前期调研](Aster59/ArtDirection/Aster-Study.pdf) · [可编辑模型](Aster59/Pipeline/Import/Laseta_A.fbx) · [原始贴图](Aster59/Pipeline/Import/Textures)

## 下载与运行

仓库包含引擎历史。要使用安装版编辑器运行最新示例，可在短路径下使用 Git 进行稀疏检出。保留 Git 元数据和下列基线对象，项目同步时要比较上游文件。

```powershell
git clone --filter=blob:none --sparse --single-branch --branch aster/0.12-post https://github.com/MagicFoxDemon/Aster-UE5.9.git
Set-Location Aster-UE5.9
git sparse-checkout set Aster/Aster12 Aster/Aster59/ArtDirection Engine/Shaders/Private
git rev-parse HEAD
git merge-base --is-ancestor 3eff67728f3af055923319b71972e86b39cc77bd HEAD
```

运行示例使用官方 Windows 版 UE 5.9.0、Windows SDK、UE 支持的 Visual Studio C++ 工具链和 Python 3.12。下载示例后，用浏览器打开[刘海影](Aster12/Review/Fringe/index.html)、[夜景与自动测光](Aster12/Review/Nocturne/index.html)、[发丝](Aster12/Review/Silk/index.html)与[插画光影](Aster12/Review/Chroma/index.html)专项对照。为避免工具版本冲突，请使用单独的 Python 环境。

```powershell
Set-Location Aster/Aster12
$env:ASTER_UE59 = 'C:\Program Files\Epic Games\UE_5.9'
python -m pip install numpy Pillow imageio-ffmpeg
.\00-Build.cmd
.\05-Audit.cmd
.\32-SilkAudit.cmd
.\37-NocturneAudit.cmd
.\01-Play.cmd
```

首次同步时，Git 可能需要联网读取官方标签的对象。离线工作前请先完成一次同步。把 ASTER_UE59 换成包含 Engine 子目录的实际安装路径。项目在本地生成被忽略的 ShaderMirror，复用官方编辑器。开发机的 UE_SDKS_ROOT 可通过本机环境指定。完整源码构建按[上游构建文档](../README.md)准备依赖，避免将安装版引擎与自编译编辑器的模块混用。源码版的独立分支标识位于编辑器标题与启动日志中。

## 默认验收

运行 `36-NocturnePlay.cmd`。在正午书屋对照室外日照、跨过屋檐、原地开关阅读灯和返亮。换装时同步网格组件的 CPD 12，按[自动测光规范](Aster12/Docs/Nocturne.md)检查天空球、遮挡查询与暗室黑场。

在 0.12 工程按 B 对比整套后期，V 切换机位，空格切换场景，D 单独切换近邻扩散和太阳柔光，C 单独切换角色接收太阳投影。以固定机位、时刻和曝光分别检查落日逆光、正午肤色、清晨街道、霓虹、熄灯与手电筒。详见[后期规范](Aster12/Docs/PostSpec.md)、[环境光规范](Aster12/Docs/LightSpec.md)和[主光与 AO](Aster12/Docs/ShadowStandard.md)。

## 历史工程与资料

| 目录 | 内容 |
|---|---|
| [Aster57](Aster57/Pipeline/Design.md) · [Aster59](Aster59/Tools/notes.md) | 5.7 管线选型、5.9 迁移、调研、原始角色导入与贴图 |
| [Aster03](Aster03/README.md) · [Aster04](Aster04/README.md) · [Aster041](Aster041/README.md) | 面部、眼睛、前发透显与单层受影 |
| [Aster05](Aster05/README.md) · [Aster051](Aster051/README.md) | 皮肤、AO 烘焙与对照 |
| [Aster06](Aster06/README.md) · [Aster07](Aster07/README.md) · [Aster08](Aster08/README.md) | 衣装与饰品、龙翼、角、尾部 |
| [Aster09](Aster09/README.md) · [AsterToneLab](AsterToneLab/README.md) | 可变线宽描边与后期实验 |
| [Aster10](Aster10/README.md) · [Aster11](Aster11/README.md) | 动态天空与海岸材质 |
| [Aster111](Aster111/README.md) | 六类光照与十一景受光基线 |
| [Aster12](Aster12/README.md) | 默认后期、Nocturne 自动测光与日间进出书屋对照 |

历史项目是制作记录。查看旧版时将相应目录加入稀疏检出。其启动器和烘焙脚本会引用原工作机路径、原始 Blender 工程或当时的工具链，重新生成前应核对输入与输出。旧补丁已按提交顺序合入引擎，不要在当前分支上重复应用。成品工程包含可编辑的 UE 网格、材质、贴图及地图。只需重放与审查画面时，无需重新烘焙角色。

## 重建素材

FBX 和贴图是 UE 导入数据，历史工序中引用的外部 Blender 工程与分层 PSD 未随引擎上传。离线重烘时按各部件的 README 准备 Blender、Embree、MSVC 和源文件。各脚本的 --help 列出可覆盖的输入路径。视频脚本还会读取 Windows 微软雅黑字体 msyh.ttc 和 msyhbd.ttc。仅打开现成项目、播放对比或查看报告无需这些重烘依赖。
