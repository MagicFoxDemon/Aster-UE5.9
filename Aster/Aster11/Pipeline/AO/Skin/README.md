# 拉塞塔 · 皮肤自身 AO

[BodyAO.png](BodyAO.png) 与 [FaceAO.png](FaceAO.png) 均为 UV0、2048 × 2048、单通道 8 位线性可见度。UE 导入关闭 sRGB，白 1 表示无遮挡，黑 0 表示完全遮挡。只用于皮肤，勿将脸部图沿用到独立的眼球、睫毛与口腔材质。AO 不含太阳光向、衣甲、头发、角、翼、尾巴或外部场景。

## 如何得到

- Blender 5.2 读取拉塞塔「龙翼直尾精修版」的中性姿势。只保留 Head 对象中的 LS Face SDF 和 LS Body，排除眼窝回折、唇内和鼻尖墨线等内层。实际参与采样的三角形为头脸 18,604 个、身体 14,094 个。
- 对几何面法线按角度加权，颈缝处共享顶点法线。用 CPU BVH 对头脸三角形作三等分、身体五等分，每个格点按余弦加权半球发射 768 条射线，合计 370,186,752 条。按交点距离平滑衰减，最大距离头部 19 mm、身体 34 mm，颈部渐变。距离按 Blender 原始模型米制尺寸记录。
- 排除左右肢体之间的互遮，手臂和大腿远离肩、髋连接区时不与躯干互投。局部接合处仍保留静止形态的短距接触。抬臂、屈膝与转头后的遮挡变化由运行时光照处理，贴图自身不会随相对距离重算。
- 可见度在细分三角形内插值，按实际图集有效区归一滤波并向外扩边 8 像素。图集的 V 轴按图像向下。62 个颈缝共享点两侧的 8 位采样平均绝对差约 0.52，最大 2。详细统计见 [stats.json](stats.json)。
- 大部分区域本来就接近白色。美术调整用遮蔽量 1−AO 做强度和上限控制，保持主光合并阴影的默认约定。不要对底色、间接光和主光同时重复压暗。

## 重新烘焙

以下命令在 Windows x64 Developer PowerShell 中执行，当前目录设为本文件所在目录。需要 MSVC、支持 AVX2 的 CPU、Python 3、NumPy、Pillow 与 Blender 5.2。输出会更新同名 PNG 与统计文件，先保留手工修订。更换模型需重新校准脚本中的材质和顶点组名、岛位置、世界高度及尺度。

```powershell
$source = (Get-Location).Path
$work = Join-Path $env:TEMP ('LasetaSkinAO-' + [Guid]::NewGuid().ToString('N'))
New-Item -Path $work -ItemType Directory | Out-Null
$blend = 'C:/Drives/3DArt/三维美术资产/角色模型/拉塞塔/龙翼直尾精修版/Laseta.blend'
& 'C:/Drives/3DArt/modeling/blender5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 8 $blend --python-exit-code 1 -P "$source/export_skin.py" -- $work
if ($LASTEXITCODE) { throw 'Blender export failed' }
Push-Location $work
try {
    cl.exe /nologo /EHsc /O2 /fp:fast /std:c++17 /arch:AVX2 /MT /D_CRT_SECURE_NO_WARNINGS /Fe:skin_rays.exe "$source/skin_rays.cpp"
    if ($LASTEXITCODE) { throw 'C++ compile failed' }
    python "$source/skin_map.py" $work 768
    if ($LASTEXITCODE) { throw 'AO calculation failed' }
} finally {
    Pop-Location
}
```
