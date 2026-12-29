# Aster 0.2 · Unreal Engine 5.9.0

**[打开本地实机对比](Review/index.html)**　·　[着色器与构建说明](Tools/notes.md)　·　[编辑器回读](Review/Stats/editor.json)　·　[三轮实测](Review/Stats/summary.json)

在 Windows 上使用安装版 UE 5.9.0 和项目级着色器映射。Epic 原版与 Aster 使用同一份 UnrealEditor.exe。只有加载 Aster 项目时才注册这套私有着色器路径。5.7.4 和 Aster57 位于独立目录。

## 打开工程

| 本地启动器 | 功能 |
|---|---|
| [01-Play.cmd](01-Play.cmd) | 1600 × 900 交互预览。先按 2 看脸，再用 Q、E 移动侧光 |
| [02-Editor.cmd](02-Editor.cmd) | 打开 5.9 工程和临海天台关卡。可调整材质实例、太阳、后处理和相机 |
| [06-Stock.cmd](06-Stock.cmd) | 使用相同关卡和材质，完全跳过 Aster 着色器映射，检查原版引擎的画面 |
| [00-Build.cmd](00-Build.cmd) | 同步着色器并增量构建项目。修改项目 C++ 后，在关闭编辑器的状态下运行 |

使用启动器可以固定 5.9 路径和编译工具链，无需改变系统的 .uproject 文件关联。预编译引擎位于 `C:\Drives\UE\UE_5.9`，源码位于 `C:\Drives\UE\Aster59\UE`。首次启动和更换 GPU 驱动后可能需要重新编译着色器。

| 按键 | 行为 |
|---|---|
| 1 / 2 / 3 | 全身 / 人像 / 环境 |
| 4 | 旁路或恢复自定义直接光照 |
| 5 | 低角度日落，配合机位 3 观察长投影和地面反射 |
| 6 | 同一灯光下比较脸部 SDF 和法线明暗，须启用 Aster |
| Q / E，↑ / ↓ | 调太阳方位和高度 |
| ← / → | 绕角色看当前机位 |
| R | 恢复晴天主光和着色开关，保留相机位置 |
| Alt + F4 | 退出独立预览 |

## 修改自己的光照模型

1. 先在 `Aster/Content/Laseta/Materials` 的 MI 实例调色。Region 的 0–6 依次表示脸、皮肤、头发、金属、眼睛与五官、衣物、鳞片与翅膀。ToonWeight 控制角色直接光混合程度，金属保留较大的物理高光比例。脸部可调 Feather、LightBias、UseSDF，校准时观察头部朝向与鼻尖阴影。
2. 写光照代码时编辑 [Git 工作树的 AsterLighting.ush](UE/Engine/Shaders/Private/AsterLighting.ush)。需要调整调用位置时看 [DeferredLightingCommon.ush](UE/Engine/Shaders/Private/DeferredLightingCommon.ush)。ShaderMirror 是可重新生成的工作目录，直接编辑会与同步记录冲突。
3. 只改这两份着色器后，运行 [07-SyncShaders.cmd](07-SyncShaders.cmd)。回到编辑器控制台执行 `recompileshaders changed`，也可以重启。通常无需编译引擎或项目 C++。新增文件或修改其他引擎着色器时，要同步扩展 Tools/sync_shaders.py 中的覆盖列表。
4. 若将来要改原生 Renderer C++、增设 GBuffer 数据或新建原生渲染通道，再使用 Git 工作树完成源码版依赖同步并首次构建 Win64 Editor。目前以两个着色器文件的[本地补丁](Patches/0001-Add-opt-in-Aster-character-lighting-to-UE-5.9.0-desk.patch)保存改动，便于移植。未发布远程 fork。

## 5.9.0 实机观察

![拉塞塔半身实机截图](Review/Images/Portrait.png)

![日落与 Lumen 反射](Review/Images/Dusk.png)

拉塞塔使用单个骨骼网格组件、15 个材质分区和 24 个形态键。保留 A Pose、SDF 及前版脸部投影规则。脸、鼻尖和五官接收环境投影，但不单独投影，减少自阴影对 SDF 的干扰。颈部遮挡会相应减弱。场景使用经典延迟渲染，Substrate 关闭，VSM、TSR、软件 Lumen 全局光照和反射开启。预览保留手绘纹理，未加额外整身轮廓层。

本次用 [03-Capture.cmd](03-Capture.cmd) 在项目中拍摄 9 个 1080p 画面，另以官方着色器运行同一地图。对比页中的“原版对照”完全跳过项目映射，“旁路”仅关闭额外直接光。5.7.4 对照来自之前的同一测试关卡。另有 [05-Audit.cmd](05-Audit.cmd) 独立重开地图，检查材质、投影、相机、形态键和渲染开关。未对完整动画、打包游戏、硬件光追和移动平台做验证。

## 性能记录

Win11 · RTX 5080 · 1920 × 1080 · 屏幕百分比 100% · VSync 关闭。三次独立启动 [04-Bench.cmd](04-Bench.cmd)，每轮按 Aster、旁路、旁路、Aster 四段采集。每段跳过前 120 帧，记录随后 240 帧。以下指标来自整帧 RHI，包含环境、阴影和后处理。

| 条件 | 样本 | GPU 中位数 | GPU P95 | 绘制调用中位数 |
|---|---:|---:|---:|---:|
| Aster 5.9 | 1,440 | 4.71 ms | 5.35 ms | 146 |
| 同工程旁路 | 1,440 | 4.70 ms | 5.29 ms | 146 |

GPU 中位数相差约 0.019 ms，低于本次轮次间波动。旁路仍包括 SDF 采样和材质编码，所以该差值不能当作整个动漫渲染流程的成本。原始多层方案没有同场测量。跨版本的 GPU 指标还会受缓存、引擎默认设置和其他应用负载影响。

[采样 1](Review/Stats/run1.csv)　[采样 2](Review/Stats/run2.csv)　[采样 3](Review/Stats/run3.csv)　[画面差异记录](Review/Stats/difference.json)　[首次构建日志](Logs/first-build.log)

Review 保留本次验证快照。平时重复截图和性能测试会写入 `Aster/Saved/Aster`，不会自动更新上述汇总。
