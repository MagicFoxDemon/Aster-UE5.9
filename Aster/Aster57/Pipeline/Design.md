# Aster 0.1 的着色路径

## 选择依据

Epic 的[着色模型列表](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine)列出了通用 PBR、皮肤、眼睛、毛发、布料等模型。这台机器的 5.7.4 里没有能直接选择、同时提供脸部 SDF 和动漫分区控制的 Toon Lit。UE 仍能通过材质、自定义代码与引擎扩展实现卡通效果。[UE 5.7 发布说明](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-7-release-notes?application_version=5.7)把 Substrate 设为默认。本原型只在 Aster 测试工程中关闭 Substrate，使用经典桌面延迟路径。其他工程继续用各自的配置。

| 一手资料 | 借鉴点和取舍 |
|---|---|
| [MooaToon 的光照控制文档](https://mooatoon.com/en/docs/Tutorial/ControlLightingOfCharactersAndScenes)及[项目仓库](https://github.com/JasonMa0012/MooaToon) | 重点研究角色明暗分层和场景 GI 的独立控制。这里用程序化渐变处理主光，保留场景间接光，未移植其全局 Ramp 图集和多光源系统 |
| [Envieous 的 UE5 自定义着色模型](https://forums.unrealengine.com/t/ue5-anime-toon-cel-shading-model-works-with-launcher-engine-versions/544226) | 证明安装版能通过编辑引擎着色器扩展光照。该方案复用 Clear Coat，本工程用带特定标记的 Cloth 数据，保留场景的 Clear Coat |
| [UE_CelLit](https://github.com/shjh3117/UE_CelLit) | 美术问题拆分得很清楚，尤其是脸部自阴影和头发投影。作者把 Lumen GI 和反射列为不同支持项，这里也分别测试。未集成其源码或专用头发投影算法 |
| [Anime_Toon](https://github.com/Wasser9/Anime_Toon) | 参考可参数化的主材质、克制的高光和轻量调参方式。轮廓用表面内侧受光边缘和原有手绘线条表现 |
| [Epic 与《鸣潮》团队的访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves?lang=zh-CN) | 时间、天气和角色亮度需要联合设计。原型把云形数据同着色分开，按太阳方向更新亮度和日暮色调。后续再制作按时段的角色曝光曲线 |
| [《终末地》主创访谈](https://www.gcores.com/articles/207170)和[Apple 技术访谈](https://developer.apple.com/cn/news/?id=cpt08xv8) | 参考手绘特征与写实材质感的组合。团队基于 Unity 自研管线，在此只作美术方向参考 |

没有把第三方示例工程、游戏资产或其着色代码复制进来。Epic 私有仓库的两次只读访问检查都返回了 404，本版沿用机器上已有的引擎二进制和本地着色器源文件。完整源码的获取方式见 [Epic 说明](https://www.unrealengine.com/ue-on-github?lang=zh-CN)。

## 引擎改动

- 独立副本锁定 5.7.4 CL 51494982。[install.py](install.py) 核对版本、原文件哈希与挂接位置，在 Engine/Shaders/Private/DeferredLightingCommon.ush 引入 [AsterLighting.ush](AsterLighting.ush)，在标准桌面延迟直射光累计前调用 AsterSun。修改光照函数后可以在引擎关闭时运行一次该脚本同步到副本。切换小版本时应重新阅读插入点，避免直接沿用旧位置。
- 沿用原渲染目标、阴影可见性和灯光强度缩放。AsterSun 只处理带约定标记的 Cloth 定向光，点光和聚光、环境 PBR、天空捕获和 Lumen 算法都保留原实现。适用于一盏 Atmosphere Sun Light 0 做主光。多个平行光会共用同一份脸部可见度，需要独立数据后才能准确分离。
- 这是经典 GBuffer 方案，材质编辑器仍显示 Cloth。Cloth 强度始终连零，避免纤维层和假颜色污染间接光。Fuzz Color 输入预先平方，以匹配当前版本的开方编码。写回的 CustomData 字节为 R=173、G=19+31×Region、B=强度或脸部受光、A=0。原生 Cloth 若恰好使用同样的保留值也会触发，迁移其他项目要先检查。未添加新 MRT、全屏描边或第二个身体组件。
- 表面模型保留原有 GGX。在皮肤上压低高光，在发束上按半角向量塑形，在金属上保留更多原光照。边缘光仅来自可见面内侧，逆光外轮廓线仍需独立设计。为保留手绘底色，主材质有少量 ArtFill，这会影响暗处能量，调夜景时可减小。
- 软件 Lumen 使用场景距离场和屏幕信息。变形角色离开屏幕时，反射中可能缺少细节，不能用这项测试推断硬件光追的表现。参见 [Lumen 技术细节](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine?application_version=5.7)与[性能指南](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine?application_version=5.7)。

## 换角色与材质

1. 在独立副本中新建测试地图，采用一个带材质分区的骨骼网格，检查正面、UV0 和导入法线。当前拉塞塔 FBX 的参考朝向是 UE +Y，Actor 绕 Z 转 −90°，场景中脸朝 +X，模型展示倍率为 1.5。
2. 从 /Game/Aster/M_AsterSurface 创建材质实例，填 Paint、Pigment、Roughness、Metallic、Specular、ArtFill 和 ToonWeight。后者在 0 到 1 间混合标准表面响应和额外的直接光。部位值只用整数。现成实例位于 /Game/Laseta/Materials。
3. 脸用 /Game/Aster/M_AsterFace。换 DistanceField 和 Paint，同时替换主材质里的 LS_FaceMask 采样节点，建议先为新角色复制脸部主材质。遮罩和距离场用线性采样，关闭 sRGB。Feather 和 LightBias 调过渡和偏移，UseSDF 控制法线明暗与查表结果混合。若朝向相反，先检查 U 轴和头骨向量。不同脸型需要对应的 SDF。
4. [项目 C++](../Aster/Source/Aster/Aster.cpp) 在演示关卡按 Hero / Key / View0 至 View2 标签查找对象，用头骨相对初始朝向写入 Custom Primitive Data。16–18 为前向，20–22 为纹理 U 增长方向，24 为关闭角色分支，25 为关闭脸部 SDF。换骨架时要更新头骨名 J_Bip_C_Head 及参考朝向。多角色游戏建议将这组更新逻辑移到每个角色组件，按角色初始参考骨架计算，避免共用全局向量。
5. 单独检查斜侧光、下巴投影、近景高光、顶光和夜景。需要全方向面部光照时，当前水平角单张 SDF 还需扩展俯仰信息。将粗糙度、金属度和发束方向绘成独立蒙版，可以拆开共用贴图里的角和发束。目前主要靠材质槽调节，已经带手绘亮暗的颜色图会限制动态范围。

| Region | 用途 |
|---|---|
| 0 | 脸部专用，B 通道存主光可见度 |
| 1 | 皮肤、鼻尖 |
| 2 | 头发、共用发图的角 |
| 3 | 板甲、金属饰件 |
| 4 | 虹膜、眉睫等脸部部件 |
| 5 | 衣料、皮革 |
| 6 | 翼膜、鳞片、背棘 |

## 文件和版本维护

- [材料节点生成](materials.py)和[面部函数](Face.ush)是已生成资产的来源。材质编辑器里的修改会直接保存在 uasset 中。重新运行生成脚本会重建同名资产并覆盖参数，日常调参直接用材质实例即可。
- [天空函数](Atmosphere/Sky.ush)按视线方向读取 8192 × 1024 的云层数据，结合太阳高度、方位、散射色和远山轮廓着色。[CloudField.cpp](Atmosphere/CloudField.cpp)生成覆盖、上方受光与透光数据。[bake.cmd](Atmosphere/bake.cmd)可在本机重新烘焙，之后在 UE 里重导 AsterCloudField。云形固定，当前不包含实时流体、云投影或完整天气系统。
- 项目源码和启动脚本都在 Aster57 内。修改 C++ 后，在引擎关闭时从 Aster57 目录的 PowerShell 运行下方命令。Epic 首选 14.44 工具链，本机已用 14.51 完成编译。
  
```powershell
& ".\Engine\Build\BatchFiles\Build.bat" AsterEditor Win64 Development "-Project=$PWD\Aster\Aster.uproject" -NoEngineChanges -NoHotReloadFromIDE
```

正式扩展到引擎 C++ 时，优先保留当前分支做画面对照。用独立的材质标识替代保留字节，建立可迁移的角色光照设置资产，再评估 Substrate、受光与投影分离、眼睛和头发专属响应。先用实际项目的角色数、特效和目标设备测量 CPU、GPU 和显存，再决定是否引入额外通道。
