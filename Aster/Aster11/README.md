# Aster 0.11　潮汐街道

[32 秒实机短片](Review/Laseta-Coast11.mp4)　[6 时段 × 10 机位](Review/index.html#Afternoon/Street)　[干湿路面与角色补色](Review/test.html)　[海岸制作规范](Docs/CoastSpec.html)　[完整手册](Docs/index.html)

本工程由 Aster10 独立派生。在原海湾西岸加入 156 米长的滨海街道、防波堤、红白灯塔和绿化，将原角色放到靠海的步道上。保留上一版的日夜光照、天空光实时采集、Lumen、虚拟阴影与默认彩色描边。

## 推荐观察顺序

| 片段 | 内容 | 对照 |
| --- | --- | --- |
| 0–4 秒 | 海边街道和横道线 | [日光与夜灯](Review/index.html#Afternoon/Street/Night) |
| 4–8 秒 | 云影、玻璃镀膜与百叶窗 | [橱窗](Review/index.html#Afternoon/Glass/Sunset) |
| 8–12 秒 | 清水混凝土模板缝、对拉孔和枝叶投影 | [墙面](Review/index.html#Afternoon/Wall/Morning) |
| 12–16 秒 | 低机位看雨后积水和路面标线 | [干湿对照](Review/test.html#Road/Afternoon) |
| 16–20 秒 | 从白花、灌木向上看树冠和天空 | [树下光斑](Review/index.html#Afternoon/Leaves/Noon) |
| 20–24 秒 | 拉塞塔从近景到全身，日光转暖 | [只切换新增环境补色](Review/test.html#Portrait/Sunset) |
| 24–28 秒 | 贴岸浪花、海面碎光和夕阳 | [午后与落日](Review/index.html#Sunset/Water/Afternoon) |
| 28–32 秒 | 防波堤进入夜色 | [灯塔](Review/index.html#Night/Beacon/Afternoon) |

八段独立镜头，1920 × 1080、30 fps、960 帧。截图是 2560 × 1440 的原图，视频和截图均来自 UE 离屏渲染，保留引擎内调色，无外部滤镜。网页支持缩放、拖动、时段对照和单图查看。材质对照页另有 10 张同机位开关检查图。

## 实时运行

双击 `01-Play.cmd`。需要检查材质时用 `02-Editor.cmd` 打开 Terrace，再进入 Play。数字 1 至 6 依次是 05:40、08:00、12:00、15:30、18:28 和 21:30。空格换机位，方向键调整镜头，G、P 直达全身与近景，R 恢复午后。T 播放昼夜变化，Q、E 手动调时，W 暂停风和水波。

- **F** 切换路面湿润层。
- **I** 单独开关新增的角色环境补色，保留夜间校正和描边。
- **B** 关闭或恢复整道角色合成。做环境补色对照时使用 I。

## 资产与复现

- 材质和网格在 `/Game/Coast11`，街景实例在 `Tideway11`。新增 57 个实例批次、6,209 个实例，其中有 33 棵树、138 丛灌木和 367 丛草花。角色仍为一个骨骼网格，使用原 15 槽材质。[编辑器回读](Review/Stats/editor.json)　[机位、时段与图像校验值](Review/Stats/light.json)　[视频回读](Logs/video-check.json)
- [立面与路面材质](Pipeline/CoastLab.py)　[地面数据生成器](Pipeline/Coast/fields.py)　[街景实例布局](Pipeline/Coast/Quay.py)　[灯塔与防波堤](Pipeline/Coast/Beacon.py)　[原创植被](Pipeline/Grove/README.md)　[海面](Pipeline/Water/README.md)　[角色补色](Pipeline/Coast/HarbourInk.ush)
- `00-Build.cmd` 编译模块。独立本地分支 `aster/0.11-coast` 沿用 0.9 着色器提交 965abb679，主要改动位于工程模块、场景和材质。未改启动器引擎。开发镜像需同级 UE_5.9 和 Aster59 工具链。
- 先备份手调资产。`18-CoastLab.cmd` 用已有材质重排本版街道。`18-CoastLab.cmd -CoastRefresh` 重建材质、角色合成并重写实例，重新导入 FBX 时追加 `-RefreshGrove`。同名 Mineral 和 Grain 数据重烘后需在编辑器重新导入。若重建前版天空或墨线，将本版完整构建放在最后。
- `05-Audit.cmd` 检查保存后的关卡。`03-Capture.cmd` 拍摄静帧，再用带 Pillow、NumPy 的 Python 运行 `Tools/review.py`。脚本遇到不同的旧图会停止覆盖，重新发布前先归档。缩略图由 `Tools/thumbs.py` 生成。`08-Reel.cmd` 重新录制视频。缩略图和视频使用同级 Aster03/Tools/.review 环境。

本版重在视觉开发。玻璃使用镀膜和室内视差近似，海面通过微法线与浅水色模拟透明感，灌木使用近景几何。室内可进入性、真实水下折射、碰撞、角色行走接触、远距 LOD 与正式包性能仍待后续制作或验证。
