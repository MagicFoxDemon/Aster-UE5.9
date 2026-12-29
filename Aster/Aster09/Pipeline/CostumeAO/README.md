# 拉塞塔 · 服装与配饰的局部遮蔽

这六张图记录静止 A Pose 下，衣物自身结构对附近半球的遮挡。使用 UV0、2048 × 2048、线性灰度 R8。白色表示完全开放，黑色表示完全遮蔽。在 UE 使用 Grayscale、关闭 sRGB、寻址 Clamp，保留 mip。

| 图集 | 组成 | 采样上限 | 有效像素平均可见度 |
| --- | --- | ---: | ---: |
| [LA_BreastplateAO](LA_BreastplateAO.png) | 胸背甲、立领、翼纹及扣件 | 7 mm | 0.890 |
| [LA_PauldronAO](LA_PauldronAO.png) | 肩甲、护片与百合浮雕 | 7 mm | 0.894 |
| [LA_TrimAO](LA_TrimAO.png) | 胸针及托座、交叉带、上臂皮带和扣件 | 5 mm | 0.826 |
| [LA_PleatsAO](LA_PleatsAO.png) | 裙褶、腰带、侧甲及腰扣 | 8 mm | 0.894 |
| [LL_Gauntlet_BootAO](LL_Gauntlet_BootAO.png) | 护臂、手套、护膝与长靴 | 6 mm | 0.834 |
| [LS_LiningAO](LS_LiningAO.png) | 贴身衬里 | 5 mm | 0.999 |

## 分组与用法

只采集这六套衣饰材质，排除皮肤、头发、角、翼与尾部。胸甲与固定胸针、背带在同一遮挡组，能产生细小扣件接触。活动肩甲、上臂绑带、腰甲与腰带、褶裙、衬里均分组计算。两侧手套、护臂与靴子各自独立，共 12 个遮挡组。褶裙的细窄折线来自真实折叠截面。衬里曲面平整，数值接近白色。

AO 适合约束狭缝里的环境光和高光。避免再次乘上已经合并的投影色。大幅运动导致部件相对位置改变时，局部接触印记仍会留在图集上。若把胸针或背带拆成可换装部件，应将其从胸甲遮挡组分离后重烘。修改腰带、鞋扣等固定结构也需重检相邻零件。

## 采样与检查

[export.py](export.py) 在 Blender 5.2 的评估网格上取得 11 个对象的世界坐标、角点法线与 UV0，共 124,856 个三角面。坐标按原模型的米制单位转为毫米，V 轴转到图像空间。[trace.cpp](trace.cpp) 使用 Embree 4，仅在 CPU 上以最多 8 个工作线程采样。每个有效表面纹素生成 160 个余弦加权半球方向，剔除穿入自身几何面的方向。采样点沿几何法线外移 0.025 mm，最小射程 0.018 mm，命中时根据最近交点距离与采样上限之比做平滑衰减。

六图共 18,029,839 个有效纹素，未发现零面积 UV 三角形。共享坐标的边界采样去重，重叠 UV 按接收面可见度求平均，左右手靴共用镜像图集。对有效区域做 3 × 3 归一化二项式滤波，向空白纹素扩展最多 12 轮。相邻岛间隔较小时在中间会合，已有样本不被覆盖。PNG 写回后逐像素核验。[stats.json](stats.json) 记录各材质的样本统计与 SHA-256。

## 复现

在本目录运行 PowerShell。使用本机现有的 Blender、Python（NumPy、Pillow）、UE 自带 Embree 4.3.3、Aster59 MSVC 和 Windows SDK 10.0.26100.0。[bake.py](bake.py) 可通过 `--vs`、`--embree` 和 `--sdk` 指定另一套已安装的工具链。中间目录使用 ASCII 路径。脚本会更新同名贴图与统计，另存手调版本后再重烘。

```powershell
$blender = 'C:\Drives\3DArt\modeling\blender5.2\blender.exe'
$model = 'C:\Drives\3DArt\三维美术资产\角色模型\拉塞塔\龙翼直尾精修版\Laseta.blend'
$python = 'C:\Drives\UE\Aster59\Tools\.checks\Scripts\python.exe'
& $blender --background --factory-startup --disable-autoexec -t 8 $model --python-exit-code 3 -P .\export.py -- .\temp
& $python -B .\bake.py --work .\temp --samples 160
```

仅当本次编译已成功、需要重新启动采样时，可加 `--compiled` 复用临时目录里的 Trace.dll。无需导出或共享临时目录。上臂与胸饰当前按模型 X 坐标 82 mm 分区，裙褶与腰部五金按 V = 0.369 分区，换角色或重排 UV 后需改成对应部件的分组。
