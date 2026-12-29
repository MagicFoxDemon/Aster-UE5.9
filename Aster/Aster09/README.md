# Aster 0.9　拉塞塔的彩色描边

[实机视频 · 20 秒](Review/Laseta-Ink09.mp4)　[五种模式同机位对照](Review/index.html#Portrait)　[描边制作规范](Docs/InkSpec.html)　[角色制作手册](Docs/index.html)

**Aster 从 0.9 起默认使用可变宽度彩色描边（New）。** [查看默认效果](Review/index.html#Portrait/Off/New/B)　[验收与限制](Docs/InkSpec.html#verify)

工程来自同级 Aster08 的独立副本。角色沿用原网格、15 个材质槽、126 根骨骼和 24 个形态键。运行时使用一次景深前的屏幕空间合成，读取原有角色在基础绘制时写出的线宽。没有复制模型、膨胀外壳、额外的角色 Custom Depth 绘制或新增材质槽。保留已有的刘海透眉叠加。

## 看效果

双击 `01-Play.cmd` 进入预览。用 `02-Editor.cmd` 打开 Terrace，进入 Play 后可以切换机位和检查模式。视频包含从正面转到侧面的环绕、近景闭眼笑、铠甲与裙摆、逆光下的翼膜和全身拉远。600 帧，1920 × 1080，30 fps。场景内主光、Lumen、时域抗锯齿与景深保留，未另做视频调色。

| 按键 | 实时效果 | 网页检查示例 |
| --- | --- | --- |
| B | 关闭或恢复整道描边合成 | [侧脸与下巴](Review/index.html#Profile/Off/New/detail) |
| U | 等宽黑线 | [金属线色](Review/index.html#Plate/Black/Uniform/detail) |
| C | 等宽彩线 | [发梢收笔](Review/index.html#Bangs/Uniform/New/detail) |
| D | 显示宽度遮罩，黑色禁画 | [眉眼保护](Review/index.html#Bangs/Mask/New/detail) |
| [ 和 ] | 每档改变 12.5% 宽度 | [逆光和翼骨](Review/index.html#Wing/Uniform/New) |
| 空格、左右键 | 切换预设或环绕当前目标 | [全身](Review/index.html#Hero) · [远景](Review/index.html#Far) |
| 7、8、9、G | 胸甲、前发、翼膜、全身 | [护臂和手套](Review/index.html#Hand) |
| Q、E 和上下键 | 调太阳方位与高度 | [落日](Review/index.html#Dusk) |
| 按住 M、L | 闭眼笑或闭眼 | [闭眼笑](Review/index.html#Smile) |
| X、R | 切换卷直尾、重置演示 | [卷尾](Review/index.html#Curl) |

关闭、等宽黑线、等宽彩线和线宽遮罩仅用于检查。四种模式互斥，再按同一个键回到 New。等宽模式仍保留禁画区。按 R 重置后，以 New 验收角色和后期效果。网页的白线可以拖动，点击「看细节」会以该机位的重点为中心放大。主图是 UE 原始 2560 × 1440 PNG，缩略图只用于导航。

## 改画法

全局设置在 `/Game/Ink09/MI_Ink`。默认 LinePixels 为 2.86，以 1080 高度的白色满值为基准。每个槽可改 `InkWidthMap` 与 `InkWidthScale`。先读[画线宽图](Docs/InkSpec.html#paint)。要动局部，只需改[脸发与皮肤](Pipeline/InkMaps/Portrait/README.md)或[衣装与翼尾](Pipeline/InkMaps/Costume/README.md)目录里的同名灰度 PNG，再在 UE 的 `/Game/Ink09/Widths` 中重新导入。沿用原始图集的 UV0，黑色禁画。眉眼、鼻尖、口腔和宝石保留原有细节。

[合成代码](Pipeline/Ink09.ush)　[材质构建](Pipeline/InkLab.py)　[场景驱动](Aster/Source/Aster/Aster.cpp)　[编辑器回读](Review/Stats/editor.json)　[截图验证](Review/verify.json)

## 本机实测

Windows，RTX 5080，1920 × 1080，DX12、SM6、经典延迟渲染、Lumen、VSM 与 TSR。每个机位按开、关、关、开测试四轮。每轮先预热 120 帧，再取 240 帧。Old 对应关闭，New 对应开启。

| 机位 | 关闭时整帧 GPU 中位时间 | 开启时整帧 GPU 中位时间 | P95 关闭 → 开启 | RHI 绘制次数中位数 |
| --- | ---: | ---: | ---: | ---: |
| [全身](Review/Stats/Hero.json) | 4.6119 ms | 4.6274 ms | 4.9265 → 4.9325 ms | 150 → 151 |
| [面部近景](Review/Stats/Portrait.json) | 4.5304 ms | 4.5818 ms | 4.8137 → 4.8947 ms | 145 → 146 |

两组都读线宽图并使用相同的引擎修改，差值覆盖合成开关，包含整帧波动。无法据此分离基础绘制的贴图采样成本。15 张 G8 无 mip 控制图合计约 24.6 MiB，实际分配以运行时为准。极细发丝、掠射角、远景与等深面可能出现局部断线或轻微闪烁。当前搜索限制为 4 个内部渲染像素。多人、移动端、其他渲染路径和正式包尚未验证。

## 维护

- UE 5.9.0 项目内开发镜像，分支 `aster/0.9-ink`，提交 `965abb679`。[增量补丁](Patches/0001-Aster-0.9-route-painted-line-widths-in-the-classic-G.patch) 基于 0.8 的 `a227cc493`。未改启动器安装的引擎源文件。正式打包前需合入引擎并验证烹饪。迁移时保留 0.8 的材质标识和 0.9 的线宽编码。
- `00-Build.cmd` 使用同级 UE_5.9 与 Aster59/BuildTools/AutoSDK。`07-SyncShaders.cmd` 检查版本并同步独立镜像。重建各部位后最后执行 `16-InkLab.cmd`。只改合成时使用 `16-InkLab.cmd -InkPostOnly`。先备份手调资产。
- `05-Audit.cmd` 回读绑定，`03-Capture.cmd` 重采静帧，随后用带 NumPy 和 Pillow 的 Python 执行 `Tools/review.py`。已有不同内容的原图不会自动替换。导航缩略图与录像使用同级 Aster03/Tools/.review 的 Python 运行 `Tools/thumbs.py` 与 `08-Reel.cmd` 中的编码脚本。
- `04-Bench.cmd` 与 `04-Bench.cmd -InkClose` 分别测试全身与面部。每次完成后立即用 `Tools/benchmark.py` 或 `Tools/benchmark.py close` 保存对应数据。
