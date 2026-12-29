# Aster 0.12 · 海岸余晖

[当前版本运行说明](Aster12/README.md) · [后期规范](Aster12/Docs/PostSpec.md) · [20 秒前后对比](Aster12/Review/Laseta-Afterlight12.mp4)

0.12 使用 Aster/Aster12。运行时保持主光、Lumen 间接光与曝光一致，按 B 对比两版后期。以下保留 0.11.1 基线和历史工程的使用方法。

# Aster 0.11.1 · 角色渲染与海岸光照

**Aster 是独立维护的 Unreal Engine 修改分支。** 引擎及其修改仅按 [Unreal Engine EULA](../LICENSE.txt) 授权使用。工程基于 Epic 5.9.0，适用 Windows DX12、SM6、经典延迟渲染、软件 Lumen 和 VSM。

[调研报告](Aster59/ArtDirection/Aster-Study.pdf) · [调研来源](Aster59/ArtDirection/Sources.csv) · [实验记录](Aster59/ArtDirection/Trials.csv) · [制作规范](Aster111/Docs/index.md) · [当前测试工程](Aster111/README.md) · [对比视频](Aster111/Review/Laseta-Light111.mp4)

[11 个场景的在线对比与验证](Review.md) · [可编辑模型 FBX](Aster59/Pipeline/Import/Laseta_A.fbx) · [原始贴图](Aster59/Pipeline/Import/Textures) · [UE 材质与模型](Aster111/Aster/Content)

## 下载与运行

仓库包含引擎历史。要使用安装版编辑器运行最新示例，可在短路径下使用 Git 进行稀疏检出。保留 Git 元数据和下列基线对象，项目同步时要比较上游文件。

```powershell
git clone --filter=blob:none --sparse --single-branch --branch aster/0.11.1-light https://github.com/MagicFoxDemon/Aster-UE5.9.git
Set-Location Aster-UE5.9
git sparse-checkout set Aster/Aster111 Aster/Aster59/ArtDirection Engine/Shaders/Private
git rev-parse HEAD
git merge-base --is-ancestor 3eff67728f3af055923319b71972e86b39cc77bd HEAD
```

运行示例使用官方 Windows 版 UE 5.9.0、Windows SDK、UE 支持的 Visual Studio C++ 工具链和 Python 3.12。仅需看实拍时，直接用浏览器打开 `Aster/Aster111/Review/index.html`。为避免工具版本冲突，请使用单独的 Python 环境。

```powershell
Set-Location Aster/Aster111
$env:ASTER_UE59 = 'C:\Program Files\Epic Games\UE_5.9'
python -m pip install numpy Pillow imageio-ffmpeg
.\00-Build.cmd
.\05-Audit.cmd
.\01-Play.cmd
```

首次同步时，Git 可能需要联网读取官方标签的对象。离线工作前请先完成一次同步。把 ASTER_UE59 换成包含 Engine 子目录的实际安装路径。项目在本地生成被忽略的 ShaderMirror，复用官方编辑器。开发机的 UE_SDKS_ROOT 可通过本机环境指定。完整源码构建按[上游构建文档](../README.md)准备依赖，避免将安装版引擎与自编译编辑器的模块混用。源码版的独立分支标识位于编辑器标题与启动日志中。

## 默认验收

在 0.11.1 工程内用 B 切换着色版本，V 切换机位，空格切场景，C 单独切换太阳投影。比较时先锁定机位和曝光。检查屋檐走过暗发是否重复变暗，彩墙是否染脏脸，关闭光源后鼻尖和眼睛是否仍发亮。所有新资产遵循[环境光规范](Aster111/Docs/LightSpec.md)和[主光与 AO 规范](Aster111/Docs/ShadowStandard.md)。

## 历史工程与资料

| 目录 | 内容 |
|---|---|
| [Aster57](Aster57/Pipeline/Design.md) · [Aster59](Aster59/Tools/notes.md) | 5.7 管线选型、5.9 迁移、调研、原始角色导入与贴图 |
| [Aster03](Aster03/README.md) · [Aster04](Aster04/README.md) · [Aster041](Aster041/README.md) | 面部、眼睛、前发透显与单层受影 |
| [Aster05](Aster05/README.md) · [Aster051](Aster051/README.md) | 皮肤、AO 烘焙与对照 |
| [Aster06](Aster06/README.md) · [Aster07](Aster07/README.md) · [Aster08](Aster08/README.md) | 衣装与饰品、龙翼、角、尾部 |
| [Aster09](Aster09/README.md) · [AsterToneLab](AsterToneLab/README.md) | 可变线宽描边与后期实验 |
| [Aster10](Aster10/README.md) · [Aster11](Aster11/README.md) | 动态天空与海岸材质 |
| [Aster111](Aster111/README.md) | 当前运行版本与六类光照、十一景对照 |

历史项目是制作记录。查看旧版时将相应目录加入稀疏检出。其启动器和烘焙脚本会引用原工作机路径、原始 Blender 工程或当时的工具链，重新生成前应核对输入与输出。旧补丁已按提交顺序合入引擎，不要在当前分支上重复应用。成品工程包含可编辑的 UE 网格、材质、贴图及地图。只需重放与审查画面时，无需重新烘焙角色。

## 重建素材

FBX 和贴图是 UE 导入数据，历史工序中引用的外部 Blender 工程与分层 PSD 未随引擎上传。离线重烘时按各部件的 README 准备 Blender、Embree、MSVC 和源文件。各脚本的 --help 列出可覆盖的输入路径。视频脚本还会读取 Windows 微软雅黑字体 msyh.ttc 和 msyhbd.ttc。仅打开现成项目、播放对比或查看报告无需这些重烘依赖。
