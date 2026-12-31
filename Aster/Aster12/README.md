# Aster 0.12　海岸余晖

**[Aster Weave 默认规范](Docs/Weave.md)**　拉塞塔沿用象牙色原裙，夕阳下以褶面和粗糙度控制织物反光，强彩灯下保留脸与身体的固有色。另有同色靛蓝裙逆光测试。[实机对照](Review/Weave/README.md) · [全画幅](Review/Weave/Laseta.mp4) · [同步对照](Review/Weave/Compare.mp4) · [复测脚本](65-WeaveRegression.cmd)

**[Aster Veil 薄布与湿布贴肤](Docs/VeilSpec.md)**　独立实验模块（不影响默认启动）。提供 `UAsterVeilComponent`、14 个着色器、烘焙/材质生成脚本、通用后期材质 `/Game/Veil/Post/MI_BloomInk` 与完整制作规范（不含测试 VRM 派生模型、贴图与视频）。

**[Aster Balance](Docs/Balance.md) 已纳入默认规范。** Weave 延续了原有的 Balance 调整。低角度逆光金属、室内暖灯皮肤、双色灯肤色协调三项默认值均为 1。传入 -BalanceOff 可保留重绘贴图并回到 Layers 后期。 [实拍与结果](Review/MotionLight/README.md) · [基准录像](Review/MotionLab/README.md)

**[Aster Motion 默认回归](Docs/Motion.md)**　角色着色和受光调整须跑 22 秒动作与五种光照，保留日光检查、多人和全黑验证。[播放前后对照](Review/MotionLight/index.html) · [结果](Review/MotionLight/README.md) · [64 号历史对照](64-MotionRegression.cmd)

**Aster Bloom Skin 默认使用拉塞塔的重绘贴图。** [01-Play.cmd](01-Play.cmd) 和 [52-CrowdPlay.cmd](52-CrowdPlay.cmd) 在运行时选择重绘身体、上颈承影和精修后期。传入 `-BloomOff` 可切回接入前的 Crowd。已有检出先运行 [00-Build.cmd](00-Build.cmd)。

[身体皮肤默认规范](Docs/BloomPaint.md) · [制作技能](Skills/aster-bloom-skin/SKILL.md) · [三版实拍](Review/BloomPaint/README.md) · [默认版复测](Review/BloomDefault/README.md) · [下载后打开同步对照](Review/BloomPaint/index.html)

[59-BloomPaint.cmd](59-BloomPaint.cmd) 左右换机位，空格转头，日光机位按住 L 扫光。使用 [60-BloomPaintCapture.cmd](60-BloomPaintCapture.cmd) 重拍，使用 [61-BloomVerify.cmd](61-BloomVerify.cmd) 检查启动默认值。第一版与结构精修版分别保留在 [54](54-BloomPlay.cmd) 和 [57](57-BloomLayers.cmd) 号入口。

**默认启用 Aster Weave、Balance、Crowd、Lantern 和 Azure。** 01-Play.cmd 会收集带 `AsterCrowd` 标签的拉塞塔骨骼演员。动态生成的角色也可通过注册接口接入。

[多人独立受光规范](Docs/Crowd.md) · [拉塞塔多人实拍](Review/Crowd/README.md) · [同屏动态视频](Review/Crowd/Laseta-Crowd.mp4) · [场景图板](Review/Crowd/Scenes.jpg)

用 [52-CrowdPlay.cmd](52-CrowdPlay.cmd) 查看多人走位，用 [53-CrowdCapture.cmd](53-CrowdCapture.cmd) 复拍。下载工程后可打开[离线预览](Review/Crowd/index.html)。项目已有材质，更新旧检出时先用 [00-Build.cmd](00-Build.cmd) 编译。修改基础灯光材质时运行 [48-LanternBuild.cmd](48-LanternBuild.cmd)，用 [32-SilkAudit.cmd](32-SilkAudit.cmd) 检查基础绑定，再按 [Bloom 制作规范](Docs/BloomPaint.md) 同步皮肤。

