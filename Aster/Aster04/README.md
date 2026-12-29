# Aster 0.4　拉塞塔 · 发间光影

[查看实机对比](Review/index.html)　[放大透眉效果](Review/index.html#ink)　[观看 12 秒视频](Review/Laseta-Hair04.mp4)　[面部规范与验收表](Docs/FaceSpec.html)　[发流图制作](Pipeline/Flow/README.md)

这份开发工程运行于本机 UE 5.9.0，使用 Windows DX12、SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。0.3 原工程、拉塞塔源模型和官方安装均保留。视频是逐帧实机采集，镜头在环绕，角色保持原有站姿。0–4 秒检查发束反光与眨眼，4–8 秒固定镜头看太阳横扫，8–12 秒从后发绕回夕照下的面部。

## 在 UE 中查看

双击 `01-Play.cmd` 看实际效果，`02-Editor.cmd` 进入关卡。进入 Play 后由 AAsterMode 注入头骨参数和眉眼叠加材质。单独打开网格预览器时不会运行这段逻辑。

| 控制 | 功能 |
| --- | --- |
| 空格、← → | 轮流看 24 款预设或围绕角色调整镜头 |
| Q / E、↑ ↓ | 调整太阳方位和高度 |
| V、G、0 | 透眉俯角、后发、正面 |
| B | 同机位切换 0.3 和 0.4 头发。两个版本共用 0.3 脸部 |
| T | 单独开关透眉眼。V 之后按 T 最容易比较 |
| Y | 单独开关新版发丝反光，底图和边缘光保持 |
| H、I、6 | 刘海投影、眼部细节、脸部 SDF |
| 按住 L、M、K、A | 眨眼、闭眼笑、单侧闭眼、元音 A |
| 1、2、3、7、8、9、5 | 全身、人像、环境、半身、眼睛、顶光、夕阳 |
| 4、R | 关闭和恢复自定义直射光，或复位至正面。透眉需要直射分支的标记 |

## 调整顺序

1. 打开 `/Game/Hair04/MI_Silk`。先在背光和正面调整 PaintLift、ArtFill、Tips，再用 Rounding、Border、Feather 调整大块阴影。头发颜色来自 LH_Hair。龙角和发绳由 HairFlow 的 A 分区保留原来的着色路径。
2. 着色按头骨空间的椭球方向与网格法线混合。RingLevel 控制发顶亮带位置，RingWidth 控制宽度，Gloss 控制两层反光，Lines 控制细线，Rim 调节逆光边缘，Bloom 调节高光部分的自发光补偿。调整时交替看正面、侧面和后脑。
3. VeilStart 与 VeilEnd 控制发束纵向渐变起止，默认 0.36 和 0.97。根部 0，尖端 1。Veil 控制总量。打开 `/Game/Hair04/MI_BrowInk`，分别调整 Brow、Line、Iris 和 White 的强度。MaxGap 限制发束至眉眼的深度差，当前按角色的关卡尺寸设为 10.5 cm。
4. 准备新角色时，先读 [面部补件清单](Docs/FaceSpec.md) 和 [头发数据图规范](Pipeline/Flow/README.md)。烘好 HairFlow 后在 UE 里重新导入并核对线性 BC7。重新指定五官 UV、头骨、头心与尺寸。旧版 21 束前发投影白区和新版 9 束透眉白区分开绘制。更换发型后两者都要复查。

## 实现与适用边界

- [着色器](Pipeline/Silk.ush) 用每束根梢弧长和截面宽度打断发冠亮带，并随相机与太阳方位在带内移动亮片。发束整体由头部位置控制，细部保留源法线。原贴图里有固定亮斑，保留少量作固有色变化。美术新画底色时可将强高光另存一层。
- [光照分支](UE/Engine/Shaders/Private/AsterLighting.ush) 沿用 Cloth 自定义通道，强度为零。R8 = 197 代表新头发，G8 的 32–223 表示主光色阶，B8 存储允许的透显量。头发可见通道保持完整遮挡和深度写入。Shadow Pass 仍按旧分区关闭局部真实投影。
- [眉眼叠加](Pipeline/Ink.ush) 只复用 LS_Features 分区，在景深前读取当前像素的延迟材质标记和深度差。只有前发允许的位置才绘制对应的五官笔触。背景颜色没有进入混合。视角转侧后淡出，双眼闭合时撤去对应虹膜和眼白的叠加。该层是有成本的额外绘制，无整套角色复制、摄像机二次捕获或全屏后处理。
- [运行时](Aster/Source/Aster/Aster.cpp) 保留原有 CPD 16–28，新增 0–2 记录世界头心，29 控制高光关闭，30、31 记录左右眼闭合。原图集的五官范围写在着色器里。角色参考朝向是 +X，按关卡中的 1.5 倍缩放校准。新角色改 HeadSize、头心偏移、MaxGap 和方向。
- 此次验证为单个角色，尚未给各角色设置独立的 GBuffer 归属标记。两张脸紧贴时需要隔离。还需实测多人、远距 LOD、发丝物理、移动端和打包构建。原有刘海落脸影仍按静态发型烘焙。角度很斜时重叠的睫毛片可能使线条局部加深。
- [编辑器回读](Review/Stats/editor.json) 与 [静帧验证](Review/verify.json) 包含本次检查。前后对照由同一场景切换材质获取，动态天空、TSR 和 GI 的细微变化可能使画面其它位置出现少量像素差异。

## 本机性能记录

[逐帧记录](Review/Stats/hair.csv) 取自 RTX 5080，DX12、SM6、1920 × 1080、100% 屏幕比例。使用同一个 Terrace 人像机位，按 0.4 → 0.3 → 0.3 → 0.4 运行。每轮预热 120 帧后记录 240 帧。统计整个视口的 GPU 时间，包含背景与 Lumen。

| 头发 | 有效帧 | GPU 中位数 | P90 | RHI 图元数中位数 |
| --- | --- | --- | --- | --- |
| 0.3 | 480 | 4.1422 ms | 4.4894 ms | 551794 |
| 0.4 | 480 | 4.3640 ms | 4.6944 ms | 560552 |

此次整帧中位数相差约 0.22 ms。两个版本的 RHI 绘制计数中位数均为 146，图元数增加 8758。这个差值包括头发着色、五官叠加以及帧间波动。测量仅覆盖单个机位与一名角色，不能直接换算为多人预算。

## 复现与维护

- `00-Build.cmd` 同步独立着色器映射并编译项目模块。本机复用同级 UE_5.9 和 Aster59 的 BuildTools/AutoSDK。更改引擎 .ush 后运行 `07-SyncShaders.cmd` 并重启 UE。当前挂载针对开发环境，打包前需要把补丁纳入引擎源码和烹饪流程。
- `09-HairLab.cmd` 将 [HairLab.py](Pipeline/HairLab.py) 和两个材质源码写入 UE 资源。它会重建父材质、重置相关实例并修改副本内的 LH_Hair 槽。先另存调过的实例。原有贴图只在缺失时导入。重跑 FaceLab.py 后再跑 HairLab，避免回退到旧发材质。
- `03-Capture.cmd` 输出静帧到 Aster/Saved/Aster。Tools/review.py 检查 45 张静帧并保留已交付的不同版本。`08-Reel.cmd` 会更新同名视频，使用同级 Aster03/Tools/.review 内现有的 Python 环境。`05-Audit.cmd` 重新回读关卡，`04-Bench.cmd` 在同一人像机位按 0.4、0.3、0.3、0.4 交替测量。

## 画法参考

- [lilToon 的局部透发](https://lilxyzw.github.io/lilToon/ja_JP/advanced/stencil.html)、[各向异性](https://lilxyzw.github.io/lilToon/ja_JP/reflections/anisotropy.html) 与 [MatCap](https://lilxyzw.github.io/lilToon/ja_JP/reflections/matcap.html) 提供面部分区、发流和高光位置约束思路。Aster 在 UE 中独立实现。
- [《学园偶像大师》CEDEC 报道](https://news.denfaminicogamer.jp/news/240909a) 介绍用发纹理和观察角度控制透眉眼。[技术美术访谈](https://cgworld.jp/article/202410-cedec-imas.html) 介绍按明暗分别设色和发流处理。
- [HexaDrive 的 Unreal Fest 技术分享，第 17 页](https://www.docswell.com/s/EpicGamesJapan/KY83D3-TOONLOOKDEV_UFTOKYO26) 列出天使环实验。本版让整体依附头部，带内反光由光向和观察方向驱动。
