# Aster Silk · 拉塞塔发丝对照

此页保留原版摄影记录。当前版亮面、直射遮挡及新色光控制见 [Silk 逆光实拍](../Backlight/README.md)。

[9 秒动态实拍](Silk.mp4) · [Silk 预设与接入规范](../../Docs/Silk.md) · [Chroma 光影实拍](../Chroma/README.md) · [工程说明](../../README.md)

头发默认使用 **Silk 珍珠（Pearl）**。点击下方缩略图查看 2560 × 1440 原图，比较正面、侧面与斜后方的发束高光。

| 叶隙暖阳 | 侧面 | 斜后方 |
|---|---|---|
| [![Silk · 叶隙暖阳](Thumbs/Canopy.jpg)](After/Canopy.png) | [![Silk · 侧面](Thumbs/Profile.jpg)](After/Profile.png) | [![Silk · 斜后方](Thumbs/Back.jpg)](After/Back.png) |

## 14 个机位 · 三版同光照对照

每行固定灯光、曝光和相机。先对比前两列，看调整光带位置、宽度和强度的效果。再对比后两列，检查沿发束收尖的高光、暗部反射丝和强光外晕。

- **Chroma 原版**沿用原头发材质 `MI_EmberHorn`。
- **仅参数**在同一材质上套用 `MI_Tune_Pearl` 的七项基础参数。
- **Silk 珍珠**使用 `MI_Ribbon_Pearl` 和配套的 `MI_SilkInk` 后期。

| 机位 | Chroma 原版 | 仅参数 | Silk 珍珠 |
|---|---|---|---|
| 叶隙暖阳 | [原图](Before/Canopy.png) | [原图](Preset/Canopy.png) | [原图](After/Canopy.png) |
| 廊下斜光 | [原图](Before/Veranda.png) | [原图](Preset/Veranda.png) | [原图](After/Veranda.png) |
| 林荫青光 | [原图](Before/Mint.png) | [原图](Preset/Mint.png) | [原图](After/Mint.png) |
| 暮蓝 | [原图](Before/Lapis.png) | [原图](Preset/Lapis.png) | [原图](After/Lapis.png) |
| 港口逆光 | [原图](Before/Halo.png) | [原图](Preset/Halo.png) | [原图](After/Halo.png) |
| 晴日正午 | [原图](Before/Noon.png) | [原图](Preset/Noon.png) | [原图](After/Noon.png) |
| 窗边 | [原图](Before/Window.png) | [原图](Preset/Window.png) | [原图](After/Window.png) |
| 双色霓虹 | [原图](Before/Neon.png) | [原图](Preset/Neon.png) | [原图](After/Neon.png) |
| 半身 | [原图](Before/Wide.png) | [原图](Preset/Wide.png) | [原图](After/Wide.png) |
| 俯拍 | [原图](Before/High.png) | [原图](Preset/High.png) | [原图](After/High.png) |
| 侧面 | [原图](Before/Profile.png) | [原图](Preset/Profile.png) | [原图](After/Profile.png) |
| 斜后方 | [原图](Before/Back.png) | [原图](Preset/Back.png) | [原图](After/Back.png) |
| 暗室 | [原图](Before/Black.png) | [原图](Preset/Black.png) | [原图](After/Black.png) |
| 单灯 | [原图](Before/Torch.png) | [原图](Preset/Torch.png) | [原图](After/Torch.png) |

## 三套 Silk 预设

本表直接比较精修材质的三种配方。珍珠一列沿用上表的实拍，另附六张琥珀和紫罗兰原图。两表共 48 张。

| 机位 | 珍珠 · Pearl | 琥珀 · Amber | 紫罗兰 · Violet |
|---|---|---|---|
| 叶隙暖阳 | [原图](After/Canopy.png) | [原图](Amber/Canopy.png) | [原图](Violet/Canopy.png) |
| 晴日正午 | [原图](After/Noon.png) | [原图](Amber/Noon.png) | [原图](Violet/Noon.png) |
| 暮蓝 | [原图](After/Lapis.png) | [原图](Amber/Lapis.png) | [原图](Violet/Lapis.png) |

[七项基础参数](../../Pipeline/Silk/Presets.json) · [精修增量参数](../../Pipeline/Silk/Finish.json) · [材质回读](materials.json)

## 动态与交互

[珍珠预设视频](Silk.mp4)依次展示叶隙暖阳、廊下斜光和暮蓝，每段 3 秒。可观察转头时高光的位置与光斑的过渡。视频为 1920 × 1080、24 帧每秒，共 216 帧。

在 GitHub 上直接点表格中的 PNG。下载本目录并保留子目录结构后，用浏览器打开 [index.html](index.html) 可逐版切换、拖动对照，按 **H** 放大发丝。打开 [recipes.html](recipes.html) 可在相同光照下切换三套预设并查看参数。

[相机与原图校验](capture.json) · [运动和编码记录](motion.json) · [Epic EULA](../../../../LICENSE.txt)
