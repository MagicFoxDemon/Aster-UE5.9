# 拉塞塔 · 龙翼数据

[WingField.png](WingField.png) 使用现有 LD_Wings 材质的 UV0。成品为 2048 × 2048 的 RGBA8 线性数据，关闭 sRGB，保留 Alpha，Clamp 寻址。不要把 Alpha 接到透明度或不透明度遮罩。贴图上的所有颜色都是数据，直接看 RGBA 合成图会受分区 Alpha 影响。

| 通道 | 内容 | 读取 |
| --- | --- | --- |
| R | 同一片完整龙翼内的短程环境可见度 | 白色为开放，0 为遮挡。AO 的使用遵循综合模式，避免再次压暗已有阴影。 |
| G | 四片翼膜正反表面沿 Blender 世界 Y 轴的对应点间距 | 乘 3 得到原始模型毫米。实测约 1.22–2.16 mm，8 位量化后的范围约 1.224–2.165 mm。翼骨、爪为 0。 |
| B | 到前缘梁、三根翼指与掌骨表面的几何距离门控 | 表面附近为 0，远离时平滑到 1。骨和爪恒为 0。它控制结构附近的透光强弱，不含太阳方向或物体投影。 |
| A | 角色分区号 | 原始值 64 是膜，128 是翼骨与掌骨，192 是掌爪与翼钩。按 round(A × 255 / 64) 得 1、2、3 档。极远 mip 需防相邻岛混色。 |

## 几何与烘焙

只读取 LD_Wing.L、LD_Wing.R。每侧 7,676 个顶点，15,300 个三角形，共 13 个独立封闭部件。镜像后最大位置误差小于 0.001 mm，左右翼匹配同一套 UV0。只烘焙一次正 X 侧，单翼内没有 UV 重叠和退化。四片翼膜各自保留正背面与包边。正反对应点共 1,776 对，沿源网格的 Y 轴量厚，包边沿用相连表面的边缘间距。该值不是任意入射角下的实际光程，着色时可单独控制斜入射。

在有效纹素上重建三维位置、几何面法线与角点法线。Embree 4.3.3 以 8 个 CPU 线程实现每个有效像素 256 个余弦加权半球方向，半径 8 mm，剔除几何背面方向并对命中距离作平滑衰减。距离门控计算纹素至翼骨最近三角形的欧氏距离 d，单位为 mm。在 0.65–14 mm 范围取平滑过渡 t，再用 1−(1−t)² 尽量保留翼膜中央的透光。R 和 B 使用 3 × 3 归一化滤波。各图岛向空白区域扩边 5 纹素，外部留白为开放且禁止透光。

[检查记录](stats.json) 统计了 3,755,382 个有效像素，其中膜 2,178,152、骨 1,290,978、爪 286,252。所有三角形角点按原 UV 采样分区均通过。另一次独立编译和烘焙的 PNG 摘要一致。厚度、AO 与距离数据均基于静止模型，姿态大幅改变或重新拓扑后需重新检查。

## 在本机复现

在本目录使用 PowerShell，准备新的临时工作目录。下列命令只读 Blender 模型。脚本会更新同目录的成品与校验记录，请先保留已有手调版本。

```powershell
$blender = 'C:\Drives\3DArt\modeling\blender5.2\blender.exe'
$model = 'C:\Drives\3DArt\三维美术资产\角色模型\拉塞塔\龙翼直尾精修版\Laseta.blend'
$python = 'C:\Drives\UE\Aster59\Tools\.checks\Scripts\python.exe'
& $blender --background --factory-startup --disable-autoexec -t 4 $model --python-exit-code 3 -P .\export.py -- .\temp
& $python -B .\bake.py --work .\temp --samples 256 --size 2048
```

[export.py](export.py) 从模型旁边的 Paint/Dragon_Index.csv 读取翼部 13 区。导出后由 [bake.py](bake.py) 编译 [trace.cpp](trace.cpp) 并调用 [encode.py](encode.py) 完成打包。环境依赖为 NumPy、Pillow、UE 5.9 自带 Embree、MSVC 与 Windows SDK 10.0.26100.0。编译目录建议使用 ASCII 路径。改用其他机器时可传入 --embree、--vs、--sdk。脚本中对应点排序、翼部区域、镜像轴及加速网格范围均根据拉塞塔静止模型定义，换角色时须重新校准。
