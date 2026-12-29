# Aster Nocturne · 拉塞塔

[12 秒动态对照](Crossing.mp4) · [离线相册](index.html) · [技术规范](../../Docs/Nocturne.md) · [项目入口](../../README.md)

两版都使用 Chroma、Silk 珍珠、Aster Eye、Lumen 和虚拟阴影贴图。左边关闭 Nocturne，右边开启夜间着色及按角色测光。对应镜头的姿势、主光、相机与曝光设置保持一致。图片和视频来自 UE 5.9.0 的游戏视图，保留引擎内的色彩处理。

| 珍珠原版 | Nocturne · 自动适配 |
| --- | --- |
| [![霓虹原版](Before/Neon.png)](Before/Neon.png) | [![霓虹自动适配](After/Neon.png)](After/Neon.png) |
| [![夜灯原版](Before/NightWide.png)](Before/NightWide.png) | [![夜灯自动适配](After/NightWide.png)](After/NightWide.png) |

## 正午进出书屋

[打开视频](Crossing.mp4) 查看两条同步轨迹。每条轨迹由 288 张 1600 × 900 实机帧组成，按 24 fps 并排编码。镜头跟随角色平移，转头和眨眼由骨骼与形态键驱动。字幕和权重曲线放在画面外。整段保持正午，书屋在移动开始前已搭建，阅读灯采用相同的开关曲线。

- **0–3 秒**　观察屋檐形成的投影。正常日光下补偿为零，进入阴影后逐渐增加。
- **5–7 秒**　拉塞塔停在书架前。阅读灯亮起时，补偿由约 79% 降至约 5%。灯光转暗后，补偿重新上升。
- **9–12 秒**　镜头回到室外。补偿渐退至零，保留真实的阳光和投影交界。

权重下限由昼夜系统给出。室内测光来自可见皮肤的曝光还原 HDR 与头肩附近的遮挡、天光和灯光估计。分镜时间和位置只负责相机、角色与灯光运动。

## 12 组原图

每张 PNG 为 2560 × 1440。浏览器离线查看时，保留本目录的文件结构，打开 `index.html`。按 1、2 看单版，3 拖动分界，4 并排，左右方向键换镜头。

| 机位 | 原版 | 自动适配 | 观察重点 |
| --- | --- | --- | --- |
| 霓虹近景 | [原图](Before/Neon.png) | [原图](After/Neon.png) | 眼下、发顶和肩膀的蓝红过渡 |
| 霓虹全景 | [原图](Before/NeonWide.png) | [原图](After/NeonWide.png) | 皮肤、袖口和裙褶的暗色层次 |
| 海边夜灯 | [原图](Before/Night.png) | [原图](After/Night.png) | 暖色肤色和冷色发丝的分离 |
| 夜灯全景 | [原图](Before/NightWide.png) | [原图](After/NightWide.png) | 服装、翼膜和金属的受光区别 |
| 拂晓 | [原图](Before/Dawn.png) | [原图](After/Dawn.png) | 逆光中发梢和下颌的层次 |
| 落日 | [原图](Before/Sunset.png) | [原图](After/Sunset.png) | 保留夕照的暖色 |
| 窗边 | [原图](Before/Window.png) | [原图](After/Window.png) | 冷暖两种光源下的日间基线 |
| 屋檐 | [原图](Before/Eaves.png) | [原图](After/Eaves.png) | 真实投影与脸部明暗交界 |
| 正午 | [原图](Before/Noon.png) | [原图](After/Noon.png) | 光照充足时关闭额外补偿 |
| 暗室 | [原图](Before/Black.png) | [原图](After/Black.png) | RGB 峰值为零 |
| 手电近景 | [原图](Before/Torch.png) | [原图](After/Torch.png) | 局部强光下的亮面过渡 |
| 手电全景 | [原图](Before/TorchWide.png) | [原图](After/TorchWide.png) | 聚光范围和暗背景 |

正午、屋檐、窗边三组实拍权重均为零，8 位 RGB 平均绝对差低于一个色阶。独立录制时允许少量时域采样差异。密闭暗室在开启和关闭时的 RGB 峰值均为零。

[静帧校验](capture.json) 保存原图的 SHA-256 与差异统计。[动态校验](motion.json) 包含逐帧权重、阅读灯强度及视频回读结果。原始逐帧 PNG 和引擎日志在本地复拍时生成。

使用 `34-NocturneStudy.cmd` 和 `35-NocturneMotion.cmd` 复拍。运行 `37-NocturneAudit.cmd` 复核材质、地图与画面，或追加 `--review-only` 仅检查现有文件。复拍和视频核验使用 Python 3.10+、NumPy、Pillow 和 imageio-ffmpeg，视频标注使用 Windows 的微软雅黑与 Segoe UI。
