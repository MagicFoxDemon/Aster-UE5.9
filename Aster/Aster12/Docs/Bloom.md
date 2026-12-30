# Aster Bloom Skin　第一版与光照原理

[原始实拍对照](../Review/Bloom/index.html) · [日光](../Review/Bloom/Day.jpg) · [暖灯与夜景](../Review/Bloom/Night.jpg) · [下颌与颈肩](../Review/Bloom/Neck.jpg) · [数据图制作](../Pipeline/Bloom/SkinControl.md)

本页记录第一版。常规 Play 和 Crowd 的拉塞塔使用[重绘版](BloomPaint.md)，新资产按[身体规范](BodySpec.md)制作。传入 -BloomSkin 可复现本页第一版，-BloomOff 回退到接入 Bloom 前的 Crowd。

## 看画面

在 Aster12 目录运行 54-BloomPlay.cmd。左右方向键切换机位，空格控制转头，前五个日光机位按住 L 可以水平扫光，松开回到原光向。运行 54-BloomPlay.cmd Before 查看接入 Bloom 前的材质。首次在新检出运行前先用 00-Build.cmd 构建项目模块。常规 Play 也可传入 -BloomSkin 参数。

建议先对比树影下的手臂和腰侧，再看窗边下颌与暖灯下的肩峰。弱月光与双色霓虹检验冷暖分区、亮斑位置以及衣缘血色。全黑仅用于无光检查。各组固定灯光、曝光、头部姿态与机位。实拍页面用左右切换机位、Z 放大脸颈、0 显示全幅，原始 PNG 保持引擎输出。

## 画法

- 先读主光与投影合成的一块大影。亮面和暗面内部都留有微小色差，锁骨窝、腰侧、肋弓在近景才明显。用控制图的软硬变化区分肘尖和上臂。小亮点由局部光泽许可、观察方向和入射光共同决定，掠射光下逐渐退掉。
- 美术参考为 mignon 皮肤绘制教程中结构转折、冷暖反光、软硬边与光泽分配的章节，以及《碧蓝档案》的大色块与面部可读性。控制图按拉塞塔中性网格独立绘制生成。未引入参考书图像或游戏素材。
- 承接下颌影的上颈位于 LS_Face。用头骨正向、侧向与主光构造短弧，先与面部自阴影和刘海影取最深值，再交给共用受影。保留刘海深度 1.15。LS_Skin 侧逐渐回到同一肤色基准，沿 Lumen 使用的颈部过渡权重，协调 Chroma、Nocturne、Lantern 和 Azure 的亮度、色温与高光。该角色的高领会挡住部分下颈。
- 日光沿用引擎既有的实时蒙皮法线和主光可见度，强光下压缩过白的高亮。局部灯借用现有 GBuffer 分界与宽度，保留少量灯型偏移，接收亮度与形体可见度取小后再生成藏色。局部亮度是遮挡近似，接触阴影的形状仍受光源和几何影响。
- 继续走同一个景深前角色后期，没有第二层人物网格、独立全屏遍历或新增 GBuffer 通道。身体多读取两张技术贴图。SkinControl 为 2048² BC7 线性 RGBA，OutfitTouch 为 2048² 线性灰度，两张都保留 mip。

## 调节入口

下表参数位于 /Game/Bloom 中的材质实例。取值仅针对当前套装。

| 实例 | 参数 | 本次取值与作用 |
|---|---|---|
| MI_BloomSkin | Rose / Anatomy | 1.17 / 1.72，分别控制血色和结构提示 |
| MI_BloomSkin | Sheen / SoftnessMap | 1.04 / 0.14，局部光泽与形体分界宽度变化 |
| MI_BloomSkin | LowerTone | 0.08，向下渐变的最大幅度。下方来光时减弱 |
| MI_BloomSkin | GarmentWarmth | 0.52，护甲接触暖色。换装后先设为 0 |
| MI_BloomPetal | JawShadow | 0.63，下颌承影强度，0 可关闭 |
| MI_BloomInk | BloomRolloff / BloomLustre | 1 / 1，强光保护和附加亮点强度 |

OutfitTouch 只在当前服装下适用。它记录绑定姿态的接触区域，不随衣物距离动态重算。手指和脚掌在当前模型上由手套、靴子覆盖。换成其他角色需要重新校准 UV、颈部承影区与控制图。多人编号、夜间独立测光和单人兼容路径仍保留，本文的实拍使用单个拉塞塔和 Crowd 编号路径。

## 复现

1. 55-BloomBuild.cmd 在独立的 /Game/Bloom 中重建材质参数与自定义节点。贴图改变后加 -BloomReimport。该脚本重设试验实例的选定参数，手调版本可先另存实例。初次新增节点输入时，编辑器可能在接线过程中短暂报告缺失引脚，需核对最终实机日志和材质。
2. 56-BloomCapture.cmd 分两次离屏运行，写入 Aster/Saved/Bloom 的 Before 和 After，包含同机位原图、每机位末尾 50 帧采样、三张对照拼板、网页和 metrics.json。可用 ASTER_PYTHON 指向安装有 NumPy 和 Pillow 的解释器。命令重拍只更新 Saved 目录，保留 Review 的样片。
3. 用 Tools/bloom_check.py 核对相机、头姿、曝光、接收者状态与黑场。Tools/bloom_review.py 加 --verify 核对页面和十组图。GPU 数据为两次独立运行的读数，不能视为隔离材质后的稳定耗时。
