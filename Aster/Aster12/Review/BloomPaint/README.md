# 拉塞塔 · Aster Bloom Skin　身体贴图重绘 · 默认版

[离线交互页](index.html) · [材质说明](../../Docs/BloomPaint.md) · [实测记录](metrics.json) · [身体规范](../../Docs/BodySpec.md)

重绘版采用常规 Play 与 Crowd 当前选择的贴图。前两版取自同机位拍摄档案，重绘版沿用结构精修版的光照、面部与后期。先看肩颈与腰腹，再检查弱光下的暗面和膝甲附近。高领和腰带会挡住部分笔触，定位以中性网格为准。

[默认版与多人复验](../BloomDefault/README.md) · [第一版对照](../Bloom/README.md) · [结构精修对照](../BloomLayers/README.md) · [制作技能](../../Skills/aster-bloom-skin/SKILL.md)

在离线页面按 B 切换左侧基准，按 1–5 选择对照方式。使用 [59-BloomPaint.cmd](../../59-BloomPaint.cmd) 查看实机，运行 [60-BloomPaintCapture.cmd](../../60-BloomPaintCapture.cmd) 重拍。

[局部精选](Highlights.jpg) · [腰腹与脐周](Waist.jpg) · [锁骨与肩颈](Collar.jpg) · [手臂与腿部](Limbs.jpg)

![局部精选，左侧为上一步，右侧为本页版本](Highlights.jpg)

## 16 组实拍与黑场检查

使用 UE 5.9 游戏视口输出 1920 × 1080 PNG。拼板使用相同裁切并加标注，完整画幅见原图。机位、曝光与头姿成组配对，自动测光保留实际波动。最后一组只检查关灯后的残光。

| 场景 | 第一版 | 结构精修版 | 重绘版 |
|---|---|---|---|
| 室内暖灯 | [第一版](Original/Warm.png) | [结构精修版](Before/Warm.png) | [重绘版](After/Warm.png) |
| 腰腹近景 | [第一版](Original/Waist.png) | [结构精修版](Before/Waist.png) | [重绘版](After/Waist.png) |
| 锁骨近景 | [第一版](Original/Collar.png) | [结构精修版](Before/Collar.png) | [重绘版](After/Collar.png) |
| 手臂近景 | [第一版](Original/Arm.png) | [结构精修版](Before/Arm.png) | [重绘版](After/Arm.png) |
| 腿部近景 | [第一版](Original/Legs.png) | [结构精修版](Before/Legs.png) | [重绘版](After/Legs.png) |
| 低角度日光 · 腿部 | [第一版](Original/Breeze.png) | [结构精修版](Before/Breeze.png) | [重绘版](After/Breeze.png) |
| 低角度日光 · 躯干 | [第一版](Original/LowSun.png) | [结构精修版](Before/LowSun.png) | [重绘版](After/LowSun.png) |
| 树影 | [第一版](Original/Wide.png) | [结构精修版](Before/Wide.png) | [重绘版](After/Wide.png) |
| 正午 | [第一版](Original/Noon.png) | [结构精修版](Before/Noon.png) | [重绘版](After/Noon.png) |
| 正午侧光 | [第一版](Original/Side.png) | [结构精修版](Before/Side.png) | [重绘版](After/Side.png) |
| 窗边侧光 | [第一版](Original/Neck.png) | [结构精修版](Before/Neck.png) | [重绘版](After/Neck.png) |
| 夕照逆光 | [第一版](Original/Halo.png) | [结构精修版](Before/Halo.png) | [重绘版](After/Halo.png) |
| 双色霓虹 | [第一版](Original/Neon.png) | [结构精修版](Before/Neon.png) | [重绘版](After/Neon.png) |
| 霓虹侧光 | [第一版](Original/NeonSide.png) | [结构精修版](Before/NeonSide.png) | [重绘版](After/NeonSide.png) |
| 弱月光 | [第一版](Original/Moon.png) | [结构精修版](Before/Moon.png) | [重绘版](After/Moon.png) |
| 月下全身 | [第一版](Original/Full.png) | [结构精修版](Before/Full.png) | [重绘版](After/Full.png) |
| 全黑检查 | [第一版](Original/Black.png) | [结构精修版](Before/Black.png) | [重绘版](After/Black.png) |
