# Aster 0.3　拉塞塔的脸与眼睛

先打开 [对比页](Review/index.html) 或 [12 秒视频](Review/Laseta-Face03.mp4)。从「刘海投影」开始拖动分界线，可以只比较贴图影。「版本对照」在同一关卡、同一机位下替换四个材质槽。所有图片都出自 UE 5.9.0 的 Terrace 关卡，未做离线补绘。

视频在 0–4 秒环绕并眨眼，4–8 秒固定机位扫光，8–12 秒低角度暖光下闭眼笑。360 帧，1920 × 1080，30 fps。环绕由相机完成。另有 [32 张 2560 × 1440 原图](Review/Images/)。

## 实时查看

双击 `01-Play.cmd` 进入预览，`02-Editor.cmd` 打开编辑器。使用旁边的 `UE_5.9` 和 `Aster59/BuildTools/AutoSDK`。本地的 0.2 工程、Epic 安装目录与角色源文件保持原样。当前为 Windows DX12、SM6、经典延迟渲染与 Lumen 的开发工程。

| 按键 | 功能 |
| --- | --- |
| 空格、← → | 轮换 16 个机位与灯光预设，或手动环绕 |
| Q / E、↑ ↓ | 改变主光方位与高度 |
| 0、7、8、9、5 | 正面、半身、眼部特写、顶光、低角度暖光 |
| 1、2、3 | 全身、人像、环境 |
| B | 切换 0.2 与 0.3 的脸、五官、鼻尖、头发材质 |
| H、I、6 | 分别切换 0.3 的刘海贴图影、眼部细节、面部 SDF |
| 按住 L、M、K、A | 闭眼、闭眼笑、单眼眨眼、元音 A |
| 4、R | 切换 Aster 直射光分支，或复位到正面 |

## 美术调整

打开 `/Game/Face03`。只需调色时直接编辑材质实例。建议先锁住光向，按 H 看刘海，再按 I 看虹膜，最后换到侧光和背光下复查。

| 材质实例 | 可调参数 |
| --- | --- |
| MI_F03_LS_Face | FringeDepth、CastTint 控制投影深浅和颜色。FringeHeight、FringeSoftness 控制贴合和软硬。Rose、Strokes、Highlights、Waterline 控制红晕、细笔触、亮点和眼缘。LightBias、Feather 控制形体影。 |
| MI_F03_LS_Features | IrisLight、IrisThread、CatchLight、Parallax、LashInk 控制虹膜亮弧、纹理、眼神光、视角偏移及眼线。 |
| MI_F03_LS_Nose | Pigment 控制鼻尖暗点。 |
| MI_F03_LH_Hair | 可见发型保留原来的造型与涂色。阴影深度路径使用 BangCaster 选择发片。 |

[脸部代码](Pipeline/PetalFace.ush) 和 [眼部代码](Pipeline/PrismEye.ush) 被 [FaceLab.py](Pipeline/FaceLab.py) 写入材质 Custom 节点，编辑文本后需在 UE Python 中重新执行脚本。重建会改写这份工程里的相关材质和网格槽引用，请先另存手调版本。面部 SDF、刘海影、眼部细节和口型控制使用 Custom Primitive Data，换关卡时一并迁移 [Aster.cpp](Aster/Source/Aster/Aster.cpp) 中的头部坐标、主光与表情更新逻辑。

[刘海投影数据](Pipeline/Fringe/README.md) 从拉塞塔的面部 UV0 和 21 束前发生成。LS_Bangs03_SDF 的 RGB 分别存左、中、右入射时的有符号距离。着色时在头部空间按主光方向混合距离，再整形成一条粉棕色影带。H 仅关掉这层颜色。角色无需叠加第二套网格或透明投影片。其他头发、角和环境保留原有投影路径。

**已知边界**　这 21 束前发在阴影深度路径中也不会单独向其他表面投影。贴图按静止发型烘焙，可以响应光向和头部朝向，无法跟随每一束头发的物理摆动。换发型需重烘。当前验证了 A Pose、表情、机位和光照变化，尚未验证跑动中的发丝物理与远距 LOD。瞳孔保持既有造型，视角变化主要作用在眼内反光。

## 技术与复验

- [AsterLighting.ush](UE/Engine/Shaders/Private/AsterLighting.ush) 使用现有 Cloth 自定义数据传递标记。R8 为 185 时走新版脸部和五官响应，173 保留旧版与身体路径。主光分支降低皮肤和眼睛的高光，保留环境间接光。项目模块挂载独立 ShaderMirror。改动引擎着色器后运行 `07-SyncShaders.cmd` 并重新启动。C++ 的编译入口是 `00-Build.cmd`。
- `03-Capture.cmd` 重新拍摄到 Aster/Saved/Aster。`08-Reel.cmd` 重拍并重新编码预览视频，会更新同名 MP4。`05-Audit.cmd` 可复查 [关卡及网格统计](Review/Stats/editor.json)。本次记录为一个骨骼网格角色、126 根骨骼、15 个分区、24 个形态键。
- `04-Bench.cmd` 测试直射分支开与关。`06-Stock.cmd` 跳过引擎光照覆盖。两者仍使用本项目材质，不代表原版与新版的总耗时差。版本外观请用 B 比较。

## 画法参考

- [lilToon 2.4.1 分层阴影](https://github.com/lilxyzw/lilToon/blob/2.4.1/Assets/lilToon/Shader/Includes/lil_common_frag.hlsl#L917-L1134) 提供分色、边界与柔度控制的参考。Aster 在 UE 中独立实现。
- [Polygon Pictures《Estab Life》](https://cgworld.jp/article/202208-establife.html) 的多方向前发影遮罩启发了实时距离场混合。
- [MONGIL: STAR DIVE 的 Unreal Fest 分享](https://gamemakers.jp/article/2026_11_05_149525/) 启发了随视角变化的眼内反光。
- [《鸣潮》技术分享](https://www.docswell.com/s/EpicGamesJapan/58W89L-UE_UFT2025_KUROGAMES) 与 [HexaDrive 角色渲染分享](https://www.docswell.com/s/EpicGamesJapan/KY83D3-TOONLOOKDEV_UFTOKYO26) 可对照角色与场景的受光关系及面部控影。
