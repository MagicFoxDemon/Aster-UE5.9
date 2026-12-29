# Aster 0.4.1　主光阴影合并

[23 组实机对比](Review/index.html)　[龙角阴影](Review/index.html#Twist)　[肩颈](Review/index.html#Arm)　[面部规范](Docs/FaceSpec.html)

双击 `01-Play.cmd` 进入拉塞塔预览。初始角度选取了容易观察龙角投影的右后光，供复现相近问题。工程与 0.4 各自独立。Windows、UE 5.9.0、DX12 SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。

| 键 | 效果 |
| --- | --- |
| B | 交替看 0.4 的投影叠乘和 0.4.1 的阴影合并。使用同一个头发模型与 0.4 透眉材质 |
| J | 只关闭角色定向光里的实际投影贡献，再按一次返回融合。脸的 SDF、刘海贴图影和环境仍保留 |
| P、R | 返回龙角测试机位，或复位到该位置并开启阴影融合 |
| Q / E、上下方向键、左右方向键 | 转动太阳、改变太阳高度、环绕角色 |
| H、T、Y | 开关刘海贴图影、透眉和发丝高光 |

## 实现

原版先按角色朝向决定阴影颜色，随后在延迟光照累积时又乘上投影。新版统一用受光量表述，0 表示完全处于阴影，1 表示全亮。

```hlsl
float light = min(shapeLight, castVisibility);
```

计算脸部时还要与 `1 - fringeCoverage` 取最小值。两份相同的半影重合不会产生更深的第三种颜色。头发旧版的两个背光档位合并成同一个粉色暗部。各材质保留各自的明暗配色。金属受光面保留镜面响应，靠近暗面时压低直射高光。原画色差、头发反光、AO、Lumen 和其它局部光仍可产生细节变化。

- [AsterLighting.ush](UE/Engine/Shaders/Private/AsterLighting.ush) 中的 AsterJoinedSun 负责合并和上色。头发用 197 标记，脸与眼用 185，身体、衣装等旧通道使用 173。保留头发的 B 通道供眉眼覆盖使用。
- [DeferredLightingCommon.ush](UE/Engine/Shaders/Private/DeferredLightingCommon.ush) 让完全遮挡的角色像素也进入该着色分支。只对合并完成的直射光取消末端二次衰减。保留原始 Shadow、SurfaceShadow 输出和普通世界材质的逻辑。
- [Silk.ush](Pipeline/Silk.ush) 和 [PetalFace.ush](Pipeline/PetalFace.ush) 在新模式下取消提前压暗底色。原来的 FringeTint 和 Waterline 仅供旧版对照。新版以 FringeDepth 和 FringeSoftness 控制发影的覆盖和软硬，暗面色调统一由主光着色器设定。
- [相机与采集逻辑](Aster/Source/Aster/Aster.cpp) 使用视图 UserFlags 的位 20 和 21。两位均关闭时默认融合，位 20 对照旧版，位 21 检查实际投影贡献。接入其它项目时确认两位无冲突。
- 适用范围为这套开发工程中有 Aster 标记的定向光材质。场景建筑、局部点光、聚光灯使用原路径。未改变世界投影或把所有环境色强制拉平。当前为单主光验证，未覆盖多个定向光、移动端和打包版。

## 验证与复现

[检查记录](Review/verify.json) 含 69 张实机图的 SHA-256、差异计数和采样值。`Twist` 在 2560 × 1440 原图上以左上角为原点，每处取 11 × 11 像素。比较带投影的融合图与只关真实投影的图，单位为每个 RGB 通道的平均绝对差，范围 0–255。

| 采样中心 | 位置 | 平均差 |
| --- | --- | --- |
| 1277, 250 | 发顶已有暗面 | 0.32 |
| 1398, 456 | 中间发束的暗面 | 0.30 |
| 1480, 530 | 眉上发束的暗面 | 0.29 |
| 1580, 558 | 投影落在受光侧 | 22.12 |

近零的变化表示暗面内几乎没有再次变暗。受光侧仍然有正常投影。采样结果只说明所选位置。另用 65,536 种数值组合检查最小值函数的端点、单调性与重复遮挡。

`00-Build.cmd` 同步项目着色器并编译项目模块。引擎着色器修改后运行 `07-SyncShaders.cmd`，重新启动预览。材料源码变化后用 `10-ShadowLab.cmd` 更新两处 Custom 节点。它会改写该工程副本的两个父材质。重新拍照用 `03-Capture.cmd`，输出至 Aster/Saved/Aster。Tools/review.py 会比较并保护现有 Review 下的图像。开发版继续使用同级 UE_5.9 和 Aster59/BuildTools/AutoSDK。引擎补丁基于 0.4 的 945fa1fbc，独立补丁只包含两个引擎着色器改动。
