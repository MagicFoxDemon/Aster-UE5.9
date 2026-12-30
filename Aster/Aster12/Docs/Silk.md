# Aster Silk · 发丝默认规范与珍珠预设

**[Nocturne 默认规范](Nocturne.md)**　珍珠预设与 Nocturne 同时启用。调夜景发色先检查 NightSilk，保留 CPD 29 的发丝反光开关，测光使用 CPD 12。

[14 个机位原图索引](../Review/Silk/README.md) · [离线三版对照](../Review/Silk/index.html) · [三套预设实拍](../Review/Silk/recipes.html) · [移动投影与转头](../Review/Silk/Silk.mp4)

**默认使用珍珠（Pearl）精修版。** 新角色先沿用珍珠参数，再根据发流、底色和灯光调整。拉塞塔使用蓝紫暗部反光与暖阳高光。保留拉塞塔的粉发、发型和既有眼睛着色，从参考中选取成组的梭形高光、沿发束延伸的金紫反射、亮斑边缘的暖色过渡。原插画未放进工程。

## 在 UE 里查看

打开 30-SilkPlay.cmd。1 回到 Chroma，2 只换原材质的标量预设，3 切到精修发丝和配套后期。Tab 依次切换珍珠、琥珀、紫罗兰，空格与退格切机位，M 按住闭眼笑，R 复位。常规启动使用第 3 档珍珠，搭配 Chroma。26-ChromaPlay.cmd 保留 Chroma 单独对照。

## 先用现有参数

| 控制项 | Chroma | Pearl 珍珠 | Amber 琥珀 | Violet 紫罗兰 |
|---|---:|---:|---:|---:|
| RingLevel 高光位置 | 0.555 | 0.565 | 0.582 | 0.535 |
| RingWidth 主带半宽 | 0.083 | 0.058 | 0.072 | 0.064 |
| Gloss 主带强度 | 1.00 | 1.18 | 0.87 | 1.35 |
| Rim 轮廓反光 | 1.00 | 0.82 | 1.09 | 1.10 |
| Lines 发丝笔触 | 0.96 | 0.34 | 1.26 | 1.03 |
| PaintLift 底色重整 | 0.36 | 0.56 | 0.58 | 0.28 |
| Tips 发梢提亮 | 0.83 | 0.88 | 0.94 | 0.68 |
| Petals 新版高光瓣 | — | 1.00 | 1.17 | 0.82 |
| CounterLight 新版发束反光 | — | 0.42 | 0.73 | 1.00 |

- Pearl 是本轮跨光照测试的统一起点。窄亮区和暗部线条都能保留，适合白天至暮蓝的切换。
- Amber 把主带位置抬高，放宽主带并收敛长丝反光，适合较亮的室外和受光轮廓。
- Violet 让发梢暗一点，保留冷反射和较细的亮边，适合夜色与逆光。冷暖色还会跟随真实环境，这三套均不强制改变发色。
- 仅使用基础参数时，给 LH_Hair 分配 /Game/Silk/MI_Tune_Pearl、MI_Tune_Amber 或 MI_Tune_Violet。它们继承现有 MI_EmberHorn。调整顶部高光的宽度时先改 RingWidth，再检查 Gloss。多调 Gloss 不能延伸投影光斑的柔光距离。

[基础预设 JSON](../Pipeline/Silk/Presets.json) · [精修增量 JSON](../Pipeline/Silk/Finish.json) · [UE 回读](../Review/Silk/materials.json)

## 默认绑定与迁移

1. 将 LH_Hair 绑定到 `/Game/Silk/MI_Ribbon_Pearl`。可选变体为 MI_Ribbon_Amber 与 MI_Ribbon_Violet。MI_Tune_Pearl 仅用于比较旧管线的参数调整。
2. AsterInk09 体积只保留 `/Game/Silk/MI_SilkInk` 一项，权重为 1。通过后期体积和实际相机启用 PostVolumeUserFlags 第 29 位，第 30 位保持关闭。曝光、阴影、描边和 Aster Eye 与 Chroma 共用现有路径。
3. 暗部反射偏重时先减 CounterLight，再减 ReflectedHue。光斑周围过柔时将 HoneyScatter 从 1 降到 0.6，HoneyRim 调整亮侧窄暖边。迁移时保留 LH_Hair 上双角和两个发绳的排除区。

