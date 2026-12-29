# Aster 0.9　拉塞塔服装、龙翼与尾部的描边宽度

这十张图都读 UV0 的 R 通道。8 位线性灰度除以 255 后作为宽度系数，再乘以全局线宽。黑色禁止从该处发出描边，白色使用完整宽度。只在渲染端识别到的轮廓上应用线宽。贴图内灰度的跳变不应触发新线。

## 美术分区

| 槽位 | 画布 | 灰度范围 | 调整重点 |
| --- | --- | --- | --- |
| [LA_Breastplate](LA_Breastplate.png) | 1024² | 68–168 | 大甲片沿 V 方向从 143 渐到 168，护颈稍轻，翼纹保留细线 |
| [LA_Pauldron](LA_Pauldron.png) | 1024² | 0–168 | 肩甲轮廓清晰，百合主瓣细描，最小的叶片禁画 |
| [LA_Trim](LA_Trim.png) | 1024² | 0–198 | 主石和扣眼禁画，托座 106，肩带 163–185，其余皮革可达 198 |
| [LA_Pleats](LA_Pleats.png) | 1024² | 68–198 | 象牙裙从腰到裙摆逐渐加重，按 16 褶做轻微周期变化，扣钉保持细线 |
| [LL_Gauntlet_Boot](LL_Gauntlet_Boot.png) | 1024² | 0–207 | 皮靴 184–207，细鞋绳 88，鞋眼、靴头压线、护臂叶纹禁画 |
| [LS_Lining](LS_Lining.png) | 1024² | 153 | 共用里布，预留独立画布 |
| [LD_Wings](LD_Wings.png) | 2048² | 58–200 | 翼膜 76–120，红色骨架 128–200，深色钩爪由根 177 收到尖 58 |
| [LD_Scales](LD_Scales.png) | 2048 × 512 | 109–189 | 尾身向尖端渐细，腹甲线条略轻，背缝相连，不沿鳞格逐片画线 |
| [LD_Ridge](LD_Ridge.png) | 1024 × 512 | 57–126 | 24 根背棘按各自的根尖坐标收笔 |
| [LD_Gold](LD_Gold.png) | 1024² | 0–165 | 尾刃按厚度和轴向收笔，托座 94，黄铜圈 139，两颗红宝石禁画 |

线宽只影响轮廓。角色的明暗、投影和 AO 仍由原有材质控制。皮靴、肩带、躯干甲片采用 UV 岛内的缓慢渐变。用黑色覆盖整片会保留底色与原始装饰，只关闭轮廓来源。若相邻物体的笔触也不能进入保护区，合成时还应检查目标像素的禁画标记，区分背景和禁画的角色像素。

## 定位与采样

- [衣装分区表](../../CostumeID/charts.json) 与原有 ID 图定义 133 个裁片。每个裁片独立设置线宽，按最近矩形延展边缘。镜像共用 UV 的护臂、手套和靴面会同时变化。
- [WingField](../../DrakeMaps/Wing/README.md) 的 B/A 表示翼膜距骨架的渐变和分区。左右翼共用 UV0，钩爪从局部 V 为 0 的根部到 V 为 1 的尖端。翼膜沿局部 V 的中线对称，减少正反两侧宽度跳变。
- [ScaleField](../../TailMaps/Scales/README.md) 仅取腹甲分区，经低频平滑后控制尾巴内外侧的线宽。[背棘和尾刃](../../TailMaps/Geometry/README.md) 分别读取根尖、厚度和材质编号。光泽和单片微法线不会影响线宽。
- 建议使用 Grayscale、sRGB 关闭、Clamp，明确禁画的区域优先使用双线性 mip 0。若沿用普通平均 mip，需要额外保护禁画区域。当前图中琥珀主石对应 Aster 编码 R/G 为 226/149，尾部红宝石为 244/44。

## 复现和验证

使用带 NumPy 和 Pillow 的 Python 在当前目录执行。默认读取上两级的 Pipeline 数据，制作暂存目录内没有依赖时回读相邻版本 Aster08 的数据。生成器会重写这十张图，手绘过的版本请先另存，或用 `--out 其他目录`。只想核对已有贴图可运行第二条。

```powershell
$python = 'C:/Drives/UE/Aster59/Tools/.checks/Scripts/python.exe'
& $python -X utf8 -B .\build.py
& $python -X utf8 -B .\build.py --check
$blender = 'C:/Drives/3DArt/modeling/blender5.2/blender.exe'
$asset = 'C:/Drives/3DArt/三维美术资产/角色模型/拉塞塔/龙翼直尾精修版/Laseta.blend'
& $blender --background --factory-startup --disable-autoexec -t 2 $asset --python-exit-code 5 -P .\check.py
```

[build.py](build.py) 检查每张图的灰度、分区、PNG 单通道回读与尾部连续性。[check.py](check.py) 在 Blender 评估网格上读取 UV0，不保存工程。实际检查了 177 个分区和 172,968 个三角面，其中 6,248 个三角面禁画。模拟双线性 mip 0 后，所有角点都保留了应有的零值或正值。对纹理做逐级 2 × 2 平均后，mip 1 至 4 分别有 80、431、1,186、2,952 个禁画三角面的至少一个角点读到大于 0.5/255 的线宽。该实验评估贴图边界风险，未计入 UE 运行时的材质标签过滤、时域抗锯齿与远景衰减。
