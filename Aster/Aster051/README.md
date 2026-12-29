# Aster 0.5.1　拉塞塔的自身 AO

[五种方案对照](Review/index.html)　[动态对照](Review/guide.html)　[辫子细节](Review/index.html#Petal/Off/Mix/detail)　[龙角投影](Review/index.html#Horn/Shape/Mix/detail)

本机开发工程，UE 5.9.0、Windows DX12、SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。0.5 保持独立。0.5.1 只更换 LH_Hair、LS_Face、LS_Skin 三个材质槽。虹膜、眉眼透显、口腔、鼻尖、服装、翅膀与尾部沿用之前的材质。双角和发绳共用头发图集，但 AO 岛保持白色。

## 使用

双击 `01-Play.cmd` 启动，`02-Editor.cmd` 打开编辑器。Play 默认综合版。B 在当前方案与关闭自身 AO 之间切换，O 轮换五种方案。空格切换镜头，左右键环绕，Q / E 旋转太阳，上下键改变太阳高度。J 检查真实投影，R 复位。额外机位可按 G 看全身、7 看肩颈、8 看脸颈、9 看顶光。

| 按键 | 方案 | 适合观察的细节 |
| --- | --- | --- |
| F5 | 关闭自身 AO | 复用 0.5 的明暗与反光参数，仍有实时阴影、Lumen 和原始发色。AO 采样路径保留，用于比较画面 |
| F6 | 乘法限深 | 发束夹缝在亮部更容易看清。按用户要求始终启用限深保护 |
| F7 | 明暗分界 | 发束交界和皮肤凹面更早转入同一种阴影色，检查侧光下的边界移动 |
| F8 | 环境与高光 | 原来的主光分界保持，材质 AO 进入间接光，内层发束与皮肤亮点减弱 |
| F9 | 综合，当前默认 | 分界偏移与环境、高光分别减量。没有叠加 F6 的乘法遮罩 |

两张图可任选左右方案、拖动白线、放大和平移。12 个机位与光向各 5 张，加上 4 张只关真实投影的综合版，合计 64 张 2560 × 1440 的 UE PNG。视频是关闭 AO 和综合版各 360 帧，均为 1080p 30 fps。0–4 秒环绕，4–8 秒定机位扫光，8–12 秒从后发绕回逆光下的脸。两次采集的天空、间接光与时间抗锯齿历史存在细微变化。

## 烘焙与调节

| 贴图 | 参与几何 | 采样与使用 |
| --- | --- | --- |
| [HairAO.png](Pipeline/AO/Hair/HairAO.png) | 83 束头发及发帽 | 9 mm，每有效纹素 256 个半球方向。角、发绳、脸、衣甲不参与 |
| [FaceAO.png](Pipeline/AO/Skin/FaceAO.png) | 头部外皮 | 19 mm，细分后每个采样点 768 条射线，排除头发与独立五官 |
| [BodyAO.png](Pipeline/AO/Skin/BodyAO.png) | 身体皮肤 | 34 mm，与颈部连续过渡，排除衣装和活动肢体间远程互遮 |

三张图都使用 UV0、2048²、线性单通道、白色表示无遮挡。详见[头发烘焙说明](Pipeline/AO/Hair/README.md)与[皮肤烘焙说明](Pipeline/AO/Skin/README.md)。距离使用 Blender 原始模型尺寸。颈缝 62 个共享点平均相差 0.52 个灰度级。自身 AO 固定在原来的网格 UV 上，编发大幅分开、关节深弯和极端表情可能留下静止姿势的局部暗印。发型或 UV 大改后要重烘。本次验证为单角色站姿、表情与光向变化，未覆盖物理摆动、多人、移动端和打包。

在 `/Game/AO051` 调节 MI_AO_Silk、MI_AO_Petal 与 MI_AO_BlossomSkin。SelfAO 对应各自图集。下表的控制项均有 AO_ 前缀。Strength 作用在 1−AO，原图分布不同，不能只看倍率高低。

| 材质 | Strength | Indirect | Threshold | Glint | Limit | MixBand | MixFill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 头发 | 1 | 0.62 | 0.39 | 0.95 | 0.62 | 0.77 | 0.72 |
| 脸部 | 1.8 | 0.23 | 0.022 | 0.40 | 0.275 | 0.50 | 0.59 |
| 身体 | 3.2 | 0.46 | 0.15 | 0.75 | 0.46 | 0.72 | 0.72 |

Threshold 调整交界，脸部按角度阈值处理，头发和身体依据法线与光向。Indirect、Glint 分别控制间接光遮蔽和高光抑制。Limit 只用于乘法限深。MixBand、MixFill 是综合方案中的相对强度。Custom Primitive Data 使用 CPD 5，0/1/2/3/4 分别对应综合、环境与高光、分界、乘法限深、关闭。该索引不与原有头骨、口型和眉眼通道重合。

## 避免重复压暗

继承[主光阴影规范](Docs/ShadowStandard.md)。所有方案都先合并形体、贴图影与实际投影。F6 的传统乘法候选加入最深单层限制。令 L 为原受光量，V 为 AO 修正后的可见度。

```hlsl
float protectedLight = max(L * V, min(L, V));
// Equivalent over [0,1]:
float light = min(L, V);
```

例如 0.5 与 0.5 重叠时保持 0.5，原始乘法会得到 0.25。程序直接使用等价简式。分界方案只移动明暗门槛，再与真实投影取较小值。综合方案保持相同的暗部终点，不对底色、ArtFill 或最终画面再乘一次 AO。环境光和高光有各自的响应，因此不同模式下间接光仍会发生变化。

[检查记录](Review/verify.json) 保存 64 张图的 SHA-256、与基准图的像素差异和 65,536 对受光值检查。Horn 固定相机下对比 Mix 与 Shape，每处取 11 × 11 像素。四处背光发束的 RGB 平均绝对差各为 0.36、0.57、0.36、0.38，邻接受光区为 22.04，量程 0–255。数据说明所选暗面没有出现第二层投影。 [场景回读](Review/Stats/editor.json) 校验贴图插槽及其余 12 个材质槽。

## 开发与复现

- 入口为 [AOLab.py](Pipeline/AOLab.py)、[AO 控制](Pipeline/AO/Occlusion.ush)、[头发](Pipeline/AO/SilkAO.ush)、[面部](Pipeline/AO/PetalAO.ush)、[引擎着色器](UE/Engine/Shaders/Private/AsterLighting.ush) 与 [运行时代码](Aster/Source/Aster/Aster.cpp)。F6 身体通道 210 在比较时将 B8 临时分成 5 位 AO 和 3 位光泽，其他方案保留原有身体 209 通道和 8 位光泽。
- `12-AOLab.cmd` 更新 AO 父材质和实例，并重设三个槽。重建会清除手调覆盖，修改前请另存实例。同名贴图只在缺失时导入，重烘后需重导入现有资源。
- `00-Build.cmd` 编译模块，`07-SyncShaders.cmd` 同步独立的项目着色器。依赖同级 UE_5.9 与 Aster59/BuildTools/AutoSDK。引擎补丁基于本地 0.5 分支。打包时需要把补丁纳入源码构建。
- `03-Capture.cmd` 拍摄静帧。Tools/review.py 校验并发布静帧，保护已经存在且内容不同的图片。`05-Audit.cmd` 回读，使用 Logs/before-ao.json 为 0.5 槽位基线。`08-Reel.cmd` 重录综合视频并更新同名 MP4，复用 Aster03/Tools/.review 的 Python 环境。无 AO 原片已另存保留。
