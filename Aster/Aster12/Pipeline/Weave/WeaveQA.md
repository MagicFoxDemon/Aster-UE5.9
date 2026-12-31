# 拉塞塔 · 织物与肤色的动作采样

检查同一条动作两次实拍的姿势、灯光、暗部层次与皮肤颜色。使用 [Motion](../Motion/README.md) 的 1920 × 1080 原始 PNG 和同目录 track.csv。视频经历压缩与裁切，不能直接替代这些帧。

## 复测

在 Pipeline/Weave 目录运行，使用 Python 3.10 以上、NumPy 和 Pillow。第三个参数为输出目录，结果保存在该目录的 Tracks 子目录。输入目录下的分场文件夹为 Noon、Canopy、Sunset、Warm、Neon、Ink。每场 660 帧，从 0000.png 到 0659.png。

~~~text
python weave_check.py ../../Aster/Saved/MotionLab/WeaveOld ../../Aster/Saved/MotionLab/WeaveNew ../../Aster/Saved/MotionLab/WeaveReport
~~~

- 可用 --scenes Sunset Ink Neon 只看部分环境。Sunset 是原色象牙裙，Ink 是深靛蓝测试裙，两场沿用相同的夕阳镜头和光源。每一场都比较同款配色的前后版本。
- 可用 --partial 快速比较 Probe 与 Probe，或 Probe 与完整录制。只分析有轨道和投影的共同帧，不在快速模式判定日照和异步测光是否通过。快速模式的预热及动作步进不同，不能替代整段复测。
- 正式检查需核对完整六组输出及引擎日志。照片色彩只用于定位异常，请结合正面、转身和行走片段观察褶线及高光是否稳定。

## 采样和指标

1. Weave.json 列出每场配对检查。姿势和镜头与存档及另一版本的最大差不超过 0.005。固定光源控制与曝光的最大差不超过 0.0015。单人接收编号必须为 1。同色两版的自动测光权重最大差不超过 1/39，平均绝对差低于 0.01。另记录两种裙色之间的测光差，布料反射率变化会影响实际场景测光。
2. WeaveDay.csv 取正午和树影各 660 对画面的中央 1040 × 1080 区域，含背景。按 8 位 RGB 通道计算逐帧平均绝对差及差值超过 8 的通道占比。沿用 [动作回归](../../Docs/Motion.md) 门槛，逐帧均差的平均值不超过 1，第 95 百分位不超过 2。
3. WeaveParts.csv 在每场的 118 个标准姿势取样，包含交臂、转身和下蹲。每个点来自六像素间距的蒙皮网格投影，只保留上下左右邻点也是该部位的采样点。少于 24 点的区域留空。同帧姿势在前后使用完全相同的点。paired_mae 为两版在该区域的 RGB 平均绝对差。
4. 分区中 skirt 只取 [LA_Pleats 图集](../CostumeID/charts.json) 的 4 号布料，排除腰带、腰扣和胯甲。belt_armor 取这个图集的其他区域，armor 包含胸甲与肩甲。face 对应面部皮肤槽。skin 包含全部可见身体皮肤，按腿脚骨骼权重分成 legs 和其余上身 upper。区分上身与腿部，方便单独核对肤色和从上到下的亮度变化。
5. 显示亮度 Y 使用 0.2126 R + 0.7152 G + 0.0722 B。y15、y50、y85 为同帧的亮度分位，span 为 y85 减 y15。nearblack_pct 统计 Y 不超过 18 的点，white_pct 统计 Y 至少 210 且最大与最小通道相差不到 24 的点，high_pct 统计任一通道至少 250 的点。跨度和色调数据取有效帧的中位数，三个比例按每帧等权取算术平均，单位均为百分数。
6. gaps 是同帧两区绝对差的跨帧中位数。mid 比较 y50，lit 比较 y85。rg 和 bg 分别为 R 与 G、B 与 G 的区域通道中位数之差，tint 先比较两区的 rg 与 bg，再对两项绝对差取平均。chroma 是逐点最大与最小通道之差的区域中位数。请同时看两区的亮度、色调和灯色方向，不能用单个数值判断肤色是否自然。

## 投影标签

[weave_labels.npz](weave_labels.npz) 存放 118 个常规姿势和 26 个快速姿势的并集，共 134 个时刻。重建使用 Blender 5.2、仓库内的动画文件和已确认相机轨道。以下命令会输出独立文件，可以用 --labels 指定。标准采样点复用 Motion 的位置与坐标转换。合并腿部和上身、合并腰饰和裙摆后，可逐点核对原来的 [Motion 标签](../Motion/labels.npz)。

~~~text
blender -b --factory-startup --disable-autoexec ../Motion/Laseta-Motion.blend --python-exit-code 1 -P weave_project.py -- ../../Review/MotionLight/Tracks/After-Noon.csv rebuilt.npz ../CostumeID/charts.json
~~~

标签估算存在蒙皮、时域重建、头发遮挡和边缘抗锯齿误差。变更模型、动作或相机后需重建并复查。读数不能解释为实际照度、HDR 剪裁或 GPU 帧率。
