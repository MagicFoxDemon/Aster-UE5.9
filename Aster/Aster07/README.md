# Aster 0.7　赤金龙角与薄翼透光

[16 秒实机视频](Review/Laseta-Drake07.mp4)　[14 个机位与光向](Review/index.html)　[翼膜均匀与分区透光](Review/index.html#Sail/Even/New)　[角尖开关](Review/index.html#Prong/Off/New/detail)　[外物挡光实验](Review/index.html#Sail/Block/BlockFree)　[制作手册](Docs/index.html)

这是由 0.6 独立派生的本地 Windows UE 5.9.0 开发工程。保留 0.6 的服装和配饰、身体和脸部、综合自身 AO、主光单层阴影、眉眼透显与 Lumen 环境光。龙尾和尾刃未改。0.6 的文档已在原目录更新，旧页另存于同级 Docs-before-07。

## 查看

双击 `01-Play.cmd` 实时运行或用 `02-Editor.cmd` 打开 Terrace 关卡并 Play。网页能任选两种画法，点看细节放大三倍，再拖动平移。视频四段各四秒，依次为双翼逆光环绕、固定近景下太阳由顺光扫到背面、双角近景环绕和夕阳下的全身拉近。角色用现有站姿和面部形态键。

| 键 | 用途 |
| --- | --- |
| B | 切换 0.6 与 0.7 龙翼、龙角。衣装保持 0.6 |
| U / C | 分别查看关闭透射、均匀透光。再按一次回到默认分区透光 |
| X / D | 分别检查透射忽略遮挡、关闭细纹。X 只用于诊断 |
| V / 7 / 8 / 9 / G | 单翼、角尖、双角、翼背、全身 |
| 空格 / 左右键 | 轮换 14 个预设，或环绕角色 |
| Q、E / 上下键 | 调整太阳方位和高度 |
| F5 / F9 / J | 关闭 AO、恢复综合 AO、检查实时投影贡献 |
| R | 恢复双翼逆光机位和默认效果 |

## 美术接入

| 部位 | 0.7 实例 | 参数与贴图 |
| --- | --- | --- |
| 翼膜、骨、掌爪 | /Game/Drake07/MI_SunsetWing | [WingField.png](Pipeline/DrakeMaps/Wing/WingField.png) · [生成与烘焙说明](Pipeline/DrakeMaps/Wing/README.md) |
| 头发、角、发绳 | /Game/Drake07/MI_EmberHorn | [HornField.png](Pipeline/DrakeMaps/Horn/HornField.png) · [生成与烘焙说明](Pipeline/DrakeMaps/Horn/README.md) |

两张图使用 UV0、2048² 线性 RGBA、BC7、Clamp、保留 mip 和 Alpha。R 记录 8 mm 内的自身可见度，A 是材质分区。A 不接不透明度。角通过 A、原有发流图和两个 UV 边界一起识别，保留头发原有材质代码。当前角色 UV 与几何尺度是专用值，更换模型要重烘并校准采样距离。

- **翼膜。** 每侧四片封闭薄壳，正反面独立展开。G × 3 为原模型沿 Y 轴成对顶点的毫米间距，约 1.22–2.16。B 储存到翼指和前缘梁的距离控制。Density 控制厚度衰减，Transmission 控制透射增益，Veins 和 VeinTransmission 分别调整反射与透射侧的细纹，WingFill 只做少量固有色补偿。红色翼骨和深色翼爪不透射。降低正面亮斑时先调光泽和底色，勿用透明度控制透光。
- **龙角。** G × 45 为原模型截面直径毫米数，最大约 42.87。B 表示弯曲中心线从角根 0 到尖端 1 的累积弧长比例。八圈生长节与细纹顺着轴线绘制。TipGain 控制角尖透光，HornGrain 控制纹理，HornFill 调整暗面。根部默认关闭透射。
- **自身 AO。** 综合模式保留原有脸发和身体的独立遮蔽。龙翼与龙角只烘本部件近距离自身可见度，控制间接光和微表面粗糙度；翼骨和爪的 AO 同时轻推主光分界并限制缝内高光。没有把太阳投影画到贴图上。CPD 7 保留给龙翼和角的实时对照，默认 0。CPD 5 仍负责 AO。

## 实现与边界

[主光响应](UE/Engine/Shaders/Private/AsterLighting.ush) 以 238 标识正常分区，239 仅用于检查透射忽略遮挡。形体受光量与物体可见度取小值，再映射到暗面、亮部与光泽。单独的透射项使用背光方向、观察方向、材料厚度和光源可见度，随主光的强度及颜色一起变化。它模拟薄层与角质的透光，没有开启屏幕空间皮肤扩散、透明混合或背景折射。没有增加另一份角色、第二台场景捕获相机或全屏后期。

[阴影页标记](UE/Engine/Shaders/Private/VirtualShadowMaps/VirtualShadowMapPageMarking.usf) 与 [虚拟阴影投影](UE/Engine/Shaders/Private/VirtualShadowMaps/VirtualShadowMapProjection.usf) 让指定的背光像素能从靠光侧查询外物可见度。只移动采样起点，网格、主视图深度与写入阴影的轮廓均保持原位。翼膜依据入射角近似穿壳距离，沿光线最多前移 1.42 cm。角尖按直径加保守补偿，最多前移 4.8 cm。这是按关卡中 1.5 倍缩放标定的近似，极近的遮挡物可能被偏移越过；强掠角、极端折翼及不同尺度应重新测试。

[外物挡光实验](Review/index.html#Sail/Block/BlockFree) 在采集的最后两张放置同一个隐藏几何体，保留其真实投影。左图读取遮挡，右图的透射忽略遮挡。测试物体仅在采集运行时生成，未保存到关卡。以原图左上角为原点，在 (1520,762) 附近 13 × 13 区域，无挡光平均 RGB 约为 (252,192,87)，挡光后约为 (218,147,80)，接近关闭透射的 (217,146,80)。同高度未遮挡的 (1600,762) 处仍约为 (247,183,109)。[静帧验证数据](Review/verify.json)

此版只在 DX12、SM6、经典延迟渲染、单主方向光、Lumen 与 VSM 下验证。点光和聚光灯沿用原路径。当前检查站姿、表情、镜头和光照变化。未覆盖剧烈拍翼、多人、远距 LOD、移动端或正式包。

## 性能记录

[编辑器回读](Review/Stats/editor.json) 已核对本版只替换两个材质槽，仍为 1 个骨骼网格、126 根骨骼、15 个槽与 24 个形态键。[本机逐帧记录](Review/Stats/drake.csv) 在 RTX 5080、1920 × 1080、双翼逆光机位，以新版、旧版、旧版、新版顺序各运行一轮，每轮预热 120 帧并记录 240 帧。

| 同一工程中的翼角材质 | 帧数 | 整帧 GPU 中位时间 | P90 | RHI 绘制计数中位数 |
| --- | ---: | ---: | ---: | ---: |
| 0.6 | 480 | 4.1294 ms | 4.3850 ms | 146 |
| 0.7 | 480 | 4.1976 ms | 4.4164 ms | 146 |

整帧中位时间增加约 0.068 ms。两种材质共用 0.7 的引擎程序，测试包含 Lumen、背景和整名角色，不能单独量出 VSM 着色器改动的固定开销，也不能按角色数量线性推算。

## 工程维护

- [材质构建](Pipeline/DrakeLab.py)、[翼膜与骨爪](Pipeline/DrakeMaps/Wing.ush)、[角质细纹](Pipeline/DrakeMaps/Horn.ush)、[场景驱动](Aster/Source/Aster/Aster.cpp)。
- `14-DrakeLab.cmd` 更新两套父材质、重置两个实例并写回 LH_Hair 与 LD_Wings。先另存手调副本。数据图只在缺失时自动导入，若重烘，请重新导入同名贴图。若重建了 0.5.1 头发材质，最后重跑 DrakeLab。
- `00-Build.cmd` 编译项目模块，`07-SyncShaders.cmd` 同步独立的 ShaderMirror 并校验 UE 5.9 原始文件。依赖同级 UE_5.9 和 Aster59/BuildTools/AutoSDK。引擎增量补丁基于本地 0.6 的 4a8b935bb。正式包需合入引擎并走烹饪流程。
- `03-Capture.cmd` 重新拍摄到 Aster/Saved/Aster，Tools/review.py 检查并保留不同内容的已有图片。`08-Reel.cmd` 使用同级 Aster03/Tools/.review 环境录制、编码并更新同名视频。`05-Audit.cmd` 依据 Logs/before07.json 检查槽位等数据，`04-Bench.cmd` 生成 Aster/Saved/Aster/timing.csv。
