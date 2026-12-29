# Aster 0.5　拉塞塔 · 日光下的肤色

[12 秒实机视频](Review/Laseta-Skin05.mp4)　[新旧皮肤](Review/index.html#Upper/1)　[只看衣物投影的变化](Review/index.html#Shoulder/2)　[同机位扫光](Review/index.html#LightL)

[身体皮肤规范](Docs/BodySpec.html)　[角色主光阴影规范](Docs/ShadowStandard.html)　[脸部资产规范](Docs/FaceSpec.html)

身体只更换 LS_Skin 一个槽。0.4.1 的合并阴影作为默认规则，直接受光量取形体受光与投影可见度中的较小值。身体通过每帧的蒙皮法线与光向计算明暗，不采样 SDF、原有涂色暗带或固定投影。保留原来的脸部 SDF、前发控影、眉眼透显与衣甲。对比时两版都使用合并阴影。

## 使用

双击 `01-Play.cmd` 进入实时预览，`02-Editor.cmd` 进入编辑器。在 Terrace 关卡中 Play 以开启实时控制。预览默认显示新皮肤。材质实例位于 `/Game/Skin05/MI_BlossomSkin`。

| 控制 | 功能 |
| --- | --- |
| B | 同机位更换 0.4.1 / 0.5 皮肤 |
| N | 开关皮肤的关节血色、短笔触和额外亮点。保留基本肤色、身体标记和受光 |
| J | 暂时忽略真实投影，用于检查 Aster 材质与形体阴影的交界 |
| Q、E 和上下方向键 | 调整太阳方位与高度 |
| 左右方向键、空格 | 环绕人物、依次切换 24 个预设 |
| V、G、7、8、9 | 肩部、全身、下半身、颈部、顶光 |
| H、T、Y、I | 刘海阴影、眉眼透显、发丝高光、眼睛细节 |
| 按住 L、K、M、A | 眨眼、单眼闭合、闭眼笑、元音 A |
| R | 复位到晨光，恢复 0.5 与默认合并阴影 |

## 验证

视频前 4 秒为晨光环绕，4–8 秒固定相机和曝光，主光方位从 271° 变到 51°，最后 4 秒在夕阳下拉近镜头。模型保持原来的穿甲站姿，配合表情形态键。全部静帧来自 UE，未额外补绘。对比页收录 24 个机位或光向的 48 张新旧对照，另有 8 组投影与血色开关各 1 张，共 64 张。

- [场景回读](Review/Stats/editor.json) 核验实际材质、纹理依赖、角色数量和 Lumen、VSM 设置。
- [画面检查](Review/verify.json) 记录每个 PNG 的 SHA-256 和同机位差异。两张单独拍摄的图可能因 TSR、云层与间接光产生微小差别。
- [性能测试记录](Review/Stats/skin.csv) 在同一 1080p 侧光机位用新版、旧版、旧版、新版顺序测试。每轮先预热 120 帧，再记录 240 帧，统计的是整个视口的 GPU 时间。
- 已检查单角色站姿、光照、角度和表情。换装、关节大幅弯折、远距 LOD、多人和打包平台需要单独测试。拉塞塔的血色定位采用当前 UV，换模型请重新定位。

本次 RTX 5080 实测如下。两个版本中位数相差约 0.025 ms，和轮次间的波动接近，不据此推断性能提升。

| 皮肤 | 有效帧 | GPU 中位耗时 | GPU P90 | RHI 绘制计数中位数 |
| --- | --- | --- | --- | --- |
| 0.4.1 | 480 | 4.0743 ms | 4.5686 ms | 146 |
| 0.5 | 480 | 4.0495 ms | 4.6130 ms | 146 |

运行记录中，同机并发离屏进程的可选 MCP 监听器报告本地 8000 端口被占用。此次使用命令行、编辑器 Python 和实机截图接口，视频编码、场景回读及对照验证均正常完成。

## 工程与复现

引擎着色器来自 UE 5.9.0，采用 Windows DX12、SM6 和经典延迟渲染。引擎改动在 [AsterLighting.ush](UE/Engine/Shaders/Private/AsterLighting.ush)，角色代码在 [Aster.cpp](Aster/Source/Aster/Aster.cpp)。开发工程挂载独立 ShaderMirror。保留 0.4.1、Epic 安装和原始资产。打包时应将对应引擎补丁纳入目标引擎与烹饪流程。

- `00-Build.cmd` 编译项目模块，`07-SyncShaders.cmd` 同步本地引擎着色器。使用同级 UE_5.9 与 Aster59/BuildTools/AutoSDK。
- `11-SkinLab.cmd` 从 [SkinLab.py](Pipeline/SkinLab.py) 和 [BlossomSkin.ush](Pipeline/BlossomSkin.ush) 重建身体材质。此操作更新父材质、清除该实例手调覆盖并写回 LS_Skin 槽。请先另存手调副本。日常调色直接改实例即可。
- `03-Capture.cmd` 重新拍摄到 Aster/Saved/Aster。Tools/review.py 校验采集记录，并保护已有不同内容的 Review 文件。`08-Reel.cmd` 复用 Aster03/Tools/.review 的 Python 环境并覆盖同名视频。`05-Audit.cmd` 回读工程，`04-Bench.cmd` 保存新的 Aster/Saved/Aster/timing.csv。
