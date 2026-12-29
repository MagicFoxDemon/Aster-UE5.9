# Aster 0.8 · 拉塞塔龙尾鳞片与腹甲

`ScaleField.png` 是 LD_Scales 的 UV0 数据图，规格为 4096 × 1024 RGBA8。使用线性采样、BC7、Clamp 和平均 mip，关闭 sRGB 与预乘，保留 Alpha。原彩色贴图和 PSD 不变。几何 AO 由同级 `Geometry/ScalesAO.png` 提供。

|通道|数据|读取方式|
|---|---|---|
|RG|随蒙皮切线旋转的微法线，+U 指向尾尖，+V 沿 PNG 向下|取 `xy = RG * 2 - 1`，再用 `sqrt(saturate(1 - dot(xy, xy)))` 重建 Z。保留绿色通道方向。|
|B|每片鳞或每段腹甲共享的稳定数值|以 0.5 为中点，适合微调粗糙度和高光宽度。缝隙及端盖处逐渐回到中值。|
|A|鳞面内侧为 1/255，向缝中心渐变到 102/255。腹甲内侧为 255/255，向缝中心渐变到 153/255|用 `A > .5` 区分腹甲，或用 `smoothstep(.4, .6, A)` 混合。取缝隙遮罩可用 `saturate((min(A, 1-A)*255-1)/101)`。|

A 最小值固定为 1/255，避免 PNG 导入时把鳞面当成全透明像素并覆盖其中的有效 RGB。只在红鳞、金腹交界的抗锯齿边缘允许 A 在 0.4 与 0.6 之间。细缝控制高光，在远景减弱，避免重新乘暗底色。

## 数据来源与验证

- 从 `LD_Scales.psd` 的「01 固有色」提取腹甲实际边界。背部 UV 切缝位于 V=10/1024 与 1014/1024，腹甲位于 V=0.5 两侧。上缘在第 347 至 355 行之间变化，下缘对称。分区跟随原绘制边界。
- 「03 节理暗边」给出凹槽，「04 纹样与刻线」给出向尾尖错开的鳞缘。用连通域划分鳞面，合并跨越背缝的同一片鳞，合计 374 个鳞格、21 段腹甲。沿 UV0 三角形测得的纵横长度比校正梯度方向，防止尾部收细后浮雕方向失真。微法线 XY 的最大长度约为 0.169，腹甲约为 0.122。
- 源图 4,194,304 个像素按 `A > .5` 解码，与固有色分区一致。背缝两侧的 RGBA 完全一致，A=0 的像素数为零。以上检查针对压缩前的源数据。离线两次生成的文件哈希一致。

## 复现

在本目录下执行。脚本只读取原文件，示例另存到临时目录。省略 `--out` 时会更新脚本旁的 `ScaleField.png`。

```powershell
$source = 'C:\Drives\3DArt\三维美术资产\角色模型\拉塞塔\龙翼直尾精修版\Paint\LD_Scales.psd'
$output = Join-Path $env:TEMP 'LasetaScaleField.png'
& 'C:\Drives\UE\Aster59\Tools\.checks\Scripts\python.exe' -B .\bake.py --psd $source --out $output
if ($LASTEXITCODE) { throw '鳞片数据生成失败' }
Get-FileHash -LiteralPath $output -Algorithm SHA256
```

本机使用 NumPy 2.5.5 与 Pillow 13.0.0。读取器按该版原始 PSD 的图层顺序、8 位 RGB 及 ZIP 压缩方式编写。更换网格、UV、图层或文件编码后，需要重新核对输入通道、纵横长度比与鳞格数量。

|文件|SHA-256|
|---|---|
|LD_Scales.psd|`B9DE23A6552A4FDAAA8043290DC85E1D5A432A1BCD96B126175417BF971D7E69`|
|ScaleField.png|`3AB3FCA231DD196849F36F6D84286B4651A08D49A9934AD4305EDFCCA467C774`|
