# Aster Silk · 发丝默认规范与珍珠预设

**[Lantern](Lantern.md) 与 [Azure](Azure.md) 默认规范**　发束与面部共用主灯方向，保留珍珠高光。双色霓虹下同时检查发色、脸颊和眼睛。

**[Nocturne 默认规范](Nocturne.md)**　珍珠预设与 Nocturne 同时启用。调夜景发色先检查 NightSilk，保留 CPD 29 的发丝反光开关，测光使用 CPD 12。

[本次逆光对照与测试](../Review/Backlight/README.md) · [原版 14 个机位索引](../Review/Silk/README.md) · [离线三版对照](../Review/Silk/index.html) · [三套预设实拍](../Review/Silk/recipes.html) · [移动投影与转头](../Review/Silk/Silk.mp4)

**默认使用珍珠（Pearl）精修版。** 新角色先沿用珍珠参数，再根据发流、底色和灯光调整。拉塞塔使用蓝紫暗部反光与暖阳高光。保留拉塞塔的粉发、发型和既有眼睛着色，从参考中选取成组的梭形高光、沿发束延伸的金紫反射、亮斑边缘的暖色过渡。原插画未放进工程。

## 在 UE 里查看

打开 30-SilkPlay.cmd。1 回到 Chroma，2 只换原材质的标量预设，3 切到精修发丝和配套后期。Tab 依次切换珍珠、琥珀、紫罗兰，空格与退格切机位，M 按住闭眼笑，R 复位。常规启动使用第 3 档珍珠，搭配 Chroma。26-ChromaPlay.cmd 保留 Chroma 单独对照。

## 先用现有参数

| 控制项 | Chroma | Pearl 珍珠 | Amber 琥珀 | Violet 紫罗兰 |
|---|---:|---:|---:|---:|
| RingLevel 高光位置 | 0.555 | 0.565 | 0.582 | 0.535 |
| RingWidth 主带半宽 | 0.083 | 0.053 | 0.072 | 0.064 |
| Gloss 主带强度 | 1.00 | 1.26 | 0.87 | 1.35 |
| Rim 轮廓反光 | 1.00 | 0.82 | 1.09 | 1.10 |
| Lines 发丝笔触 | 0.96 | 1.18 | 1.26 | 1.03 |
| PaintLift 底色重整 | 0.36 | 0.46 | 0.58 | 0.28 |
| Tips 发梢提亮 | 0.83 | 0.88 | 0.94 | 0.68 |
| Petals 新版高光瓣 | — | 1.00 | 1.17 | 0.82 |
| CounterLight 新版发束反光 | — | 0.92 | 0.73 | 1.00 |

- Pearl 是本轮跨光照测试的统一起点。窄亮区和暗部线条都能保留，适合白天至暮蓝的切换。
- Amber 把主带位置抬高，放宽主带并收敛长丝反光，适合较亮的室外和受光轮廓。
- Violet 让发梢暗一点，保留冷反射和较细的亮边，适合夜色与逆光。冷暖色还会跟随真实环境，这三套均不强制改变发色。
- 仅使用基础参数时，给 LH_Hair 分配 /Game/Silk/MI_Tune_Pearl、MI_Tune_Amber 或 MI_Tune_Violet。它们继承现有 MI_EmberHorn。调整顶部高光的宽度时先改 RingWidth，再检查 Gloss。多调 Gloss 不能延伸投影光斑的柔光距离。

[基础预设 JSON](../Pipeline/Silk/Presets.json) · [精修增量 JSON](../Pipeline/Silk/Finish.json) · [UE 回读](../Review/Silk/materials.json)

## 太阳受光与分材质边光

常规 Play 在 /Game/Bloom/Balance/MI_BloomInk 内调节后期边光，专项对照使用 /Game/Silk/MI_SilkInk。先看 [同一挡板的三个档位](../Review/Backlight/Control.jpg)，再用 [龙角独立控色](../Review/Backlight/Colour.jpg) 检查部位隔离。

- BackRim 控制总强度，默认 1。设为 0 可以单看发束材质。Rim 属于发丝自身的轮廓反光，两项相互独立。
- RimSunResponse 默认 1，按测得的直射可见比例绘制边光。设为 0.5 时遮挡只削弱一半。0 可做宽松的风格化对照，仍保留太阳方向、能量和局部暗部保护。完全无光时不发光。
- 各部位强度为 0 时不加亮，也不会因这项效果减淡描边。常规模式 I 只开关描边，B 切回旧后期时关闭新增亮面。

| 部位 | 强度 | 默认值 | 颜色 | 默认线性 RGB |
|---|---|---:|---|---|
| 头发 | RimHair | 0.96 | TintHair | 1 / 0.595 / 0.555 |
| 身体皮肤 | RimSkin | 0.21 | TintSkin | 1 / 0.83 / 0.70 |
| 龙角 | RimHorn | 0.36 | TintHorn | 1 / 0.455 / 0.135 |
| 龙翼 | RimWing | 0.28 | TintWing | 1 / 0.405 / 0.255 |
| 龙尾 | RimTail | 0.24 | TintTail | 1 / 0.495 / 0.234 |

脸部、五官、发绳和装备不套用新增亮面。邻域只用于限制亮面宽度，粗查和细查使用相同的材质与深度规则，远景亮窗不提供太阳光。

