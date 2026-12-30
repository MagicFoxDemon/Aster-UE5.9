# Aster Motion · 拉塞塔五场受光基准

本页保留启用 Balance 前的实机基准。[当前版本前后对照](../MotionLight/README.md) · [默认回归规范](../../Docs/Motion.md)

[两排宽景视频](Atlas.mp4) · [五列近景](Five.mp4) · [关键帧矩阵](Keyframes.jpg) · [观察记录](Observations.md) · [动作与采集说明](../../Pipeline/Motion/README.md)

![五场光照下的挥手和小跑](Motion.jpg)

使用 UE 5.9 的拉塞塔重绘皮肤、珍珠头发和同一套 80 骨轨道，在五个环境中各录制 22 秒。八段动作从站立、转头开始，经挥手、伸展、交臂、侧弯和下蹲，进入有实际位移的行走、小跑、急停和回头。以下原画幅视频均为 1920 × 1080、30 fps、无声。

| 视频 | 推荐位置 |
|---|---|
| [正午](Noon.mp4) | 第 179 帧，上举时的肩根、腰腹和脚底 |
| [树影](Canopy.mp4) | 第 525 至 642 帧，入荫、出荫和急停 |
| [夕阳](Sunset.mp4) | 第 289 帧，手套、护臂与胸甲的重叠 |
| [暖灯](Warm.mp4) | 第 108 和 367 帧，挥手和侧弯时的皮肤明暗 |
| [双色霓虹](Neon.mp4) | 第 310 至 367 帧，脸、颈和身体的冷暖关系 |

下载整个目录后，用浏览器打开 [index.html](index.html) 同步播放或逐帧切换。GitHub 文件页可以直接查看上方关键帧。原始截图选帧放在 [Stills](Stills/)，测光和轨道数据放在 [Tracks](Tracks/)，可从 [tones.html](tones.html) 对照材质颜色。

[Blender 5.2 可编辑副本](../../Pipeline/Motion/Laseta-Motion.blend) 含骨骼、表情和跟随镜头，内嵌 15 张贴图。动作时间线从第 1 帧开始，UE 录像从第 0 帧开始。发辫、翅膀与尾巴的摆动已烘焙。Aster 光照效果以 UE 实拍为准。
