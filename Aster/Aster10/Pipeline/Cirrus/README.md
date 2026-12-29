# Aster 0.10 · 高空流云

[Cirrus.tga](Cirrus.tga) 是 2048 × 2048 线性 RGBA8 数据图。两轴可平铺，笔触从左向右，也就是沿 +U 展开。用于天空背景的高层卷云和零散中层云块。云的亮度、日照颜色、远近关系和动画速度交给天空材质。

## 通道和取样

| 通道 | 数据 | 起始用法 |
| --- | --- | --- |
| R | 15 组羽丝状卷云。曲线弯度、起笔和收尖长度各不相同，局部断开，云间留下蓝天 | 直接乘 0.45–0.74 作为覆盖率，保留很淡的细丝 |
| G | 16 组独立的小片云。沿风向排列，边缘有滚动和碎屑 | 借用 0.40–0.78 的覆盖率倍数，避免挡住大型云团 |
| B | 低频雾噪声，均值 0.500，标准差 0.160 | 减去 0.5 后调节大范围明暗和通透感 |
| A | 中高频分形噪声，均值 0.500，标准差 0.160 | 减去 0.5 后轻微扰动亮边和细节，避免当作整张图的透明度 |

建议导入时关闭 sRGB，保留 Alpha，选择线性取样、BC7、双轴 Wrap 和普通平均 mip。不做透明像素填色、预乘或法线转换。常规场景可先使用下列 HLSL 取样方式。参数只作为接入参考，实际工程可按景别和主云的摆位调整。

```hlsl
// ray points from the camera into the sky. Units are UV tiles per second.
float2 p = ray.xy / (0.14 + max(0.04, ray.z));
float2 advect = float2(0.0013, 0.00014) * Seconds;
float4 high = Texture2DSample(Cirrus, CirrusSampler,
                             p * 0.14 + float2(0.33, 0.22) - advect);
float4 mid  = Texture2DSample(Cirrus, CirrusSampler,
                             p * 0.22 + float2(0.22, 0.36) - advect * 1.35);
float veil = saturate(high.r * 0.68);
float flock = saturate(mid.g * 0.64);
float coverage = (1.0 - (1.0 - veil) * (1.0 - flock)) * smoothstep(0.01, 0.13, ray.z);
float detail = 0.22 * (high.b - 0.5) + 0.085 * (mid.a - 0.5);
```

在天空上可分别使用两次线性插值绘制远处羽丝及较近的小片云。整层放在主云之后时，上面的覆盖率适合将两者合成一种云色。云层需要分开排序时，各自保留覆盖率。让 Wrap 采样器完成周期寻址可保留跨边界的屏幕导数。若使用经纬全景投影，横向取整数个周期，极点淡出，展开处按连续角度修正 UV 导数。

适合定位的较浓区域包括 R 的 (0.33, 0.22)、(0.63, 0.64)、(0.24, 0.82)，以及 G 的 (0.32, 0.62)、(0.49, 0.14)、(0.22, 0.36)。位置按顶部 V 为 0 读取。

## 生成和复查

[build.py](build.py) 以固定随机种子程序生成，使用周期插值格、跨边界累积的弯曲笔触与云团、局部涡旋和多尺度扰动。无外部图片依赖。首尾两列相距恰好一个纹素，与图内相邻列的距离一致。没有额外复制边界行列。

在本目录用带 NumPy 与 Pillow 的 Python 运行。第一条命令会覆盖同名数据图。如需保留手调版本，可先另存。第二条命令只重算和核对。

```powershell
$python = 'C:/Drives/UE/Aster59/Tools/.checks/Scripts/python.exe'
& $python -B .\build.py
& $python -B .\build.py --check
```

本机 NumPy 2.5.5 与 Pillow 13.0.0 两次独立生成的各通道字节一致。TGA 头、实际 BGRA 顺序、四通道回读和双轴接缝均已核对。R 的均值为 0.062，其中 19.0% 的纹素超过 0.05。G 的均值为 0.111，其中 16.8% 的纹素超过 0.05。两通道相关系数 −0.0394。对 2048² 至 4² 的逐级平均结果检测，跨接缝平均变化与同轴全部相邻变化之比，四通道最高为 1.38。以上数据基于源文件和模拟 mip，未计入引擎压缩。

原始 TGA 的 SHA-256 为 `54f06ca86316e52bb4d8f7fdfccf543129b8cad4d4ffe8171aeb3e757ce87e5e`。
