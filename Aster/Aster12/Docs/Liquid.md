# Aster Liquid　瓶中水

[主镜头](../Review/Liquid/Aster-Liquid.mp4)　[同轨迹惯性对照](../Review/Liquid/Response.mp4)　[静帧与数据](../Review/Liquid/README.md)

仅在 Windows DX12、SM6、UE 5.9.0 AsterEditor 开发版下验证。通过 `-LiquidLab` 进入港口测试台，原有地图不保存任何改动。试瓶为高 19.365 cm 的密封星饰球瓶，单个静态网格共五个材质槽。玻璃外壳同时绘制液体，装饰链按固接金饰处理。未加入 Niagara 粒子、逐帧重建网格或全场景额外渲染通道。

## 操作

在 Aster12 运行 `42-LiquidPlay.cmd`。初始演示每八秒自动横移、急停、倒置、恢复。用空格或 A、D 接管瓶子。手动模式下等待横移结束再按空格可再次触发。按 R 回到自动演示。

| 操作 | 效果 |
|---|---|
| A / D | 转动瓶子，支持整圈 |
| W / S | 增减装液量，范围 0–100% |
| 空格 | 触发横移急停，在停留阶段再按可提前回移 |
| 方向键 | 环绕或俯仰镜头 |
| I | 开关惯性并清空运动历史，关闭时始终水平 |
| 1 / 2 / 3 | 蓝色 0.155、琥珀 0.57、紫色 0.085，数值为阻尼比 |
| L | 正午与日落切换 |
| R | 复位 |

## 在其他蓝图接入

1. 添加 Aster Liquid Component。它是 UStaticMeshComponent 子类，指定 `/Game/Liquid/SM_AsterFlask` 即可，勿重复叠同一瓶身。按道具需求另设碰撞。本例是显示组件，默认无碰撞。
2. 保持正的均匀缩放。局部原点为球心，+Z 朝向瓶塞。组件在 PostPhysics 读取当前变换。挂接的骨骼或移动组件如果也在该阶段更新，要设置 Tick 先后关系。物体传送后调用 ResetWater。程序驱动时关闭组件自动 Tick，再在移动后调用 AdvanceWater 一次。
3. 在 Liquid 中设置 Fill、Dye、FrequencyHz、DampingRatio、bInertia。Dye 为线性 RGB。预设频率 1.78 Hz，阻尼越大回稳越快。为保持美术控制，频率和阻尼不由瓶径或真实黏度自动标定。
4. 不同形状的球瓶可设 BulbRadius、NeckRadius、BaseZ、StopperZ，单位 cm。内腔下端为截平球底，上端球截面与圆柱形颈连续相接。当前材质不支持任意异形瓶。仅换网格时应对齐原点、玻璃外法线和实际尺寸，避免双层内壁重复混合。侧向总宽应大于两倍内半径。方瓶等需同时扩展 CPU 截面与像素射线求交。
5. 在 `MI_AsterLiquid` 调节 EdgeStrength、Density、Bubbles 和 Glint。设 Bubbles 为零可关闭装饰气泡。全局色调和高光偏向户外日照，半透明壳用 Unlit 手绘反射近似，场景透过常规混合可见。没有计算多次光学折射、真实焦散或水体阴影。

## 状态与材质契约

[AsterSlosh.h](../Aster/Source/Aster/AsterSlosh.h) 记录每瓶的姿态、速度、液面斜率和斜率变化率。匀速直线运动时应保持水平，变速和倾转激励两轴阻尼振子。使用解析自由响应，瞬移和超长步长会复位。默认重力为世界 -Z，单位 cm/s²。第一阶液面不模拟自由落体、剧烈碎波、倾倒出流或多腔滞留。

[AsterFill.h](../Aster/Source/Aster/AsterFill.h) 用 96 段近似球面，加一段瓶颈，对每个截面求圆弓面积并反求给定液量的平面高度。沿瓶轴的旋转对称性允许在夹角和液量不变时复用高度。独立验证的 74,005 组倾角和装液量相对于光滑内腔的最大偏差约为总容量的 0.00155%。该指标仅衡量基础平面的体积，渲染中的小波纹为光学近似。测试程序见 Tools/LiquidTests，分别用 MSVC 和 UE Core 工具链运行。

[AsterLiquidComponent.cpp](../Aster/Source/Aster/AsterLiquidComponent.cpp) 每个组件批量更新 Custom Primitive Data。请为本组件预留以下槽位。

| 索引 | 内容 |
|---|---|
| 0–3 | 世界空间液面法线和局部高度 |
| 4–7 | 世界球心 XYZ 与均匀缩放 |
| 8–11 | 世界瓶轴和经过的模拟秒数 |
| 12–15 | 内球半径、颈半径、底平面、瓶塞平面 |
| 16–19 | 线性染色 RGB 与装液比例 |

[Liquid.ush](../Pipeline/Liquid/Liquid.ush) 在单面玻璃像素中分别对球段和颈部求交，按液面裁切光程，合成液面上下侧、边缘细亮线、液体纵深、气泡和天空高光。近景半透明着色有像素成本，尚未做大量同屏瓶子的 GPU 预算验证。离开原点很远时，需验证用单精度传递球心的误差。

## 复拍

- 已有 uasset 时无需导入。首次在新工作副本使用需先运行 00-Build.cmd 编译组件，按工程说明设置 ASTER_UE59。修改 C++ 后也要重编。
- 只改材质时执行 41-LiquidLab.cmd。修改模型后传入 `-ReimportFlask`。可在单独空目录用 Blender 5.2 后台运行 [build_flask.py](../Pipeline/Liquid/build_flask.py) 重建 FBX 和 Blend，脚本会重置当前场景，避免在打开其他作品的会话里执行。
- 43-LiquidStills.cmd 生成八个观察角度。44-LiquidMotion.cmd 录制主片和关闭惯性的控制组，随后用 [liquid_review.py](../Tools/liquid_review.py) 比较轨迹、回摆和帧数，再编码 H.264。两个命令会更新同名输出。编码需 Pillow、imageio-ffmpeg 和 Windows 微软雅黑。原图留在 Aster/Saved/Liquid。
