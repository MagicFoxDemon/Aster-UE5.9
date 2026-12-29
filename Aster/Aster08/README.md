# Aster 0.8　拉塞塔的龙尾

[20 秒实机视频](Review/Laseta-Tail08.mp4)　[16 组同机位对照](Review/index.html#Curl)　[尾刃透光实验](Review/light.html)　[龙尾制作规范](Docs/TailSpec.html)　[全套制作手册](Docs/index.html)

本地 UE 5.9.0 工程，基于 Aster 0.7 独立制作。只替换 LD_Scales、LD_Ridge 和 LD_Gold。保留原有直尾绑定、头发和角的共用材质、翼膜透光、服装、面部、皮肤、主光单层阴影与综合自身 AO。

## 先看运动，再看材质

双击 `01-Play.cmd` 实时查看。也可以用 `02-Editor.cmd` 打开 Terrace 后 Play。编辑器静态视口保留直尾，进入演示后才应用卷尾姿态。

| 视频时间 | 观察重点 | 静帧对照 |
| --- | --- | --- |
| 0–4 秒 | 高光从一片鳞移到另一片，腹甲反光更宽更轻 | [鳞面起伏](Review/index.html#Scales/Flat/New/detail) |
| 4–8 秒 | 固定相机，太阳从前侧扫到尾刃背后 | [顺光宝石和镶座](Review/index.html#Blade/Old/New/detail) · [逆光尾刃](Review/index.html#Sunset/Off/New) |
| 8–12 秒 | 原动作由直尾过渡到卷尾，尾刃和背棘随骨链转向 | [半卷](Review/index.html#Bend) |
| 12–16 秒 | 卷尾环绕，检查鳞片、淡金腹甲与背棘的交界 | [背面近景](Review/index.html#Curl) · [另一侧](Review/index.html#Arc) |
| 16–20 秒 | 回到全身，观察尾巴与头发、翼膜和服装的色彩关系 | [全身卷尾](Review/index.html#Hero) · [直尾](Review/index.html#Full) |

网页可拖动白线，切换全幅、局部和开关检查。视频为 UE 离屏输出的 1920 × 1080、30 fps 画面，没有后期调色。静帧保留 2560 × 1440 的原始 PNG。

| 实时按键 | 用途 |
| --- | --- |
| X | 从当前弯曲度转到卷尾或直尾。建议先按 G 看完整动作，固定近景中尾巴可能离开镜头 |
| 空格、左右方向键 | 轮换预设，或绕当前取景点旋转。切换预设应用相应的尾部姿态 |
| V、7、8、9、G | 卷尾背面、尾刃、鳞片、逆光尾刃、全身直尾 |
| B、U、C、D | 分别切换原版、去鳞面起伏和逐片差异、关闭透光、关闭尾部局部 AO。四种检查模式互斥 |
| Q、E 和上下键 | 转动太阳和调节高度 |
| F5、F9、J、R | 关闭自身 AO、恢复综合 AO、忽略主光投影、重置演示 |

## 制作要点

翼膜表现大片柔和透光，龙角表现厚根和薄尖的角质。尾巴需要在弯曲时保持鳞片的位置与反光一致。沿用原 PSD 分界，在 UV0 上生成 374 个鳞格和 21 段腹甲的起伏与粗糙度变化，随蒙皮切线旋转，距离变远时淡出细节。背棘和尾刃的薄处按厚度、弧长、光向和遮挡透出暖色。镶座和尾环取黄铜反射，宝石取红色内亮和窄高光。三种材质都不透明，保留原网格与投影轮廓。

[尾身数据](Pipeline/TailMaps/Scales/README.md)　[短距 AO、厚度和分区](Pipeline/TailMaps/Geometry/README.md)　[12 节尾骨姿态](Pipeline/TailPose/README.md)　[预览驱动](Aster/Source/Aster/Aster.cpp)　[材质图生成脚本](Pipeline/TailLab.py)

卷尾预览读取原 Blender 的 Laseta_TailCurl 动作，逐节混合相对旋转。主工程的参考姿势没有改变。预览驱动从参考姿势求值，接入游戏时应只在现有动画蓝图的尾骨分支应用这组局部旋转。未加入动力学、碰撞或额外的蒙皮网格。

## 光照验证

[透光实验 01](Review/light.html#1) 在 9° 太阳高度下，尾刃取样区关闭透光、默认、忽略投影三种状态的平均 RGB 分别约为 (207,94,14)、(255,176,0)、(255,176,0)。[实验 02](Review/light.html#2) 升到 20° 后光线受挡，默认值为 (223,129,34)，接近关闭透光时的 (222,132,39)。忽略投影时仍有 (255,203,7)。[全部取样值与原图校验值](Review/Light/readings.json)

只在 DX12、SM6、经典延迟渲染、单主方向光、Lumen 与虚拟阴影贴图下验证。尾刃的透光使用厚度近似与虚拟阴影接收点偏移，针对当前关卡 1.5 倍模型调校。接触物极近时可能漏光。换角色、缩放或剧烈运动后应重新检查。点光和聚光灯继续沿用原路径。

## 性能记录

[本机逐帧记录](Review/Stats/tail.csv)　[汇总数据](Review/Stats/benchmark.json)　[测量脚本](Tools/benchmark.py)

本机 RTX 5080、1920 × 1080。Hero 全身卷尾机位，按新版、旧版、旧版、新版顺序各运行一轮，每轮先预热 120 帧再记录 240 帧。

| 尾部材质 | 记录帧数 | 整帧 GPU 中位时间 | P95 | RHI 绘制次数中位数 |
| --- | ---: | ---: | ---: | ---: |
| 0.7 | 480 | 4.6042 ms | 4.8812 ms | 150 |
| 0.8 | 480 | 4.6078 ms | 4.9792 ms | 150 |

两组整帧时间中位数相差约 0.004 ms，比轮次间波动小。两种模式都运行 0.8 着色器分支和同一套骨骼驱动。数据包含整个场景，无法拆出引擎着色器改动的固定成本，也不能据此推算多人性能。

## 工程与复现

- [编辑器回读](Review/Stats/editor.json) 核对了 1 个骨骼网格、126 根骨骼、15 个材质槽、24 个形态键和 3 个新实例。只新增 4 张线性数据图。
- UE 本地分支 `aster/0.8-tail`，提交 `a227cc493`。[增量补丁](Patches/0001-Aster-0.8-shade-skinned-scales-scutes-amber-spines-a.patch) 基于 0.7 的 `b916c756c`。仅开发期用工程内 ShaderMirror 挂载。正式打包前仍需合入引擎并进行烹饪验证。
- `00-Build.cmd` 用同级 UE_5.9 和 Aster59/BuildTools/AutoSDK 编译模块。`07-SyncShaders.cmd` 更新本地镜像。重建尾部材质前先另存手调副本，`15-TailLab.cmd` 会重建三个父材质、清空对应实例覆盖并写回槽位。已存在的数据图需要单独重新导入。
- `05-Audit.cmd` 对比 Logs/before08.json。`03-Capture.cmd` 重新采集正式机位，再用带 NumPy 与 Pillow 的 Python 运行 [Tools/review.py](Tools/review.py) 校验和发布，仅在目标图片不存在时复制。若更换机位，先另存旧图。[原图及姿态验证](Review/verify.json)
- `08-Reel.cmd` 使用同级 Aster03/Tools/.review 录制并更新同名视频。`04-Bench.cmd` 生成 timing.csv，可用 [Tools/benchmark.py](Tools/benchmark.py) 汇总。透光实验另存于 Review/Light，来自单独的 12 角度测试，常规采集不会覆盖。
