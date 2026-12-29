# Aster 0.6　拉塞塔 · 铠甲、皮革与衣料

[16 秒实机视频](Review/Laseta-Wardrobe06.mp4)　[16 个机位与光向](Review/index.html)　[胸甲三种画法](Review/index.html#Plate/Pbr/New)　[琥珀细节](Review/index.html#Gem/Old/New/detail)　[腰带与裙摆](Review/index.html#Belt/Old/New)

0.6 是 0.5.1 的独立本地开发版本。沿用 UE 5.9.0、Windows DX12、SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。以 0.5.1 综合自身 AO 与主光阴影合并为默认。已写入[角色阴影与 AO 规范](Docs/ShadowStandard.html)。

## 观察顺序

建议从日间半身看起，先看表情是否仍是画面的重心。再比较胸甲从 0.5.1 到基础 PBR 和插画 PBR 的反光、暗面与边缘。最后打开左侧光、右侧光两个固定机位，看亮带在肩甲和扣件上移动。视频每段 4 秒，依次为晨光环绕、上身主光扫过、腰带与裙摆、夕阳下从全身拉近。角色保持穿甲 A Pose，运动来自相机、太阳和表情。

| 观察部位 | 0.6 的处理 |
| --- | --- |
| 银钢 | 粗糙度随原画的表面细节变化。保留 UE 的 GGX 和环境反射，在主光下压缩高光峰值，加入淡蓝天际反光与暖色反弹。阴影偏冷紫，颈部降低细碎纹理密度。 |
| 雕花、扣件 | 降低亮银的粗糙度，让轮廓、铆钉与托座比大甲面更利落。窄边用少量暖金色线条。 |
| 棕皮和靴底 | 降低金属度，在粗糙度和切线法线中表现皮纹，缝线与皮面分色，扣眼和鞋底的反光更弱。 |
| 象牙布 | 低光泽、高粗糙度、掠射绒光，保留原画的褶线与绿色滚边。沿十六个裙褶加一圈细菱纹与绣线。织物与皮纹依屏幕像素覆盖衰减。 |
| 琥珀 | 根据胸针局部 UV、相机和光向模拟内层切面、偏移的聚光弧和表面小亮点。采用不透明材质模拟宝石内部效果，未做实时体积折射。 |

## 调整与切换

双击 `01-Play.cmd`，或用 `02-Editor.cmd` 进入编辑器再 Play。当前版本保留一个骨骼网格，六个衣装材质实例共用 /Game/Wardrobe06/M_Wardrobe。脸、头发、身体、翅膀与尾部保持上版。对比只切换衣装。

| 操作 | 效果 |
| --- | --- |
| B | 0.5.1 原衣装与 0.6 互切 |
| U | 切换基础 PBR 对照，使用新版反照率、法线、粗糙度与金属度，关闭衣装专用主光分支及补色。保留衣装的通用 AO 输入和表面细节 |
| D、C、J | 分别关闭或恢复微细节、衣装 AO、实际主光投影贡献。J 影响全部 Aster 着色区域 |
| V、7、8、9、G | 肩甲胸甲、腰带裙摆、胸针、长靴、全身 |
| 空格、← → | 轮换机位或环绕角色 |
| Q / E、↑ ↓ | 旋转太阳或改变其高度 |
| F5 / F9、R | 关闭自身 AO 或回到综合方案，R 复位到晨光 |
| 按住 L、K、M、A | 闭眼、单眼眨眼、闭眼笑、元音 A |

B、U、D、C 四项衣装对照互斥。J 可独立叠加。网页中选择 A、B 可对比任意两版。胸甲、胸针、腰带、靴子四个机位有三组单项检查。基础 PBR 是项目内的着色对照，仍在当前关卡与自定义工程中运行。

## 美术及渲染接口

- [材质分区说明](Pipeline/CostumeID/README.md) 与 [UV 验证记录](Pipeline/CostumeID/verified.json)。六张 1024² 单通道 ID 图按 32 倍编号，关闭 sRGB，最近点采样，无 mip。覆盖 133 个分区、11 个源物体和 124,856 个三角形，其中还包含后颈小金扣和鞋底。各自归类无需增加材质分区。
- [衣物自身 AO](Pipeline/CostumeAO/README.md) 使用六张 2048² 线性灰度图，保留 mip。160 个余弦半球方向，最大距离为 Blender 原模型的 5–8 mm。按活动范围分组，不烘身体、头发或场景投影。左右共用 UV 的靴、手套与护臂平均处理。高度变形后仍需复验。
- 主光路径仍用形体受光与物体可见度的较小值。AO 减量参与分界、间接光和光泽控制，不乘最终颜色。原画中的部分固定亮斑已压低，仍保留设计线和局部底色变化。传统 Cloth 自定义数据以 R8=226 标识服装，G8=14+27×分区号，B8 存控光后的可见量。Cloth 强度为 0。CPD 5 默认为综合 AO，CPD 6 默认为 0.6 衣装。
- 材质实例可调 SteelMetallic、AlloyRough、HideRough、FabricRough、GemRough、Detail、Studio、Fire、AO_Strength 和 AO_Indirect。Atlas 按图集选择，SelfAO 与 Regions 是线性数据，Paint 沿用原始色图。换模型先调整[UV 分区](Pipeline/CostumeID/build_ids.py)与胸针、滚边定位。
- [材质主体](Pipeline/Wardrobe/Surface.ush)　[微表面](Pipeline/Wardrobe/Micro.ush)　[反光与宝石](Pipeline/Wardrobe/Finish.ush)　[主光着色](UE/Engine/Shaders/Private/AsterLighting.ush)　[控制与摄影](Aster/Source/Aster/Aster.cpp)

## 美术参考

《少女前线2》是这版的主参考。开发团队在[机核访谈](https://www.gcores.com/articles/192957)中描述了头部皮肤保留卡通处理、套装走 PBR 的分工。在 [4Gamer 的访谈](https://www.4gamer.net/games/548/G054848/20260705001/)中也谈到衣装宝石的反复打磨。[《终末地》主创访谈](https://www.gcores.com/articles/192321)启发了随光线和观察位置改变的表面笔触。[《鸣潮》Unreal Fest 技术讲义](https://www.docswell.com/s/EpicGamesJapan/58W89L-UE_UFT2025_KUROGAMES)第 41–42 页介绍角色间接光与金属反射控制。具体色阶、图案、光泽函数和材质参数均为拉塞塔项目独立设计。

## 性能记录

本机 RTX 5080、1920 × 1080、同一日间半身机位。新版、旧版、旧版、新版各运行一轮，每轮预热 120 帧后记录 240 帧，统计整个视口。这里的旧版指同一个 0.6 工程中换回 0.5.1 衣装材质，着色器代码与其它场景设置不变。

| 衣装 | 有效帧 | GPU 中位时间 | P90 | RHI 绘制计数中位数 |
| --- | --- | --- | --- | --- |
| 0.5.1 | 480 | 3.9880 ms | 4.3387 ms | 146 |
| 0.6 | 480 | 4.0121 ms | 4.3895 ms | 146 |

这次中位数差约 0.024 ms，与轮次间波动接近。该结果不代表独立服装着色器的精确开销，无法直接外推多人或移动端。

## 构建与复验

- [场景回读](Review/Stats/editor.json)　[静帧校验](Review/verify.json)　[逐帧性能](Review/Stats/wardrobe.csv)
- `00-Build.cmd` 编译项目模块。`07-SyncShaders.cmd` 同步独立 ShaderMirror，需重启 UE。复用同级 UE_5.9 和 Aster59/BuildTools/AutoSDK。当前为开发工程，打包需把补丁纳入目标引擎和烹饪流程。
- `13-WardrobeLab.cmd` 执行 [WardrobeLab.py](Pipeline/WardrobeLab.py)，重建父材质、重置相关实例并写回六个材质槽，请先另存手调实例。已有贴图需手动重新导入。旧版脚本会重建旧资产，日常微调直接编辑 MI_W06 系列。
- `03-Capture.cmd` 输出静帧到 Aster/Saved/Aster。Tools/review.py 检查模式与 SHA-256，并保护内容不同的既有静帧。`08-Reel.cmd` 复用同级 Aster03/Tools/.review 的环境，重录并覆盖项目同名视频。`05-Audit.cmd` 依据 Logs/baseline.json 回读关卡，`04-Bench.cmd` 采集同机位新旧衣装的整帧耗时。
- 这轮检查了穿甲站姿、表情、镜头和主光变化。未实测大幅战斗动作、多人、远距 LOD、移动端和正式包。
