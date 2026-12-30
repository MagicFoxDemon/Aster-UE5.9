# Lantern　局部光实拍

本页记录 Lantern 单独接入时的效果。当前默认版本额外启用 [Azure 夜景肤色](../Azure/README.md)。47 和 49 号脚本固定关闭 Azure，便于复现本页对照。

[滑动对照](index.html) · [暖灯近景](Warm.jpg) · [复杂灯光](Lighting.jpg) · [三版比较](Three.jpg) · [日照复测](Daylight.jpg) · [双灯交接视频](Handoff.mp4) · [实测数据](metrics.json) · [接入说明](../../Docs/Lantern.md)

本次记录采用 UE 5.9.0，Windows DX12 SM6、Lumen、RTX 5080。图片均取自 1920 × 1080 游戏视口，拼图和视频只裁切对齐并加画面外标注。网页可切换左侧来源。Before 使用 56c6b1a 的原材质和引擎，搭配统一的采图驱动。Study 是 night-form 工作副本在测试时的材质、全局着色器及相同采图驱动。After 是 Lantern。三组均固定人物、灯光、相机与曝光设置。旧 night-form 缺少之后的密闭遮光处理，不能只用该组来判断局部灯的影响。

![暖灯实拍](Warm.jpg)

## 核查结果

- **密闭暖灯**　保持原场景的六面墙、45 lm、220 cm 衰减半径和原机位。太阳直射与 Nocturne 权重都为 0，Lantern 权重为 1。脸和发束使用同一主灯方向。单独关灯时仍是纯黑。
- **双灯交接**　两灯合计 86 lm，暖灯从 75 lm 下降至 11 lm 再回升，冷灯反向变化。核对每一帧的光通量和帧号。90 帧、30 fps、3 秒。眼睛仍走 Aster Eye，第二盏灯作为补色参与。
- **日照**　正午、树影、落日及白天窗口四组局部混合权重都为 0。8 位 RGB 各通道平均绝对差不超过 0.58 级，99 分位数不超过 4 级。保留实际时域波动。
- **开销**　各机位分别统计 60 帧整帧 GPU 耗时中位数。暖灯约 4.48 → 4.50 ms，书屋双灯约 5.70 → 5.88 ms，霓虹约 6.43 → 6.50 ms。不同批次采样的差值包括运行波动，不能直接视为着色器的独立成本。尚未验证多角色和移动平台。

## 原图

| 场景 | 主分支 | 实验副本 | Lantern |
|---|---|---|---|
| 密闭暖灯 | [原版](Before/IndoorLamp.png) | [night-form](Study/IndoorLamp.png) | [新版](After/IndoorLamp.png) |
| 冷暖双灯 | [原版](Before/Dual.png) | [night-form](Study/Dual.png) | [新版](After/Dual.png) |
| 霓虹 | [原版](Before/Neon.png) | [night-form](Study/Neon.png) | [新版](After/Neon.png) |
| 屏幕冷光 | [原版](Before/Screen.png) | [night-form](Study/Screen.png) | [新版](After/Screen.png) |
| 书屋半身 | [原版](Before/Wide.png) | [night-form](Study/Wide.png) | [新版](After/Wide.png) |
| 手电筒 | [原版](Before/Torch.png) | [night-form](Study/Torch.png) | [新版](After/Torch.png) |
| 港口夜色 | [原版](Before/Night.png) | [night-form](Study/Night.png) | [新版](After/Night.png) |
| 白天窗口 | [原版](Before/Window.png) | [night-form](Study/Window.png) | [新版](After/Window.png) |
| 正午 | [原版](Before/Noon.png) | [night-form](Study/Noon.png) | [新版](After/Noon.png) |
| 树影 | [原版](Before/Canopy.png) | [night-form](Study/Canopy.png) | [新版](After/Canopy.png) |
| 落日逆光 | [原版](Before/Halo.png) | [night-form](Study/Halo.png) | [新版](After/Halo.png) |
| 正午密闭无灯 | [原版](Before/SealedNoon.png) | [night-form](Study/SealedNoon.png) | [新版](After/SealedNoon.png) |
| 全黑 | [原版](Before/Black.png) | [night-form](Study/Black.png) | [新版](After/Black.png) |
