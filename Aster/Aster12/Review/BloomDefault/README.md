# Bloom Skin 默认版复验

[三版实拍](../BloomPaint/README.md) · [身体材质规范](../../Docs/BloomPaint.md) · [美术制作技能](../../Skills/aster-bloom-skin/SKILL.md) · [复测脚本](../../61-BloomVerify.cmd) · [测量结果](verification.json)

常规 Terrace 启动未指定皮肤版本，运行日志确认使用 MI_BloomPaint、MI_BloomPetal、Layers/MI_BloomInk 和珍珠发色。SkinControl 绑定 SkinPaint，OutfitTouch 绑定 PaintAndContact。加 `-BloomOff` 启动验证回退。网格与关卡保留原版引用，进入游戏时完成选择。

## 拉塞塔多人实拍

![双色霓虹与两位角色的独立受光](Crowd/Portrait.png)

| 机位 | 同屏人数 | 游戏视口原图 | 实例测光 |
|---|---:|---|---|
| 暖灯书屋 | 3 | [Library](Crowd/Library.png) | [CSV](Crowd/Library.csv) |
| 双色霓虹 | 3 | [Neon](Crowd/Neon.png) | [CSV](Crowd/Neon.csv) |
| 弱月光 | 3 | [Moon](Crowd/Moon.png) | [CSV](Crowd/Moon.csv) |
| 交错移动 | 6 | [Cross](Crowd/Cross.png) | [CSV](Crowd/Cross.csv) |
| 日光广场 | 12 | [Day](Crowd/Day.png) | [CSV](Crowd/Day.csv) |
| 双人近景 | 2 | [Portrait](Crowd/Portrait.png) | [CSV](Crowd/Portrait.csv) |

## 复测条件

UE 5.9.0，Windows DX12 SM6，1920 × 1080，固定 60 Hz。默认模式和已确认的 [Bloom Paint 原图](../BloomPaint/After/) 使用相同镜头、曝光和头部姿态，每机位核对末尾 50 组数据。16 个可见机位和 1 个黑场全部配对。逐张计算两版 RGB 绝对差，在全幅像素和三个通道上取平均。最大均值为 0.671（0–255），出现在夕照逆光。实拍保留实时测光和时间采样，黑场峰值为 0。

运行 61-BloomVerify.cmd 可以在 Aster/Saved/BloomDefault 生成新的单人对照、多人原图、测光记录与 verification.json。此项检查覆盖默认加载、回退、接收者编号、曝光和黑场。其他角色、移动端及打包运行尚未验证。
