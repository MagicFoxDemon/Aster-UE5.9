# Aster 0.11 · 海滨行道树、灌木和白花草丛

[树](SM_GroveTree.fbx)　[灌木](SM_GroveBush.fbx)　[草丛](SM_GroveGrass.fbx)　[Blender 轮廓检查](Check.png)　[近景叶片和白花](CheckBush.png)

三件原创静态网格都以根部地面中央为原点，Z 轴朝上。每件仅一个材质槽。叶片、树枝和花瓣都有实际几何体。树干从下部根张过渡到主枝，15 组错层的骨架枝形成宽冠。叶片按丛与朝向成组，法线随叶群中心向外弯。层次由叶群位置、局部起伏、开敞程度和朝光面共同决定。

| 对象 | 原点到顶部 | 埋根深度 | 水平范围 | 三角面 | 建议布局 |
| --- | ---: | ---: | ---: | ---: | --- |
| SM_GroveTree | 600 cm | 7.12 cm | 485 × 470 cm | 29,708 | 路侧间距 6.2–9.6 m，绕 Z 轴错开朝向 |
| SM_GroveBush | 90 cm | 3.61 cm | 188 × 146 cm | 17,396 | 绿篱中心间距 1.0–1.45 m，靠路一侧小幅错位 |
| SM_GroveGrass | 45 cm | 0.82 cm | 116 × 97 cm | 1,594 | 花坛边缘与灌木根下，高度和朝向略微变化 |

灌木为近景单独塑形。2,142 片叶子各由 8 个三角形组成，沿叶脉布置三对轮廓点，叶尖略下垂，中央有浅弧，叶柄到叶尖的色阶从冷青暗部向黄绿过渡。7 丛低枝补充株体下层。白花有 77 片宽瓣，最宽处更靠近花瓣外缘。行道树保留原先的轻量网格。Blender 重导记录如下。树、灌木、草的顶点数分别为 55,420、19,428、1,736，三者均通过材质槽、部位编码、自定义法线和无零面积面片检查。

数值来自 Blender 5.2 以米制重新导入后的结果。FBX 导出时单位为厘米，UE 导入缩放为 1 并启用单位转换。每件仅 UV0 一套数据，自定义法线已写入，导入时选择 Import Normals。模型含地下部分，因此包围盒总高略大于种植高度。没有树木和花草碰撞体，交互区域如需阻挡请单配树干简化碰撞。

## UE 调用

[安装脚本](Grove.py) 复用上一级的 [materials.py](../materials.py)。将 Pipeline 加到 Python 搜索路径后，在本地 UE 编辑器的 Python 中调用。脚本只创建材质、实例和网格，种植位置由关卡脚本控制。

```python
import Grove
plants = Grove.build()
tree_mesh, tree_material = plants['Tree']
bush_mesh, bush_material = plants['Bush']
grass_mesh, grass_material = plants['Grass']
```

资产目录为 `/Game/Coast11/`，父材质 M_Grove，三个材质实例为 MI_GroveTree、MI_GroveBush、MI_GroveGrass。支持 ISM。已有模型默认复用，加 `-RefreshGrove` 可重导 FBX。每次执行都会更新父材质、三个实例及静态网格首槽。手调版本请先另存。

## 着色和风动

[Canopy.ush](Canopy.ush) 使用 UV0 的 U 区间划分部位和同组深浅。按 UE 的坐标约定，`floor(U × 8)` 的 0–4 对应枝干、树叶、草叶及花杆、淡色花瓣、金色花心。U 的区间内部存在连续色阶，V 保存随高度逐渐增加的弯曲权重。重展 UV 将丢失部位和风动控制。

- Shade、Midtone、Spring 控制冷青内层、青绿中层和黄绿新梢。Bark 控制枝干色，枝条使用三维坐标添加淡纹。
- 叶片采用双面植被材质和折弯的成簇法线，Through 控制透光，SkyFill 为朝天叶片补少量光。树枝不使用透光。几何本身不依赖透明剪裁。
- WindCM 控制风动范围，树木、灌木、草丛分别为 3.2、1.54、1.83 cm 的基准幅度。阵风和涟漪叠加后瞬时位移可稍大。Ripple 控制短波微动，根部权重接近零。相位随世界坐标和场景统一的 Pulse 参数变化，不要求每株单独维护计时器。
- 实景使用时应核对 ISM 的风动、虚拟阴影贴图、远景叶片闪烁和密集种植的性能。批量风动可能增加阴影缓存失效。当前网格只有一级，远处成排使用时可另外制作简化 LOD。

## 在 Blender 中重建与复核

在本目录使用 Blender 5.2 后台执行。第一条命令用固定随机种子重建并覆盖三个 FBX。第二条只读回模型，检查尺寸、三角面、材质槽、部位编码和自定义法线。第二条加 `-- --preview` 会重建 Check.png 和 CheckBush.png，只用于构图和轮廓检查，颜色为 Blender 内的简化预估。UE 的灯光、材质和风动需在实际关卡中观察。

```powershell
$blender = 'C:/Drives/3DArt/modeling/blender5.2/blender.exe'
& $blender --background --factory-startup --disable-autoexec -t 3 --python-exit-code 5 -P .\grow.py
& $blender --background --factory-startup --disable-autoexec -t 3 --python-exit-code 5 -P .\check.py
```
