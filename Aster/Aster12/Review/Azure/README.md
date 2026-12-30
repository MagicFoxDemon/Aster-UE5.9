# 拉塞塔 · Azure 夜景肤色

[连续转头](Turn.mp4) · [分界特写](Edge.jpg) · [同时看角色与环境](Wide.jpg) · [离线滑动对照](index.html) · [测量记录](metrics.json) · [接入与参数](../../Docs/Azure.md) · [上一步 Lantern](../Lantern/README.md)

左侧为 Lantern，右侧为 Lantern 加 Azure。普通 Play 默认使用右侧的处理。两组均为 UE 5.9.0 在 Windows DX12 SM6 的游戏视口直出，配对镜头保持光源、机位、曝光和头部姿态一致。图板只裁切、拼排和标注，原图可在下表中打开。

![霓虹与月光的前后对照](Portrait.jpg)

## 看交界和暗部

先看蓝灯主导的脸颊，分界从唇部让开，细暖色收在受光侧。再看弱月光下的下颌，冷色反射保留一点肤色。转头短片每段 45 帧，前半是双色霓虹，后半是月光。固定身体与月光，观察下颌的分界是否随头部自然转动。

![唇角和脸颊的明暗交界](Edge.jpg)

[霓虹多角度](Neon.jpg) · [月光多角度](Moon.jpg) · [正午、树影与落日](Daylight.jpg)

## 16 组 1920 × 1080 原图

| 条件 | Lantern | Lantern + Azure |
|---|---|---|
| 青蓝主灯 | [原版](Before/Neon.png) | [精修](After/Neon.png) |
| 海岸月光 | [原版](Before/Night.png) | [精修](After/Night.png) |
| 霓虹左侧 39° | [原版](Before/NeonLeft.png) | [精修](After/NeonLeft.png) |
| 霓虹右侧 36° | [原版](Before/NeonRight.png) | [精修](After/NeonRight.png) |
| 霓虹侧面 62° | [原版](Before/NeonProfile.png) | [精修](After/NeonProfile.png) |
| 霓虹远景 | [原版](Before/NeonWide.png) | [精修](After/NeonWide.png) |
| 玫红主灯 | [原版](Before/NeonReverse.png) | [精修](After/NeonReverse.png) |
| 月光左侧 41° | [原版](Before/MoonLeft.png) | [精修](After/MoonLeft.png) |
| 月光右侧 40° | [原版](Before/MoonRight.png) | [精修](After/MoonRight.png) |
| 月光俯视 17° | [原版](Before/MoonHigh.png) | [精修](After/MoonHigh.png) |
| 月光远景 | [原版](Before/MoonWide.png) | [精修](After/MoonWide.png) |
| 月光局部遮挡 | [原版](Before/MoonShade.png) | [精修](After/MoonShade.png) |
| 正午 | [原版](Before/Noon.png) | [精修](After/Noon.png) |
| 树影 | [原版](Before/Canopy.png) | [精修](After/Canopy.png) |
| 落日 | [原版](Before/Halo.png) | [精修](After/Halo.png) |
| 全黑 | [原版](Before/Black.png) | [精修](After/Black.png) |

最后一组专门检查无光残色。正午、树影与落日保留时域采样差异。画面基于拉塞塔单角色，不代表移动端或多角色性能。

[50-AzurePlay.cmd](../../50-AzurePlay.cmd) 用左右键切换机位，J 比较两个版本，空格启停转头。下载完整预览目录后可打开 index.html 并排或滑动查看。
