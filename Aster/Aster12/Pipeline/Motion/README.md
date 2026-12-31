# 拉塞塔的动作与受光测试

[65 号默认回归](../../65-WeaveRegression.cmd) 采集原色五场和靛蓝裙逆光。[Weave 参数](../../Docs/Weave.md) · [实机视频](../../Review/Weave/Compare.mp4) · [分区采样](../Weave/WeaveQA.md)

[默认回归标准](../../Docs/Motion.md) · [64 号双版本采集](../../64-MotionRegression.cmd) · [Balance 对照](../../Review/MotionLight/index.html)。下方播放器保留最初的基准片。

[可编辑动作工程](Laseta-Motion.blend) · [拉塞塔实拍](../../Review/MotionLab/README.md) · [观察记录](../../Review/MotionLab/Observations.md)

本轮基准实拍以 Aster 0.12 工程里已启用的 Bloom Skin 重绘版、Silk 珍珠、Aster Eye、Crowd 和原有描边为起点。测试入口只在传入 `-MotionLab` 时接管镜头与动作。默认材质、角色母版和 Terrace 地图均保持原样。

## 观看

打开 [同步播放器](../../Review/MotionLab/index.html) 或 [宽景对照](../../Review/MotionLab/Atlas.mp4)。播放器不依赖联网，保留同目录下的文件名即可。视频为无声 H.264，按固定时间步渲染后编码，30 fps 表示影片帧率，无法据此判断运行性能。

- 默认两排宽景，每格保留原始画面中央的 1600 × 1080。五列近看会裁掉部分手臂、翼尖和尾部。单场视频保留 1920 × 1080 的完整画幅。镜头会在挥手、前伸和侧弯时推近。
- 空格播放暂停，左右逐帧，Shift 加左右跳十帧，上下切动作，L 循环当前动作，D 切到双场。数字 1 到 5 选灯光，0 回到五场。双击画面可放大，放大后可拖动。
- [色彩采样](../../Review/MotionLab/tones.html) 的灯光名称可跳转至对应帧。播放器帧号从 0 开始。Blender 从 1 开始，第 109 帧对应视频的第 108 帧。
- [九组关键帧](../../Review/MotionLab/Keyframes.jpg) 并排比较同一姿势。[原图](../../Review/MotionLab/Stills/) 来自录制过程中的 PNG。

## 动作设计

| 时间（秒） | 片段 | 观察部位 |
| --- | --- | --- |
| 0–2 | 转头与重心转移 | 下颌到颈部、发丝、眼睛、腰侧 |
| 2–4.5 | 单臂挥手 | 肩关节、上臂内侧、手掌与发辫的轮廓 |
| 4.5–7.2 | 双臂上举伸展 | 肩甲、锁骨、臂根和腹部的拉伸 |
| 7.2–10.6 | 双臂前伸、交臂 | 臂甲与躯干的遮挡、重叠投影 |
| 10.6–13.3 | 转体和侧弯 | 面颈色差、发束反光、腰部挤压 |
| 13.3–16 | 屈膝下蹲、起身 | 前裙、膝甲、鞋底与地面 |
| 16–19 | 转向行走 | 明暗边界经过四肢，翼尾的跟随 |
| 19–22 | 小跑、制动、回头 | 局部光切换、尾尖和发梢、停步稳定性 |

同一骨架轨道在五个独立环境中各播放一次。正午和夕阳使用海岸步道。树影使用实际枝叶网格投影，前景树冠对相机隐藏，让树梢摆动时的实时阴影扫过角色。室内三盏暖色局部光沿书架布置。霓虹环境有蓝、玫红两种主色。角度、取景、角色相对坐标和动作时间一致，保留各场景自身的光照、曝光与环境适配。它们并非仅改变一个灯光参数的量测。

## 复用

1. 从工程根目录启动 `62-MotionLab.cmd`。UE 内左右换灯，空格暂停，逗号和句号按视频帧步进，R 回到开头。运行时切换灯光会有短暂的渲染历史与测光收敛过程。正式采集会为每个环境单独预热。仅验证了基于编辑器的 Windows DX12 SM6 工程，未做打包运行时接入。
2. `63-MotionCapture.cmd` 复拍当前版，成片写入 Aster/Saved/MotionLab/Latest，原始帧默认放在 `Aster/Saved/MotionLab/Frames`。若五套原始帧仍完整，可传入 `Video` 只重做对照文件。Python 环境需 Pillow、NumPy 和 imageio-ffmpeg，字体使用 Windows 微软雅黑。可用 ASTER_UE59 和 ASTER_PYTHON 指定本机路径。修改 C++ 后先用工程原有的 00-Build.cmd 编译。
3. `Laseta.mot` 保存 60 Hz 的 80 根骨骼旋转、根运动、髋位移和表情控制。22 秒内有 1321 个样本，包含插值用的末端点。22 秒处重新定位到开头，走跑有约 3.84 米的位移。发辫、翼、尾的摆动已写入轨道，方便复现。它们不用于评价布料模拟或实时物理。
4. `author.py` 在 Blender 5.2 中从拉塞塔静止骨架和 `Aster/Source/Aster/TailCurl.inl` 生成轨道。`to_blender.py` 将该轨道烘焙到另存的可编辑副本，保留原材质，含骨骼、表情和跟随镜头。原模型的尾巴约束在副本中静音，避免重复影响姿势。该轨道和这个角色的骨架名称与绑定姿势相配，换角色需重定向。

```text
blender -b Laseta.blend -P author.py -- ../../Aster/Source/Aster/TailCurl.inl Laseta.mot
blender -b Laseta.blend -P to_blender.py -- Laseta.mot Laseta-Rebaked.blend
blender -b Laseta-Motion.blend -P surface_tags.py -- ../../Review/MotionLab/Tracks/Noon.csv labels.npz
```

以上示例在 Pipeline/Motion 目录运行。前两条命令从头制作动作，需要自行准备匹配的中性 Laseta.blend。第三条使用随仓库发布的动画副本。重建会写入同名轨道或标签，请在工作副本里操作。日常回归可直接使用已提交的 Laseta.mot 和 labels.npz。

## 检查边界

`check_takes.py` 核对时钟、相机、头部、双手、脚踝、髋和根运动。原始记录保存在 [Tracks](../../Review/MotionLab/Tracks/) 中，位置为相对各场景原点的厘米数，角度为度。局部光与环境权重只作管线内部读数。

`labels.npz` 为这套动作在该机位下的可见材质投影。动作、角色几何或镜头有变化时应通过 `surface_tags.py` 重新生成。用 6 像素间距的投影网格采样，剔除紧邻其他材质的点，每个部位少于 24 个点时留空。显示色按图像亮度分位附近分组，材质边界、头发通透、折叠和遮挡都会带来误差。可用于定位光色变化，不能由此推断实际照度、材质底色或 GPU 性能。

检查手套、臂甲、裙摆和发辫时已调整手臂轨迹。原衣装在高举、交臂的甲边以及下蹲的前裙仍有局部几何交叠。检视这些位置时请同时注意网格和蒙皮。
