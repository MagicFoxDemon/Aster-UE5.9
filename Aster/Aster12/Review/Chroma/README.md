# Aster Chroma · 拉塞塔光影对照

[9 秒移动投影实拍](LightSweep.mp4) · [Chroma 制作规范](../../Docs/Chroma.md) · [Silk 珍珠预设实拍](../Silk/README.md) · [工程说明](../../README.md)

以下三张是 Chroma 实拍，点击缩略图可查看 2560 × 1440 原图。先看叶隙光怎样从发顶落到肩甲，再看廊下斜影经过鼻梁时的桃金色细边。

| 叶隙暖阳 | 廊下斜光 | 暮蓝 |
|---|---|---|
| [![Chroma · 叶隙暖阳](Thumbs/Canopy.jpg)](After/Canopy.png) | [![Chroma · 廊下斜光](Thumbs/Veranda.jpg)](After/Veranda.png) | [![Chroma · 暮蓝](Thumbs/Lapis.jpg)](After/Lapis.png) |

## 11 个机位 · 25 张原图

本组固定使用 Silk 接入前的头发材质，单独比较 Chroma 的作用。**原版**为带 Aster Eye 的 0.12，**Chroma** 开启插画光影。**关闭藏色**保留 Chroma 的明暗分区，仅关闭交界处的色带和发丝亮斑内缘。三个版本在同一机位共用相机与灯光。

| 机位 | 原版 | Chroma | 关闭藏色 | 观察重点 |
|---|---|---|---|---|
| 叶隙暖阳 | [原图](Before/Canopy.png) | [原图](After/Canopy.png) | [原图](NoEdge/Canopy.png) | 发顶和肩甲上的光斑 |
| 廊下斜光 | [原图](Before/Veranda.png) | [原图](After/Veranda.png) | [原图](NoEdge/Veranda.png) | 鼻梁上的暖色过渡 |
| 林荫青光 | [原图](Before/Mint.png) | [原图](After/Mint.png) | — | 冷色阴影中的肤色 |
| 暮蓝 | [原图](Before/Lapis.png) | [原图](After/Lapis.png) | — | 额发和脸颊的明暗分界 |
| 港口逆光 | [原图](Before/Halo.png) | [原图](After/Halo.png) | — | 发梢与轮廓 |
| 晴日正午 | [原图](Before/Noon.png) | [原图](After/Noon.png) | [原图](NoEdge/Noon.png) | 发束暗侧的窄色带 |
| 窗边 | [原图](Before/Window.png) | [原图](After/Window.png) | — | 冷暖交界 |
| 双色霓虹 | [原图](Before/Neon.png) | [原图](After/Neon.png) | — | 左右两侧的反光 |
| 半身 | [原图](Before/Wide.png) | [原图](After/Wide.png) | — | 跨过皮肤与衣料的投影 |
| 暗室 | [原图](Before/Black.png) | [原图](After/Black.png) | — | 熄灯后有无残光 |
| 单灯 | [原图](Before/Torch.png) | [原图](After/Torch.png) | — | 单一光源下的受光范围 |

## 动态与交互

[视频](LightSweep.mp4)依次展示叶隙暖阳、廊下斜光和暮蓝，每段 3 秒。观察角色转头、眨眼与遮光板移动时的阴影边界。视频为 1920 × 1080、24 帧每秒，共 216 帧。

在 GitHub 上直接点表格中的 PNG。下载本目录并保留子目录结构后，用浏览器打开 [index.html](index.html) 可同步放大和拖动比较。在叶隙暖阳、廊下斜光和晴日正午机位按 **B**，可切换原版与关闭藏色的对照图。

[相机与原图校验](capture.json) · [运动和编码记录](motion.json) · [Epic EULA](../../../../LICENSE.txt)