**常规操作**　01-Play.cmd 中 J 切换整套局部光，N 独立切换 Nocturne，R 恢复启动设置。查看 GitHub 图集可直接打开 [Lantern](Review/Lantern/README.md) 和 [Azure](Review/Azure/README.md)。

**Aster Azure**　[霓虹与月光的 16 组实拍](Review/Azure/index.html) · [转头对照](Review/Azure/Turn.mp4) · [分界特写](Review/Azure/Edge.jpg) · [参数与复测](Docs/Azure.md)。50-AzurePlay.cmd 中用左右键换机位，J 切换本次调整，空格启停转头。

**Aster Lantern**　[局部主灯实拍](Review/Lantern/index.html) · [原暖灯镜头](Review/Lantern/Warm.jpg) · [技术说明](Docs/Lantern.md)。47-LanternPlay.cmd 固定关闭 Azure，单独对照 Lantern，J 比较前后，H 开关双灯交接。

**Silk 太阳逆光**　[实机对比](Review/Backlight/README.md) · [各部位颜色与强度](Docs/Silk.md) · [环绕镜头](Review/Backlight/Turn.mp4)。运行 46-BacklightCheck.cmd 复测日照遮挡、室内灯和开关。

**Aster Liquid 瓶中水**　运行 `42-LiquidPlay.cmd`，按空格触发横移急停，A / D 翻转，W / S 调整水量。 [实机对照](Review/Liquid/Response.mp4) · [15 秒主片](Review/Liquid/Aster-Liquid.mp4) · [八组静帧](Review/Liquid/README.md) · [使用说明](Docs/Liquid.md)

**默认启用 Nocturne 与自动测光。** 日照充足时保留原有画风。拉塞塔走进暗处后，脸颊和发束逐渐恢复底色，衣料在彩灯下仍有层次。常规模式按 N 依次切到关闭、仅昼夜、自动。

[夜间着色与自动测光规范](Docs/Nocturne.md) · [拉塞塔 12 组实拍](Review/Nocturne/README.md) · [12 秒进出书屋](Review/Nocturne/Crossing.mp4) · [离线对照](Review/Nocturne/index.html)

运行 `36-NocturnePlay.cmd` 进入正午书屋。用空格暂停轨迹，左右方向键手动移动，H 控制阅读灯，N 切模式，R 重播。固定站位开关灯，检查补偿能否跟着受光变化。

**基础画风**　Chroma 处理角色受光与明暗交界，Silk 头发默认使用珍珠精修预设，保留 Aster Eye。普通启动即可使用。按 P 对照整体画风，K 单独切换藏色，R 恢复默认。

常规 Play 中拉塞塔的 `MI_BloomPetal` 默认使用 `FringeShadowDepth = 1.15`。将它调回 `1.00` 可对照原版，`FringeDepth` 仍为 `0.80`。见[面部规范](Docs/FaceSpec.md)和[九组刘海影实拍](Review/Fringe/README.md)。

[Chroma 规范](Docs/Chroma.md) · [Silk 珍珠规范](Docs/Silk.md) · [11 组光影实拍](Review/Chroma/README.md) · [14 组发丝实拍](Review/Silk/README.md) · [移动投影](Review/Chroma/LightSweep.mp4) · [发丝动态演示](Review/Silk/Silk.mp4)

运行 `26-ChromaPlay.cmd` 单看 Chroma。`30-SilkPlay.cmd` 中按 1、2、3 在 Chroma、仅参数和精修之间切换，Tab 轮换预设。离线比较请打开 [Chroma 审片页](Review/Chroma/index.html)、[Silk 审片页](Review/Silk/index.html) 或[三套预设](Review/Silk/recipes.html)。