## 绘制与着色

1. [光带造型](../Pipeline/Silk/LockLight.ush) 保留头部空间的整体朝向和发流方向，每束头发只画一枚沿发丝方向的梭形高光，部分发束另带一枚小的。边缘清楚，下方垫一层柔和的环境色光泽。细丝只集中在高光附近和发梢。原有头发标签、主光合并与 AO 仍沿用既有路径。
2. 暗面的紫色反射只留在约三分之一的发束上，不再使用金色细丝。继续使用 HairFlow.rg 与原分区，HairFlow.a 排除龙角和绳结。前发透眉、虹膜、高光与眨眼逻辑无需重画。
3. [强光处理](../Pipeline/Silk/Honey.ush) 在 Chroma 的景深前通道内，根据实际 HDR 入射亮度和底色识别强光。只在暖阳下的可见头发上取同类近深度邻点，保留亮芯、窄暖边与衰减更缓的外晕。强日照下，处在太阳阴影里的绘制高光会退回发色，让真实叶隙光斑优先。没有额外全屏通道。场景仍需要实际的光源和遮挡。
4. [逆光亮面](../Pipeline/Silk/Backlight.ush) 在描边前合成，由 MI_SilkInk 的 `BackRim` 控制，0 为关闭。太阳位于角色后方，且画面朝太阳一侧能看到明亮远景时才出现。受光侧的发束整片变浅，中间夹珊瑚色过渡，描边保留并减淡，背光侧不加光。脸、五官和装备不参与。[同机位对比](../Review/Backlight/Compare.jpg)
5. GridPhase 的默认值 1 对应拉塞塔 13 × 6 的发束 UV 分区，同格小束共享变化。接入其他图集前请检查格线是否穿过单束头发。可先设为 0 关闭分格差异，再改成该角色的稳定分区或逐束编号。

## 本轮验证

14 个固定机位分别拍摄 Chroma 原版、仅参数 Pearl 和精修 Pearl。另有 Amber 与 Violet 各 3 个机位，共 48 张 2560 × 1440 PNG。三版对照按相机姿态、灯光、曝光、焦距和材质记录校验。两套额外预设见预设页。高机位三版共用扩大的背景反射板，避免俯拍露出板边。黑场三版均为全黑。

取叶隙暖阳左上发束的同一个光斑，在 x 1000–1149、y 281–329 内逐行测量 G 通道从最后一个低于 205 到第一个高于 243 的横向距离。49 条有效剖面的中位数依次是 3、3、7 像素。这是一个特定画幅和方向下的局部指标，不能用作所有角度的固定带宽。实拍视频为三个 3 秒片段，共 216 帧，每个姿势留有多个更新步。该录制没有测游戏实时帧率。新增强光邻域取样仍需在目标 GPU 验证成本。

工程在 Windows、UE 5.9、DX12、SM6、经典延迟渲染下验证。原母材质、角色 FBX 和贴图没有改写。重建时先保存自定义实例的副本，脚本会根据 JSON 刷新本组预设。

- 28-SilkLab.cmd 重建精修材质并运行 [SilkDefaults.py](../Pipeline/SilkDefaults.py)，保存头发槽、后期实例和标志位。加 -TuneOnly 时只生成基础参数实例，保留当前绑定。下载发布版后无须重新生成。
- 改动 Chroma 或眼部后期后，依次运行 20-PostLab.cmd -ChromaRig（或 22-EyeLab.cmd）、28-SilkLab.cmd、05-Audit.cmd 和 32-SilkAudit.cmd。旧版材质生成器会写回历史绑定。若重建了翼角共用槽，先按顺序运行 14-DrakeLab.cmd、16-InkLab.cmd、22-EyeLab.cmd，再执行 28 和两项检查。
- 29-SilkStudy.cmd 复拍静帧并刷新审片页素材。31-SilkMotion.cmd 复拍视频。32-SilkAudit.cmd 独立回读材质。
- [静帧校验数据](../Review/Silk/capture.json) · [视频校验数据](../Review/Silk/motion.json) · [原发流数据图](../Pipeline/Flow/README.md) · [Chroma 说明](Chroma.md) · [Epic EULA](../../../LICENSE.txt)
