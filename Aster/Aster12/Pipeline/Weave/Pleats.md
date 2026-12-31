# 拉塞塔的褶裙控制图

[线性褶皱图](T_LasetaPleats.png) · [几何烘焙](BakePleats.py) · [材质生成](BuildPleats.py) · [受光与折面](Pleats.ush) · [衣装分区](../CostumeID/README.md)

默认使用象牙色原设计。另有一对深靛色材质，便于在同色、同机位、相同灯光下观察褶皱和逆光。两种颜色均沿用原版的裙边、金线、布纹与描边。深色对照和深色新版共享染色代码。

| 运行参数 | LA_Pleats 实例 | FoldDepth | InkDye |
| --- | --- | ---: | ---: |
| 默认 | MI_Weave_Pleats | 1 | 0 |
| -WeaveOff | MI_W06_LA_Pleats | 原材质 | 原色 |
| -InkSkirt | MI_Weave_Ink | 1 | 1 |
| -InkSkirt -WeaveOff | MI_Weave_InkBase | 0 | 1 |

## 资产范围

拉塞塔的裙子、腰带、银扣和胯甲共用 LA_Pleats 槽。着色器在其中根据 Regions 的 4 号布料区应用本图。衬布 LS_Lining 在另一张图集，不使用主裙褶皱。此角色的材质编号 7 对应暗色皮革和鞋底。

控制图以原始静止网格的 UV0 为准，尺寸 2048 × 1024。UE 使用 BC7、sRGB 关闭、Clamp 与 SimpleAverage mip。它是连续场，可使用双线性插值。原有离散分区图仍用最近邻且不生成 mip。

| 通道 | 内容 | 使用方式 |
| --- | --- | --- |
| R | 向外凸起的折脊 | 亮带向宽阔外折面延展，轻微增强反光并收窄粗糙度 |
| G | 向内回折的凹谷 | 适当提高粗糙度，保留内侧底色。避免再次叠乘遮蔽 |
| B | 沿 U 的有符号坡度 | 128 为中性。两侧朝向相反，叠加到原有切线布纹并归一化 |

烘焙从 35 条环线建立纵向位置，每条环线 192 个区间，通过截面转角找到 16 个凹谷与 32 道凸边。距离沿真实布面累计，避免从近处折面穿过空气传到邻褶。裙腰和反折内侧的响应更弱。材质从实际太阳方向、光强、观察方向和当地受光状态求权重，低角度逆光才触发。远景沿像素足迹淡出。默认象牙色响应保守，深靛色使用完整增益。

## 重建与验证

1. 已发布图可直接使用。仅修改主裙几何后，在本目录运行下方命令，使用仓库内含的 Blender 动作工程作为静止几何来源。脚本只读取网格和 UV，写出同名 PNG，不保存 Blender 文件。
2. 重建原材质时，先完成 Wardrobe 与 Ink，再运行本目录的 BuildPleats.py。脚本创建独立的 /Game/Bloom/Weave/M_Weave_Pleats 及三个实例，核验 Paint、Regions、SelfAO、InkWidthMap。源网格的默认材质槽和原服装父材质保持不变。
3. 检查日志 WEAVE_PLEATS_READY 和运行时的 WEAVE_BIND。对照时重点观察腰带和侧甲是否保持原色，侧弯时外折面是否顺着布面移动，走跑远景是否出现细线闪烁。

~~~text
blender -b --factory-startup --disable-autoexec ../Motion/Laseta-Motion.blend --python-exit-code 1 -P BakePleats.py
~~~

更换服装时应根据对应网格的折脊、回折和 UV 方向重新制作控制图。此烘焙器会检查裙子的环线和折面数量。其他拓扑需适配几何提取，不能直接沿用拉塞塔的 16 褶布局。
