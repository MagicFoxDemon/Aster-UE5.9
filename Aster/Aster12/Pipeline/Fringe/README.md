# 拉塞塔 Aster 0.3 刘海投影

数据来自「龙翼直尾精修版 / Laseta.blend」的静止形态，读取世界空间顶点位置及 UV0。已有颜色贴图没有参与生成。下列纹理为 2048 × 2048 线性数据，请关闭 sRGB。

| 文件 | 用途 |
|---|---|
| BangCaster.png | LH_Hair 的单通道分区。白色是 21 件指定刘海、贴脸碎发和前侧发。黑色是另外 67 件头发和角，具体分区见 sections.json。每个分区整块 UV 包围盒均检查过，边缘外扩 4 像素。建议用 Shadow Pass Switch 让可见路径遮罩为 1，投影路径为 1 减该图的 R 通道。注意 VSM、缓存、远距离的 mip 和材质遮罩成本。 |
| LS_Bangs03.png | LS_Face 静态覆盖度版本。RGB 分别表示光来自正面观察的左、中、右。直接插值是柔和半影。 |
| LS_Bangs03_SDF.png | LS_Face 有符号距离版本。对插值结果再做 smoothstep，有利于光源转动时保持一条连续边界。与上一个版本二选一。 |
| Inspect.png | 原始左右极值与中间方向的正交几何检查图，眼窝留空。 |
| InspectHalfSDF.png | 距离版本在左右各 50% 和正面的几何检查图。检查图都用加深的色块增强可见度，并非引擎实机画面。 |

## 当前默认值

拉塞塔的 `MI_AO_Petal` 使用 `FringeShadowDepth = 1.15`，让已经背光的额头仍能看见刘海轮廓。调回 1.00 可关闭这段暗端延伸。原有覆盖强度 `FringeDepth = 0.80`、高度 0.0045 和柔边 0.081 保持不变。主光合并后的可见度仍取最小值，只在刘海覆盖的暗部调整一次同色明度。详见[面部材质](../AO/PetalAO.ush)、[主光规范](../../Docs/ShadowStandard.md)与[九组实拍](../../Review/Fringe/README.md)。

## 采样约定

只在脸部材质使用原始 UV0，无须镜像。DirToLight 从脸部指向光源，HeadRight 为正面观察时朝向画面右方、脸部 U 轴增加的方向。脸部形体 SDF 与本图含义不同，二者分开控制。

```hlsl
float q = clamp(dot(normalize(DirToLight), normalize(HeadRight)) * 1.25, -1.0, 1.0);
float field = lerp(Bangs.g, q < 0 ? Bangs.r : Bangs.b, abs(q));
// Only for LS_Bangs03_SDF. For LS_Bangs03 use field directly.
float width = max(0.025, FringeSoftness) + min(0.04, fwidth(field) * 0.45);
float coverage = smoothstep(0.5 - width, 0.5 + width, field);
// The face material combines coverage with the head-space light response.
```

投影对照明方向做了美术压缩。按适当距离保护下眼睑、鼻尖和脸下半部。三方向取样适合前侧及上方的主光，可随太阳仰角和背光程度衰减。此图跟随头部 UV，单根发丝物理摆动、极端表情及大范围刘海改造不会实时重新投影。刘海沿用面部暗色，不要在已有阴影上重复叠乘。纯黑与满白在距离版本中对应边界外、内至少 40 个纹素。

## 复现

Blender 5.2 后台打开源模型，禁用自动执行，运行 export_data.py 即可在脚本目录生成 mesh_data.npz，过程只读取模型。普通 Python 环境安装 NumPy 和 Pillow 后依次运行 caster.py、bake.py、sdf.py。bake.py 使用 9 像素/毫米的三方向深度投影，sdf.py 用近似八邻域距离编码。
