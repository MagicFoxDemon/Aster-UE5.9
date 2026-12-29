# Aster 0.11.1　拉塞塔的环境光与受影

独立维护的 Unreal Engine 修改分支 · [Epic EULA](../../LICENSE.txt)

[前后对照](Review/index.html#Eaves/Close)　[15 秒同步对比](Review/Laseta-Light111.mp4)　[环境光制作规范](Docs/LightSpec.html)　[制作手册](Docs/index.html)　[0.11 海岸工程](../Aster11/README.md)

本目录是独立的 UE 5.9.0 开发工程。关卡沿用 Terrace，保留一名拉塞塔、原有 15 个材质槽、24 个表情和 12 节尾巴。新建 8 个布景，另在海边步道使用 3 组灯位。未改写启动器的引擎目录或 0.11 工程。

**0.11.1 默认受光规范**　从 0.11.1 起，新角色和换装默认接收 Lumen 间接漫反射与局部灯。面部保护、投影合并、自身 AO 和随光描边一起验收。起步先看环境光规范，旧版参数仅用于复现对应时期的画面。 [默认规范](Docs/LightSpec.md)　[主光与 AO](Docs/ShadowStandard.md)

## 看效果

对照页可以拖动分界线，点“仅左侧”或“仅右侧”看同一个位置的变化。全图和面部均为 2560 × 1440 引擎直出。默认左侧为 0.11，右侧为 0.11.1。两个版本在同一个关卡内共用一台相机、一套灯具和曝光，旧版由视图标记切回 0.11 着色路径。更换时间段时沿用原日夜曝光曲线。

| 环境 | 建议看的位置 |
|---|---|
| [晴日](Review/index.html#Sunny/Wide) · [树荫](Review/index.html#Shade/Close) | 同一下午的天空，比较两处站位的肩甲、发梢和眼睛 |
| [屋檐](Review/index.html#Eaves/Close) | 向左拖动，看看投影能否从刘海接到脸和肩甲 |
| [红墙](Review/index.html#Red/Close) · [蓝墙](Review/index.html#Blue/Close) · [绿植](Review/index.html#Green/Close) | 两面彩墙共用白光和相同几何，绿墙另有枝叶。观察画面右侧发束、颈甲和脸颊 |
| [冷窗暖灯](Review/index.html#Window/Wide) | 比较靠灯一侧的发辫与窗边的皮肤 |
| [霓虹](Review/index.html#Neon/Close) · [多灯](Review/index.html#Cross/Wide) | 比较发丝、瞳孔、皮革和铠甲对同一光源的响应 |
| [熄灯](Review/index.html#Black/Close) · [单支手电](Review/index.html#Torch/Close) | 同构密闭房间，关闭所有外部光源。检查眉眼残光和光束内的睫毛、虹膜 |

视频为独立录制的 6 组环绕镜头，各 2.5 秒。每组的两次录制使用相同镜头轨道与表情曲线，左右同步裁切后并排编码，无音轨，无附加调色。保存的是实机帧序列，不代表实时帧率。

## 本机实测

测试设备 RTX 5080、1920 × 1080、开发版离屏运行。每段预热 120 帧，记录 240 帧，整帧 GPU 时间中位数在屋檐全景为 4.25 → 4.29 毫秒，在霓虹全景为 5.45 → 5.41 毫秒。每对数据来自同一套已编译着色器中的两个分支，包含共用的场景颜色读取开销。单轮结果与运行波动处于同一量级，不能推断独立版本的净开销。

## 在 UE 里看

- 启动 `01-Play.cmd`，默认显示新版屋檐近景。空格前进，退格返回，数字 1–6 跳到各组的首个场景。
- B 切换旧版和新版，V 切换近景与全景。方向键环绕，按住 M 检查闭眼笑，X 切换尾巴姿态。R 恢复默认。
- C 切换角色是否接受太阳投影，用于核对重叠暗部。I 切换描边合成。旧版的固定补色也在描边合成中，正式对比时请维持默认。
- `02-Editor.cmd` 可打开编辑器。8 个远端布景位于 Light111 文件夹。角色在运行时移动，编辑器中仍停在海边。

## 复现

1. 使用官方安装版 UE 5.9.0、受支持的 Visual Studio C++ 工具链及 Python 3.12。将 ASTER_UE59 设为含 Engine 子目录的安装路径，详见[检出指南](../README.md)。以 `00-Build.cmd` 构建 AsterEditor 并同步 ShaderMirror，单改着色器可用 `07-SyncShaders.cmd`，然后重开进程。
2. 已保存材质和场景。重建时先完成原材质流程和海岸，再运行 `19-LightLab.cmd`。仅重建描边与眉眼透显可加 `-PostOnly`。用 `05-Audit.cmd` 从保存的关卡回读检查。
3. `03-Capture.cmd` 重拍 22 对和两个投影控制帧，写入 Aster/Saved/Aster。使用安装了 numpy、Pillow 和 imageio-ffmpeg 的 Python 运行 Tools/review.py 校验并发布，再运行 Tools/thumbs.py 刷新缩略图。`08-Reel.cmd` 另行录制和编码视频。`04-Bench.cmd` 记录同场景旧、新两版的开发环境计时。
4. 仓库根目录为引擎分支，Patches 中为相对前一版的增量。开发挂载只在未烹饪的 DX12 / SM6 经典延迟路径验证。游戏打包、移动端、Substrate 和硬件光追没有在此版验证。
