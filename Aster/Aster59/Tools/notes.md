# 5.9.0 源码与预编译编辑器的分工

## 本机布置

- `../UE` 是从 [Epic 公开发行标签](https://github.com/UnrealEngine/UnrealEngine/releases/tag/5.9.0-release)浅克隆的源码仓库，远程名为 upstream，本地开发分支为 aster/5.9.0。基线是 `3eff67728`，Aster 光照提交为 `adb44311a`。可以用 `git -C UE diff 5.9.0-release..HEAD` 看完整改动。没有创建远程 fork 或推送源码。
- `../../UE_5.9` 是官方 Windows 预编译版。项目从这里复用 UnrealEditor、Renderer、ShaderCompileWorker、UnrealBuildTool 和运行依赖。启动器安装的着色器不需要替换。
- `../Aster` 是项目副本。只迁移内容、配置和项目源代码，保留原 5.7 版本。5.9 的资产另行保存，避免用新版编辑器重存原工程的包。
- `../BuildTools/AutoSDK` 是从本机 Visual Studio 已安装目录的微软组件清单定位并经 SHA-256 校验的 MSVC 14.50 x64 工具链。只在启动和构建脚本内设置 UE_SDKS_ROOT。目录族号 14.50.35717 下的编译器实际版本是 14.50.35739。本机默认 MSVC 14.51 在 [UE 5.9 工具链规则](https://github.com/UnrealEngine/UnrealEngine/blob/5.9.0-release/Engine/Config/Windows/Windows_SDK.json) 中属于不支持的版本。
- `../Reference57` 是前版截图与测量，用于核对跨版本差异。5.9 的输出保存在单独的 Review 和 Aster/Saved 目录。

## 两个着色器文件

[DeferredLightingCommon.ush](../UE/Engine/Shaders/Private/DeferredLightingCommon.ush) 的新调用点在 AccumulateDynamicLighting 内，位于直接光求值之后、光源强度缩放和阴影累计之前。5.9.0 的透射缩放也保留了。仅在桌面经典路径中，对携带 Aster 标记的 Cloth 分区应用定向光调整。其余模型、局部光和 Lumen 的间接光与反射流程保留原算法。

[AsterLighting.ush](../UE/Engine/Shaders/Private/AsterLighting.ush) 控制分层、阴影色、发束高光、边缘光及金属 PBR 混合。Fuzz Color 借用经典 GBuffer 的 RGB 通道，材质内做平方以匹配 UE 的开方编码。量化后使用 R=173、G=19+31×Region、B 为风格权重或脸部受光、A=0。普通 Cloth 需要避开这些保留组合。脸部距离场仍由材质读取，头骨朝向由每个角色的自定义图元数据传入。

项目在 PostConfigInit 载入 [AsterShaderMount](../Aster/Source/AsterShaderMount/AsterShaderMount.cpp)。UE 的 [GetShaderSourceFilePath](https://github.com/UnrealEngine/UnrealEngine/blob/5.9.0-release/Engine/Source/Runtime/RenderCore/Private/ShaderCore.cpp#L2372) 从最具体的虚拟目录向上查找，因而本项目可以针对 /Engine/Private 使用独立路径。目录里包含发行版相同版本的其余私有着色器，避免只有两份覆盖文件而找不到依赖。运行时确认映射后会在日志留下 ASTER_SHADER_MOUNT_OK。

## 修改后编译什么

| 改动 | 所需操作 |
|---|---|
| 材质实例标量、颜色、纹理 | 在编辑器调节。改变静态开关可能新增着色器排列 |
| 这两个引擎着色器 | 在 Git 工作树编辑，运行 `python Tools\sync_shaders.py`。同步后在 UE 控制台运行 `recompileshaders changed`，或重启。公共头影响的排列可能很多 |
| Aster 项目 C++ 或自定义加载模块 | 关闭预览与编辑器，运行 `00-Build.cmd`。只构建项目及必要目标，附带 -NoEngineChanges |
| 新增原生 GBuffer 字段、修改 Renderer 的 C++ 渲染通道、改变运行时着色模型枚举 | 切换至完整的源码构建，先取齐官方依赖，创建 Windows Editor 开发目标。首次要构建编辑器和依赖，之后按改动范围增量编译 |

启动器版与源码版的二进制布局不同。避免向已安装的 Engine 下复制手工编译的单个 Renderer DLL。5.9 工程按指定的编译器环境通过本地脚本构建和启动。当前 Git 树只承担源码开发，尚未下载完整源码构建依赖。

## 官方 Toon 路径

5.9 的源码中确实有 [Substrate Toon BSDF](https://github.com/UnrealEngine/UnrealEngine/blob/5.9.0-release/Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionSubstrate.h#L865) 和 [Toon Profile](https://github.com/UnrealEngine/UnrealEngine/blob/5.9.0-release/Engine/Source/Runtime/Engine/Classes/Engine/ToonProfile.h)。前者标为 Experimental。[RenderUtils.cpp](https://github.com/UnrealEngine/UnrealEngine/blob/5.9.0-release/Engine/Source/Runtime/RenderCore/Private/RenderUtils.cpp#L2383) 中的 ToonGIReflection 和 ToonUnifiedDiffuse 均为只读选项，默认值为 0。

当前项目保持原有经典 GBuffer 和独立 SDF 控制，避免同时改变材质体系和引擎版本。评估官方 Toon BSDF 时应另开测试分支，对比同场主光、点光、Lumen、打包结果和 GPU 开销。[Epic 的 Substrate 迁移说明](https://dev.epicgames.com/documentation/unreal-engine/overview-of-substrate-materials-in-unreal-engine?application_version=5.9) 提醒，显式转换后的材质不能自动转回。

本地编辑器的编译与着色器机制可参考 [着色器开发文档](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine) 和 [从源码构建编辑器](https://dev.epicgames.com/documentation/unreal-engine/building-unreal-engine-from-source?application_version=5.9)。
