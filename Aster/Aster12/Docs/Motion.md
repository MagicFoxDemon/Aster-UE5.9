# Aster Motion　角色渲染默认回归规范

**[Aster Weave](Weave.md) 已纳入默认规范。** 原色五场和同色靛蓝逆光使用同一条动作。用 -WeaveOff 单独回退至 Balance。[实机与采样](../Review/Weave/README.md) · [65 号回归](../65-WeaveRegression.cmd)

**角色着色、受影、后期或测光调整交付前，统一跑拉塞塔的 22 秒动作。** 保留同机位的正午、树影作为日光对照。静态特写、多人、黑场和开关回退继续单独验证。

[五种灯光前后对照](../Review/MotionLight/index.html) · [关键帧](../Review/MotionLight/Keyframes.jpg) · [测试结果](../Review/MotionLight/README.md) · [动作说明](../Pipeline/Motion/README.md)

## 复测流程

1. 使用 UE 5.9.0 Windows DX12、SM6、经典延迟渲染、Lumen、VSM。拉塞塔穿原套甲，保持 Bloom Skin 重绘贴图、刘海深度 1.15、Silk 珍珠、Aster Eye、Crowd 和描边。固定相机、光源、场景曝光和渲染分辨率。禁止用后期剪辑单独改变任何一侧的明度或速度。
2. 修改 C++ 后先运行 [00-Build.cmd](../00-Build.cmd)。用 [62-MotionLab.cmd](../62-MotionLab.cmd) 交互查看。左右切换光照，空格暂停，逗号和句号步进，R 回到开头。单独复拍当前版本使用 [63-MotionCapture.cmd](../63-MotionCapture.cmd)，生成到 Aster/Saved/MotionLab/Latest。
3. 使用 [64-MotionRegression.cmd](../64-MotionRegression.cmd) 复拍 Balance 历史对照。第一遍包含 -BalanceOff，第二遍传入 -WeaveOff。脚本区分原始截图目录 Before、After，输出 Aster/Saved/MotionLab/Comparison。每组预热 170 个步长，模拟频率 60 Hz，按 30 fps 记录，0 至 659 帧。每边 3300 张 PNG。两遍共约 17 GiB 临时文件。复拍会覆盖相同名称的临时文件，请另存要保留的旧样片。
4. 修改 Balance 的着色代码后传入 Rebuild，会从已保存的 Layers 父材质重建 Balance 并重置三项参数。修改基础着色链时先更新 Silk、Bloom、Layers 和重绘版，再重建 Balance。原始帧和日志齐全时，传入 Report 可仅重做核验和成片。Python 环境需要 Pillow、NumPy、imageio-ffmpeg 和中文字体。
5. 运行 [61-BloomVerify.cmd](../61-BloomVerify.cmd)，检查默认启动、回退、17 组静态机位、全黑和六组多人受光。新增角色要用其自己的骨架与材质再查一次。多人预算、物理和打包性能单测。

## 必看动作

| 时间 | 检查内容 |
|---|---|
| 0–2 秒 | 转头与重心转移。比较脸颊、下颌和颈侧的肤色，确认眼睛、头发和描边稳定 |
| 2–4.5 秒 | 挥手。第 108 帧检查上臂内侧、肩甲投影和腰侧明暗 |
| 4.5–7.2 秒 | 双臂上举。第 179 帧检查锁骨、肩根、腹部拉伸与头发轮廓 |
| 7.2–10.6 秒 | 前伸与交臂。第 289 帧检查护臂与胸甲，投影与自阴影只取较深一次 |
| 10.6–13.3 秒 | 转体、侧弯。第 310 至 367 帧连续看主灯切换、脸颈一致性和金属反光在曲面上的移动 |
| 13.3–16 秒 | 下蹲起身。第 438 帧区分裙摆蒙皮交叠与着色异常 |
| 16–19 秒 | 走入树荫。检查发梢、肩甲和腿部明暗交界是否稳定 |
| 19–22 秒 | 小跑、急停和回头。第 575、600、624、642 帧检查局部灯交接、树影进出、翼尾与脚底 |

## 自动检查与人工复核

- [核验工具](../Pipeline/Motion/regression.py) 对照日志中的材质路径、皮肤和面部、Crowd 编号、帧数与轨道。角色和相机位置按厘米、旋转按度，同一帧最大容差 0.005。灯光输入和曝光容差 0.0015。GPU 异步反馈产生的 Nocturne 权重单列，最大差不超过 1/39，平均绝对差小于 0.01。调整测光算法本身时要另做受控验收，保留原记录。
- 正午和树影各 660 对原始帧，在中央 1040 × 1080 跟拍区域按 8 位 RGB 计算逐帧平均绝对差。这块区域也包括背景。工程初始警戒值为整段均值不超过 1、帧均差的第 95 百分位不超过 2。超过后暂停发布，检查动态阴影、视口时序和受影响部位。低于阈值也要抽看关键帧、最差帧和慢放，避免局部异常被平均值掩盖。
- 颜色检查使用 labels.npz，在 118 个采样时刻以 6 像素网格估计部位，内缩一格排除轮廓。每个部位少于 24 点时略过。明暗跨度使用该帧显示亮度的第 85 与第 15 百分位之差。肤色对照另外看可见区域的色调和明度，允许脸略亮。更换模型、姿势或机位后须重新投影标签。数值只用于定位和复核。
- 审片通过后保留同步视频、关键帧、测光记录和版本说明。以往发布的 Review 目录作为历史留档。64 号入口的内置基线是本轮前的 Bloom Layers 后期。后续改动若涉及基线和新版本共享的代码，先用修改前的独立构建保存 Before 及日志，再与当前构建比对。

## Aster Balance 默认着色参数

查看完整的 [Balance 默认规范](Balance.md)。重绘版常规启动和 Crowd 共用 /Game/Bloom/Weave/MI_BloomInk。该实例使用既有景深前通道和 Crowd 行号，不增加角色副本。-BalanceOff 保持同一套重绘图并加载 /Game/Bloom/Layers/MI_BloomInk。历史 -BloomPaint 专项录像也保留这条旧路径。三个新参数默认 1，可调范围 0 到 1。

| 参数 | 调整内容 | 保护条件 |
|---|---|---|
| LowSunAlloy | 根据反射方向塑造冷色天空反光、窄亮带和少量暖边 | 只处理 226 类里的钢银编号 41 和 68。按太阳高度、逆光夹角、照度、该角色躯干可见度、像素实收能量和局部光占比限制 |
| LampShape | 暖灯下把主明暗交界推回腰侧与上臂，控制边界柔度和亮面暖色 | 复用主灯、蒙皮法线、同一次形体与遮挡合并。向颈部收掉，避开霓虹和弱月光 |
| PairSkin | 统一脸、颈、身体的霓虹光色响应，限制脸部额外青蓝补色和身体过亮 | 使用本人灯光与 Azure 双灯权重。保留脸部 SDF、身体法线、腮红、藏色和眼睛独立处理 |

[构建脚本](../Pipeline/Bloom/Balance/BalanceLab.py) · [金属](../Pipeline/Bloom/Balance/Alloy.ush) · [灯色判定](../Pipeline/Bloom/Balance/Key.ush) · [皮肤](../Pipeline/Bloom/Balance/Local.ush)
