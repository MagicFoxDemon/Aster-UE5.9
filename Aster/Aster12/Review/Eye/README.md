# Aster Eye · 拉塞塔实机对照

[默认制作规范](../../Docs/EyeSpec.md) · [着色模块](../../Pipeline/AsterEye) · [UE 工程说明](../../README.md) · [Epic EULA](../../../../LICENSE.txt)

[12 秒实机视频](Laseta-Eyes.mp4) · [同步对照视频](Compare.mp4) · [逐帧测量](stats.json) · [原图校验](stills.json)

两段无声视频均为 24 帧每秒。开头 4 秒展示拂晓连眨与闭眼笑，接下来 4 秒展示落日下约 ±49° 的头颈旋转，最后 4 秒展示正午从近景退至全身再返回。同步视频左侧是原版，右侧是 Aster Eye。下载本目录后用浏览器打开 [index.html](index.html)，可逐帧查看、切换版本或拖动比较静帧。

| 机位 | 原版 | Aster Eye |
|---|---|---|
| 拂晓 | [调整前](Before/Dawn.png) | [调整后](After/Dawn.png) |
| 落日 | [调整前](Before/Sunset.png) | [调整后](After/Sunset.png) |
| 正午 | [调整前](Before/Noon.png) | [调整后](After/Noon.png) |
| 窗边 | [调整前](Before/Window.png) | [调整后](After/Window.png) |
| 霓虹 | [调整前](Before/Neon.png) | [调整后](After/Neon.png) |
| 全身远景 | [调整前](Before/Far.png) | [调整后](After/Far.png) |
| 闭眼 | [调整前](Before/Closed.png) | [调整后](After/Closed.png) |
| 闭眼笑 | [调整前](Before/Smile.png) | [调整后](After/Smile.png) |
| 左转 | [调整前](Before/Left.png) | [调整后](After/Left.png) |
| 右转 | [调整前](Before/Right.png) | [调整后](After/Right.png) |
| 全黑 | [调整前](Before/Black.png) | [调整后](After/Black.png) |
| 手电 | [调整前](Before/Torch.png) | [调整后](After/Torch.png) |

PNG 原图为 2560 × 1440。同一组使用相同的相机、骨骼姿势和场景光。全黑帧用于检查关灯后眼睛是否残亮。测试范围与边缘像素复核见[验收记录](../../Docs/EyeSpec.md)。
