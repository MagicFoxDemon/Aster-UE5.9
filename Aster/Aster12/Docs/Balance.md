# Aster Balance　角色受光默认规范

**[Weave](Weave.md) 继承本章的三项调整。** 参数现在位于 Weave 实例。需要旧的 Balance 实例时传入 -WeaveOff。64 号入口保留 Layers 与 Balance 的历史对照，65 号入口比较 Balance 与 Weave。

**常规 Play、Crowd 和 Motion 通过 Weave 默认启用 Balance。** 保留 Bloom Skin 重绘贴图、脸部 SDF、Aster Eye、Silk 珍珠、刘海阴影深度 1.15 和角色独立测光。三个参数均从 1 起步，分别控制低角度阳光、暖色主灯和双色局部光。

[前后对照与实测记录](../Review/MotionLight/README.md) · [关键帧](../Review/MotionLight/Keyframes.jpg) · [动作回归规范](Motion.md) · [身体贴图规范](BloomPaint.md)

![夕阳交臂、暖灯侧弯和霓虹转头实拍](../Review/MotionLight/Keyframes.jpg)

## 启动与回退

- [01-Play.cmd](../01-Play.cmd)、[52-CrowdPlay.cmd](../52-CrowdPlay.cmd) 和 [62-MotionLab.cmd](../62-MotionLab.cmd) 使用当前默认。角色进入场景后，AAsterMode 在现有景深前通道中选择 /Game/Bloom/Weave/MI_BloomInk。编辑器静态预览可能仍显示关卡原有绑定。
- 使用 UE 启动参数 -BalanceOff 同时关闭 Balance 和 Weave，保留重绘皮肤与 Layers 后期。历史专项 -BloomPaint 也保留该组合。-BloomOff 回到接入 Bloom Skin 之前的整套受光。
- 更新已有检出后先运行 [00-Build.cmd](../00-Build.cmd)。材质与实例已随仓库提交。只查看效果无需重建。默认入口适用于该 UE 5.9 Windows DX12、SM6 经典延迟渲染工程。
- 保留一个权重为 1 的 AsterInk09 后期实例和 MI_BloomInk 实例名。Crowd 按可见角色编号取本人的主灯、补灯与部位日照数据。换角色时先核对 [材质分区](WardrobeSpec.md)、法线、头骨方向与 [Crowd 绑定](Crowd.md)。

## 调整顺序

参数位于实例的 Aster | Light balance 分组。取值为 0 到 1。一次只改一项，先看动作中的主光方向和遮挡，再调强度。灯光与镜头保持一致。

| 参数 | 默认值 | 美术目标与判断位置 |
|---|---|---|
| LowSunAlloy | 1 | 低角度逆光下保留冷色反射和细暖边。第 289 帧分清深色手套、护臂与胸甲，侧弯时反光跟随曲面移动 |
| LampShape | 1 | 暖灯下保留腰侧和上臂的明暗转折。第 108、367 帧检查交界有窄暖色、阴影内部连贯 |
| PairSkin | 1 | 双色光下让下颌、颈肩和身体共享肤色倾向。第 310 至 367 帧连续转头，允许面部稍亮，眼睛保持独立 |

- **钢与银**只处理衣装编号 226 中的 41 和 68。太阳高度、背光夹角、实收亮度、躯干部位的太阳可见度和局部灯占比共同控制反射。保留皮革、布料、宝石与翼膜自己的反光逻辑。见 [Alloy.ush](../Pipeline/Bloom/Balance/Alloy.ush)。
- **暖灯皮肤**沿用 Lantern 选出的主灯，调整已有分界的位置与宽度。形体、遮挡和 AO 仍合并一次，向颈部减弱，避开弱月光和双色灯。见 [Key.ush](../Pipeline/Bloom/Balance/Key.ush) 和 [Local.ush](../Pipeline/Bloom/Balance/Local.ush)。
- **双色肤色**沿用 Azure 双灯权重和 NeonVeil，收敛面部、颈部与身体的灯色响应和原始光照混合比例，保留脸部 SDF、身体法线、原画血色与边界藏色。单盏饱和灯不保证触发双灯处理。

## 维护与验收

[BalanceLab.py](../Pipeline/Bloom/Balance/BalanceLab.py) 以已保存的 Layers 父材质为基线，写到独立的 Balance 目录。修改更早的材质链时按 [Bloom 重建说明](BloomPaint.md) 依次重建，再依次执行 64-MotionRegression.cmd Rebuild 和 65-WeaveRegression.cmd Rebuild。该命令会把三项参数恢复到 1，先保存自调实例。

交付前运行 [64-MotionRegression.cmd](../64-MotionRegression.cmd) 和 [61-BloomVerify.cmd](../61-BloomVerify.cmd)。检查正午和树影、全黑无抬亮、多人独立受光与回退。按 [动作规范](Motion.md) 复核 8 段动作及五套光照。自动检查用于定位问题，最终画面仍需结合原帧和连续动作判断。

本次基准使用相同的重绘贴图、曝光与灯光输入。UE 录像为 30 fps，未据此估算游戏帧率。可在 [测试记录](../Review/MotionLight/Tracks/Regression.json) 查看显示亮度、日照差异和异步测光波动。
