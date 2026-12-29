# Aster 0.10　晴空日记

[9 时段与 6 机位](Review/index.html#Afternoon/Tower)　[实机短片 · 24 秒](Review/Laseta-Sky10.mp4)　[天空与大气制作规范](Docs/SkySpec.html)　[完整手册](Docs/index.html)

由 Aster09 独立派生，吸收 AsterToneLab 的天空、地面和空气透视试验。0.9 的彩色可变线宽、面部和皮肤、衣装、龙翼、龙角、卷尾都保留在同一角色上。0.10 仅在新副本里更新场景、材质合成和项目模块，UE 5.9.0 的本地渲染分支继承 0.9。启动器安装目录未修改。

## 查看

| 视频位置 | 镜头 | 可交互截图 |
| --- | --- | --- |
| 0–4 秒 | 东侧天空从星光到朝阳，窗灯逐渐熄灭 | [日出与拂晓](Review/index.html#Dawn/East/Blue) |
| 4–8 秒 | 仰望积云，观察云顶、云底和细长航迹 | [午后与正午](Review/index.html#Afternoon/Tower/Noon) |
| 8–12 秒 | 海湾楼群横移和空气透视 | [傍晚与清晨](Review/index.html#Gold/Bay/Morning) |
| 12–16 秒 | 由拉塞塔近景拉到全身，地面投影随太阳移动 | [落日与午后的人物近景](Review/index.html#Sunset/Portrait/Afternoon) |
| 16–20 秒 | 日轮从云后落到山脊以下 | [落日与正午](Review/index.html#Sunset/West/Noon) |
| 20–24 秒 | 弯月、星点和冷暖窗灯 | [晴夜与蓝调](Review/index.html#Night/Tower/Twilight) |

六段为独立镜头，各有自己的运镜速度和时间范围，18:28 等标注为美术设计时刻。视频由 720 帧 UE 离屏实拍直接编码，1920 × 1080，30 fps，无后加滤镜或音乐。网页保留 54 张 2560 × 1440 原始截图。按 C 打开双时段对照，拖动中线。上下键改变主时段，Shift 加上下键调整另一侧，左右键切换机位。

## 在 UE 里运行

双击 `01-Play.cmd`。要检查材质，可用 `02-Editor.cmd` 打开 Terrace 再进入 Play。编辑器静止视口使用材质默认值，完整昼夜逻辑由游戏模式驱动。

- 数字 1–9 选时段，空格换机位，方向键转动观察，G 看全身，P 看近景。
- 按住 Q 或 E 向前后调整时间。T 播放或暂停，W 开关额外风动，R 恢复初始画面。
- 1 至 9 对应 04:45、05:40、08:00、12:00、15:30、17:40、18:28、19:05、21:30。

## 技术实现

主云群从离线体素密度生成，云形有独立的遮挡与透射数据。高空卷云使用另一套平铺数据，移动速度独立。太阳方向用于天空、云层重照、单主光方向、地面反射和雾色。天空光实时采集保留。远山分三层，部分裸露的楼基和岸线加入了简化的低层建筑，以支撑高机位和日出构图。

[天空着色代码](Pipeline/Atmosphere.ush)　[积云生成器](Pipeline/Cumulus/README.md)　[卷云数据](Pipeline/Cirrus/README.md)　[时间与镜头](Aster/Source/Aster/Aster.cpp)　[天空材质安装](Pipeline/SkyLab.py)　[地面与建筑](Pipeline/Ground.ush)

本次重点为地面到海湾远景。云体数据保留形状，风动通过分层采样模拟。尚未覆盖近距离飞入云中、地表逐片云影、雨雪天气或真实经纬度天文定位。城市为观察光色用的简模。天空亮边、太阳周围的放射光和月相采用风格化近似。

## 核验与复现

[机位与光照数据、截图校验值](Review/Stats/light.json)　[编辑器回读](Review/Stats/editor.json)　[视频检测记录](Logs/video-check.json)

- DX12、SM6、经典延迟、Lumen 与 VSM。保留单个角色网格和 15 个材质槽。场景中 1 个主方向光在日夜之间交接。17:40 时太阳受厚云遮挡，18:28 落日穿过预留的云隙，亮度随之回升。
- 编译项目用 `00-Build.cmd`。着色器在 `UE` 本地分支 `aster/0.10-sky`，继承 `965abb679`。项目镜像只供开发期挂载。依赖同级 UE_5.9、Aster59/BuildTools/AutoSDK，正式包仍需按引擎分支验证。
- 先另存美术调参副本，再执行 `17-SkyLab.cmd` 重建天空和环境。若重做旧版角色材质，最后依次执行 `16-InkLab.cmd`、`17-SkyLab.cmd`。执行 `05-Audit.cmd` 校验已保存的资产。
- `03-Capture.cmd` 重拍，`Tools/review.py` 校核并复制尚不存在的图。若发布另一版，请先另存旧图。用带 NumPy 和 Pillow 的 Python 运行校验，导航缩图通过 `Tools/thumbs.py` 生成。`08-Reel.cmd` 重新录制并更新视频，缩略图和编码使用同级 Aster03/Tools/.review 环境。