**Aster Eye 默认规范**　新角色按眼白、虹膜、瞳孔、高光分区交付 EyeID，沿用单层受影和面部环境光保护。拉塞塔已接入，E 键对照旧版。 [眼部材质与验收](Docs/EyeSpec.md)　[12 秒实拍与逐帧对照](Review/Eye/index.html)　[同步视频](Review/Eye/Compare.mp4)

`22-EyeLab.cmd` 重建眼部表面及后期，`23-EyeStills.cmd` 复拍十二组静态对照，`24-EyeMotion.cmd` 录制、测量并编码真实骨骼与形态键测试。历史后期图库保留 0.12 原始画面，最新眼部演示在 Review/Eye。

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../LICENSE.txt)

[前后对比页](Review/index.html#Sunset/Wide)　[同步实机视频](Review/Laseta-Afterlight12.mp4)　[后期规范](Docs/PostSpec.html)　[制作手册](Docs/index.html)　[上一版](../Aster111/README.md)

本版在 0.11.1 的 Lumen 环境光、单层阴影合并和随光描边之上，分开处理角色和场景的颜色，再用同一套景深、光晕和胶片曲线合成。主要调整位于 [Afterlight.ush](Pipeline/Coast/Afterlight.ush)、[后期材质生成脚本](Pipeline/CoastInk.py) 和 [相机设置](Aster/Source/Aster/Aster.cpp)。

**0.12 默认后期规范**　新建角色、服装与关卡默认使用 0.12 后期。沿用 0.11.1 的 Lumen 受光、面部颜色保护、单层受影、短距自身 AO 和前景描边。常规模式关闭旧版旁路，开启光晕与描边。场景和角色分别调色，最后共用一套镜头。 [在线实拍索引](../PostReview.md)

## 看画面

- 先看[当前重绘版](Review/BloomPaint/Highlights.jpg)的锁骨、腋窝和腰腹。放大[三版穿甲对照](Review/BloomPaint/index.html)，用 B 切换左侧基准，W 放大腰腹，C 放大锁骨，S 放大肩腋，0 恢复。
- 先看 [45 lm 暖灯](Review/Lantern/Warm.jpg)，再看 [霓虹与月光的交界](Review/Azure/Edge.jpg)。[双灯交接](Review/Lantern/Handoff.mp4) 检查主灯切换，[转头对照](Review/Azure/Turn.mp4) 检查脸颊分界和月光方向。
- 49-LanternCapture.cmd 单独复拍 Lantern，51-AzureCapture.cmd 在 Lantern 上对照 Azure。34、35、39 和 46 号历史复拍脚本关闭局部光扩展，保留对应时期的实验条件。

- 打开[刘海影离线对照](Review/Fringe/index.html)。先看逆光下眉毛上方和两眼之间的发尖，再切到正光，确认亮面没有整体变暗。
- 阅读 [Nocturne 审片记录](Review/Nocturne/README.md)。新旧两版都保留 Chroma、Silk 珍珠与 Aster Eye，单独比较 Nocturne 的影响。书屋演示里，5–7 秒是固定站位的开灯与关灯测试。
- 下表是 0.12 后期基线，仍可复现旧版对照。

复查早期后期处理时打开 Review/index.html。左侧为 0.11.1，右侧为 0.12。拖动中线对比，双击放大，A、B 单看两侧，C 恢复对照，X 交换左右，F 展开画面。相机、太阳、曝光与表情在每对原图中保持一致。

| 镜头 | 观察重点 |
|---|---|
| [05:40 灯塔](Review/index.html#Dawn/Bay) · [08:00 街道](Review/index.html#Morning/Street) | 云底与远山的分层、树荫里的斑马线和窗框 |
| [12:00 面部](Review/index.html#Noon/Close) · [15:30 海面](Review/index.html#Afternoon/Water) | 脸颊与发梢的高光、波纹和水下亮斑 |
| [18:28 全身](Review/index.html#Sunset/Wide) · [落日近景](Review/index.html#Sunset/Close) | 逆光肤色、眼睛和云边、低角度太阳的柔光 |
| [21:30 街道](Review/index.html#Night/Street) · [霓虹](Review/index.html#Neon/Close) | 暖窗和路灯的亮度、发束与瞳孔的颜色 |
| [屋檐](Review/index.html#Eaves/Close) · [冷窗暖灯](Review/index.html#Window/Wide) | 投影是否再次压暗已有阴影，窗户和台灯的冷暖是否清楚 |
| [密闭暗室](Review/index.html#Black/Close) · [手电筒](Review/index.html#Torch/Close) | 两版熄灯均为全黑，开灯后眼白和睫毛仍能分开 |

共 40 对、80 张 2560 × 1440 原图。视频为另外录制的 8 组匹配轨迹，左右分别保留 1920 × 1080，标注放在画面外。无音轨，无离线调色。

## 运行

- `01-Play.cmd` 进入落日全景。按 B 比较版本，V 轮换机位，空格或退格前后切场景，1 至 6 切换日照，方向键转动，按住 M 闭眼笑，R 复位。
- D 开关短距离亮部扩散和太阳柔光，I 切换描边，C 切换太阳投影接收。网页和实机的快捷键不同。
- `02-Editor.cmd` 打开编辑器。动态布光和镜头参数在 Play 时生效。默认发材质为 /Game/Silk/MI_Ribbon_Pearl，关卡保留 /Game/Silk/MI_SilkInk 作为原始绑定，默认 Play 在同一栏使用 /Game/Bloom/Layers/MI_BloomInk。
- 已保存材质，正常预览无需重建。完整源码检出和工具链参照[引擎内工程说明](../README.md)。设定 ASTER_UE59 为含 Engine 的 UE 5.9.0 安装目录，在本目录运行 `00-Build.cmd`。本机安装版使用兼容的 MSVC 环境。改后期源码后执行 `20-PostLab.cmd -ChromaRig` 和 `28-SilkLab.cmd`。运行 48-LanternBuild.cmd 同步面部、发束及后期后，再运行 `05-Audit.cmd`、`32-SilkAudit.cmd` 与 `37-NocturneAudit.cmd`。修改 Bloom 的父材质后按[分阶段重建顺序](Docs/BloomPaint.md)同步三版。只运行已保存的示例无须重建资产。
- 历史后期对照与眼部专项对照保留当时的头发与后期，方便复测。后期复拍使用 `03-Capture.cmd`，性能记录使用 `04-Bench.cmd`，验证和发布原图使用 `21-Verify.cmd`，录制视频使用 `08-Reel.cmd`。如已录完 960 帧，可用 `08-Reel.cmd -EncodeOnly` 重新合成。编码、复核需 Python 3.12、numpy、Pillow 和 imageio-ffmpeg，可通过 ASTER_PYTHON 指定解释器。相应脚本会更新本版输出。
- 验证环境为 Windows DX12、SM6、经典延迟渲染、软件 Lumen。详细采样结果、性能波动及适用限制见[后期规范](Docs/PostSpec.md)。
- Chroma 用 `25-Chroma.cmd`、`27-LightSweep.cmd` 拍摄。Silk 用 `29-SilkStudy.cmd`、`31-SilkMotion.cmd` 拍摄。复拍会更新对应目录的实拍与校验记录。
- `33-NocturneLab.cmd` 重建夜景所用的 Silk 后期，`34-NocturneStudy.cmd` 与 `35-NocturneMotion.cmd` 分别复拍静帧和视频，`37-NocturneAudit.cmd` 复核结果。复拍会更新 Review/Nocturne 中的对应文件。
- 刘海影参数已保存在面部父材质。`38-FringeLab.cmd -VerifyFringe` 只读检查，改动 [PetalAO.ush](Pipeline/AO/PetalAO.ush) 后用 `38-FringeLab.cmd` 更新父材质。`39-FringeStudy.cmd` 复拍并核验九组对照，`40-FringeAudit.cmd` 离线复核。
