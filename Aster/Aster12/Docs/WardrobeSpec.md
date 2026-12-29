# Aster 衣装与配饰制作规范

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../../LICENSE.txt)

**0.11.1 默认受光规范**　间接光颜色混合系数起点为 0.900。保留金属的粗糙反射与局部灯高光。受影只合并一次。真实发光的配件需单独定义发光通道，普通衣料、皮革和宝石在无光处归黑。 [接入与验收](LightSpec.md)

[制作手册](index.html)　[主光与 AO](ShadowStandard.html)　[对照页](../Review/index.html)

衣装的目标是保持与脸部一致的明暗层次，同时用反光宽度、色温、粗糙度与微细节区分材质。先确认银甲的明暗和裙褶的轮廓，再放大看扣钉、针脚与宝石。最后拉回半身与全身确认反光没有抢过眼睛。

## 交付与分区

原图层中分开设计线、缝线、纹样和手绘渐变。将强高光及固定接触影留在可关闭图层。按实际 UV 分配材质编号。0.6 在原有六个槽位中共用一个不透明父材质 `/Game/Wardrobe06/M_Wardrobe`。实例以 `MI_W06_` 加下表槽名命名。

| Atlas | 槽名 | 颜色图边长 | AO 距离 | 主要内容 |
| --- | --- | --- | --- | --- |
| 0 | LA_Breastplate | 2048 | 7 mm | 胸背甲、护颈、翼纹和扣件 |
| 1 | LA_Pauldron | 2048 | 7 mm | 肩甲、护片、百合浮雕 |
| 2 | LA_Trim | 1024 | 5 mm | 胸针与托座、交叉带、上臂扣件 |
| 3 | LA_Pleats | 4096 | 8 mm | 裙褶、腰带、腰扣和胯甲 |
| 4 | LL_Gauntlet_Boot | 4096 | 6 mm | 靴面、护膝、护腕、手套和鞋底 |
| 5 | LS_Lining | 2048 | 5 mm | 贴身衬布 |

| 输入 | 纹理规则 | 导入检查 |
| --- | --- | --- |
| Paint | 以上述槽名命名的方形颜色图 | sRGB，使用原始 UV0 |
| Regions | 槽名加 ID，1024² 单通道，灰度为编号乘 32 | 关闭 sRGB，Grayscale，Clamp，最近点，无 mip。避免在相邻编号之间插值 |
| SelfAO | 槽名加 AO，2048² 线性可见度 | 关闭 sRGB，Grayscale，Clamp，保留平均 mip。白色开放，黑色遮挡 |

**Atlas 与分区编号不同。** Atlas 表示当前使用哪张图集。Regions 决定这个像素是银甲、皮革还是其它材质。图集相同的两个裁片可以采用不同材质响应。新物件跨编号边界时先检查 UV，避免扣件材质渗到皮带。

## 材质响应

| 分区与灰度 | 材质 | 调整方法 |
| --- | --- | --- |
| 1 · 32 | 蓝银钢 | 大块冷暖转面、受控的宽反射、细拉丝。SteelMetallic 默认 0.785 |
| 2 · 64 | 抛光银 | 雕花、铆钉和扣框高光略窄，金属度 0.91 |
| 3 · 96 | 皮革 | 棕色固有色、柔和蜡光、皮纹与缝线，金属度 0 |
| 4 · 128 | 布料 | 低反射、较高粗糙度、掠射绒光，原色绿边与菱纹分层 |
| 5 · 160 | 琥珀 | 不透明表面，结合 UV 和视角模拟内部切面、聚光弧和亮点。未计算真实折射 |
| 6 · 192 | 金色连接钉 | 金属度 0.95，保留偏暖反射 |
| 7 · 224 | 暗皮与鞋底 | 扣眼、鞋底和叠跟，弱反光与较高粗糙度 |

AlloyRough、HideRough、FabricRough、GemRough 都是加在基础粗糙度上的偏移，默认 0。最终值限制在 0.135–0.91。Detail 默认 1，控制微法线与局部细节。Studio 默认 0.93，控制银甲补充反射。Fire 默认 0.951，调节宝石内部亮度。调整顺序建议为粗糙度、金属度、补色、细节，最后检查环境 AO 与高光在深缝处的表现。

## 从原模型到实例

1. 保存 Armor_Index.csv 和 Lower_Index.csv 的新角色版本。为手套、内衬等未列裁片补录 UV。运行 [build_ids.py](../Pipeline/CostumeID/build_ids.py)，再按[分区说明](../Pipeline/CostumeID/README.md)用 [check_uv.py](../Pipeline/CostumeID/check_uv.py) 校验三角形。拉塞塔原样本有 133 个裁片、11 个源对象、124,856 个三角形，见[验证表](../Pipeline/CostumeID/verified.json)。
2. 按活动范围分组，使用 [export.py](../Pipeline/CostumeAO/export.py) 与 [bake.py](../Pipeline/CostumeAO/bake.py) 做短距自身 AO。拉塞塔每有效纹素 160 个余弦半球方向，左右手套、护臂、靴子共用 UV 时取可见度均值。重排 UV 后检查重叠、扩边与接触关系。详见[服装 AO 说明](../Pipeline/CostumeAO/README.md)。
3. 换图集时同步更新 [Surface.ush](../Pipeline/Wardrobe/Surface.ush) 与 [Finish.ush](../Pipeline/Wardrobe/Finish.ush)。拉塞塔胸针用 1024 图的 (4,306) 起点，宽高 (358,344)，局部 U=0.25 对应正面，V 由底向顶。裙摆外片用 4096 图的 (10,10) 起点、宽高 (4076,1134)，正面 U=0.5，沿十六褶布置 48 个菱纹。Atlas 0 的护颈和边线有专用 V 坐标，重排后也需校准。
4. 调整 [Micro.ush](../Pipeline/Wardrobe/Micro.ush) 中皮纹、织纹与拉丝的频率和强度。切线空间法线应沿裁片移动，远景细节按像素覆盖淡出，避免闪烁。
5. [WardrobeLab.py](../Pipeline/WardrobeLab.py) 创建或重建父材质，清空对应实例覆盖并写回网格。保存手调版本，已有同名贴图需先重新导入。着色器在 [AsterLighting.ush](../../../Engine/Shaders/Private/AsterLighting.ush) 中按 R8=226、G8=14+27×分区号识别，B8 保存减量后的 AO 可见度。

## 验收

- [ ] 0.6 预览按 B 对照原衣装，U 检查基础 PBR，D 检查微细节，C 检查服装 AO。四项互斥。J 可另行关闭 Aster 实际投影。后续版本的按键查[本版说明](../README.md)。
- [ ] 同一曝光下检查正光、侧光、顶光和逆光。镶口与浮雕应能辨认，胸针无整片过曝，原手绘高光不应和动态亮点形成两套互相矛盾的光源。
- [ ] 关节弯曲及换装时检查肩带漏光、护腕穿插、裙摆滚边断裂和旧衣投影。远距离看拉丝、皮纹与细缝线是否稳定。