## 默认绑定与迁移

1. 将 LH_Hair 绑定到 `/Game/Silk/MI_Ribbon_Pearl`。可选变体为 MI_Ribbon_Amber 与 MI_Ribbon_Violet。MI_Tune_Pearl 仅用于比较旧管线的参数调整。
2. AsterInk09 体积只保留 `/Game/Silk/MI_SilkInk` 一项，权重为 1。常规 Play 在同一位置使用 [Bloom Skin 后期](BloomPaint.md)。通过后期体积和实际相机启用 PostVolumeUserFlags 第 29 位，第 30 位保持关闭。曝光、阴影、描边和 Aster Eye 与 Chroma 共用现有路径。
3. 暗部反射偏重时先减 CounterLight，再减 ReflectedHue。光斑周围过柔时将 HoneyScatter 从 1 降到 0.6，HoneyRim 调整亮侧窄暖边。迁移时保留 LH_Hair 上双角和两个发绳的排除区。
4. [主光探针](../Aster/Source/Aster/SunAccess.inl) 复用头部 8 点，增加身体 3 点、双翼 4 点、尾部 3 点。运行时写入动态后期实例的 SunAccess（头发与角）及 PartAccess（RGB 对应身体、翼、尾），时间常数 62 ms。换骨架时映射对应骨骼。缺失部位回退到头部。遮挡物需阻挡 Visibility 射线。分区探测结合入射能量与局部明度，不能精确还原每根发丝的光程。
5. 仅在直射和 16 个天空方向均被挡时启用密闭状态。视图位 18 允许解码，CPD 13 选择接收者。GBufferD.a 的 160–191 为常规描边，192–223 为密闭标记，均保留五位线宽。后期和 GPU 测光还原线宽，延迟光照只撤去该接收者的主太阳项，保留局部灯和 GI。CPD 12 仍用于 Nocturne。
6. 多人共用同一后期体积，[Crowd](Crowd.md) 分别记录角色的主光可见度。密闭标记仍随对应网格传递。检查骨骼、碰撞和拆件的 CPD 同步后再接入其他角色。

## 绘制与着色

1. [发束光带](../Pipeline/Silk/LockLight.ush) 按发流变化亮瓣宽度、偏移和断点，在柔和光泽上留出收尖的主瓣。RingWidth 为零时安全收掉主带。Lines 控制笔触及细反光，CounterLight 控制金紫反射。
2. HairFlow.rg 沿用发流分区，HairFlow.a 从发丝光带中排除龙角和绳结。前发透眉、虹膜、眼睛高光和眨眼沿用原有光学遮罩。
3. [强光处理](../Pipeline/Silk/Honey.ush) 根据 HDR 入射亮度与底色识别日照。强太阳阴影中的绘制高光退回发色，让叶隙光斑优先。
4. [逆光亮面](../Pipeline/Silk/Backlight.ush) 复用既有后期，先于描边计算。日照分量、各部位可见度和材质强度共同控制亮面，按向光侧的发束厚度收窄边缘。
5. GridPhase 默认 1，对应拉塞塔 13 × 6 的发束分区。新图集先检查格线是否穿过单束头发，或设为 0 再提供新的分区。

## 当前验证与历史资料

[实机对比与数据](../Review/Backlight/README.md) 收录本次遮挡、独立材质、室内灯、开关和动态环绕。运行 46-BacklightCheck.cmd 可复拍并执行检查，Python 需 Pillow 和 NumPy。复拍输出位于 Aster/Saved/Audit15。首次从源码检出或修改引擎着色器后执行 00-Build.cmd，更新材质后再运行 28-SilkLab.cmd 和 32-SilkAudit.cmd。

此前 Review/Silk 下的 14 个机位、三套配方和 9 秒视频保留为历史档案。原有光斑的 3 / 3 / 7 像素测量只对应旧画幅。本轮材质参数见 [UE 回读](../Review/Silk/materials.json)。

工程在 Windows、UE 5.9、DX12、SM6、经典延迟渲染下验证。原母材质、角色 FBX 和贴图没有改写。重建时先保存自定义实例的副本，脚本会根据 JSON 刷新本组预设。

- 28-SilkLab.cmd 重建精修材质并运行 [SilkDefaults.py](../Pipeline/SilkDefaults.py)，保存头发槽、后期实例和标志位。加 -TuneOnly 时只生成基础参数实例，保留当前绑定。下载发布版后无须重新生成。
- 改动 Chroma 或眼部后期后，依次运行 20-PostLab.cmd -ChromaRig（或 22-EyeLab.cmd）、28-SilkLab.cmd、05-Audit.cmd 和 32-SilkAudit.cmd。旧版材质生成器会写回历史绑定。若重建了翼角共用槽，先按顺序运行 14-DrakeLab.cmd、16-InkLab.cmd、22-EyeLab.cmd，再执行 28 和两项检查。
- 29-SilkStudy.cmd 复拍静帧并刷新审片页素材。31-SilkMotion.cmd 复拍视频。32-SilkAudit.cmd 独立回读材质。
- [静帧校验数据](../Review/Silk/capture.json) · [视频校验数据](../Review/Silk/motion.json) · [原发流数据图](../Pipeline/Flow/README.md) · [Chroma 说明](Chroma.md) · [Epic EULA](../../../LICENSE.txt)
