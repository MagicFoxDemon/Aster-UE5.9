# 拉塞塔 · 11 个光照场景

Aster 为独立维护的 Unreal Engine 修改分支。引擎和修改适用 [Epic EULA](../LICENSE.txt)。

[15 秒同步环绕视频](Aster111/Review/Laseta-Light111.mp4) · [光照默认规范](Aster111/Docs/LightSpec.md) · [制作手册](Aster111/Docs/index.md) · [调研报告](Aster59/ArtDirection/Aster-Study.pdf)

点击全景或特写查看 2560 × 1440 的原始 PNG。每对比较在相同场景、相机、表情和曝光下切换 0.11 与 0.11.1 着色路径。克隆后用浏览器打开 [Review/index.html](Aster111/Review/index.html) 可拖动分界线。

| 现场 | 0.11 | 0.11.1 | 观察位置 |
|---|---|---|---|
| ![海边晴天](Aster111/Review/Thumbs/Sunny.png)<br>海边晴天 | [全景](Aster111/Review/Images/Old_Sunny_Wide.png) · [特写](Aster111/Review/Images/Old_Sunny_Close.png) | [全景](Aster111/Review/Images/New_Sunny_Wide.png) · [特写](Aster111/Review/Images/New_Sunny_Close.png) | 背光的发辫和肩甲 |
| ![树荫](Aster111/Review/Thumbs/Shade.png)<br>树荫 | [全景](Aster111/Review/Images/Old_Shade_Wide.png) · [特写](Aster111/Review/Images/Old_Shade_Close.png) | [全景](Aster111/Review/Images/New_Shade_Wide.png) · [特写](Aster111/Review/Images/New_Shade_Close.png) | 眼睛亮度和肤色 |
| ![屋檐半遮光](Aster111/Review/Thumbs/Eaves.png)<br>屋檐半遮光 | [全景](Aster111/Review/Images/Old_Eaves_Wide.png) · [特写](Aster111/Review/Images/Old_Eaves_Close.png) | [全景](Aster111/Review/Images/New_Eaves_Wide.png) · [特写](Aster111/Review/Images/New_Eaves_Close.png) | 投影与暗发的交界 |
| ![红墙](Aster111/Review/Thumbs/Red.png)<br>红墙 | [全景](Aster111/Review/Images/Old_Red_Wide.png) · [特写](Aster111/Review/Images/Old_Red_Close.png) | [全景](Aster111/Review/Images/New_Red_Wide.png) · [特写](Aster111/Review/Images/New_Red_Close.png) | 靠墙一侧发束的反光 |
| ![蓝墙](Aster111/Review/Thumbs/Blue.png)<br>蓝墙 | [全景](Aster111/Review/Images/Old_Blue_Wide.png) · [特写](Aster111/Review/Images/Old_Blue_Close.png) | [全景](Aster111/Review/Images/New_Blue_Wide.png) · [特写](Aster111/Review/Images/New_Blue_Close.png) | 换墙后发色与脸色的变化 |
| ![绿植](Aster111/Review/Thumbs/Green.png)<br>绿植 | [全景](Aster111/Review/Images/Old_Green_Wide.png) · [特写](Aster111/Review/Images/Old_Green_Close.png) | [全景](Aster111/Review/Images/New_Green_Wide.png) · [特写](Aster111/Review/Images/New_Green_Close.png) | 脸颊是否被染绿 |
| ![室内冷窗与暖灯](Aster111/Review/Thumbs/Window.png)<br>室内冷窗与暖灯 | [全景](Aster111/Review/Images/Old_Window_Wide.png) · [特写](Aster111/Review/Images/Old_Window_Close.png) | [全景](Aster111/Review/Images/New_Window_Wide.png) · [特写](Aster111/Review/Images/New_Window_Close.png) | 两侧发辫的光色 |
| ![双色霓虹](Aster111/Review/Thumbs/Neon.png)<br>双色霓虹 | [全景](Aster111/Review/Images/Old_Neon_Wide.png) · [特写](Aster111/Review/Images/Old_Neon_Close.png) | [全景](Aster111/Review/Images/New_Neon_Wide.png) · [特写](Aster111/Review/Images/New_Neon_Close.png) | 头发与瞳孔的饱和度 |
| ![码头多灯](Aster111/Review/Thumbs/Cross.png)<br>码头多灯 | [全景](Aster111/Review/Images/Old_Cross_Wide.png) · [特写](Aster111/Review/Images/Old_Cross_Close.png) | [全景](Aster111/Review/Images/New_Cross_Wide.png) · [特写](Aster111/Review/Images/New_Cross_Close.png) | 冷暖光在金属上的交叠 |
| ![密闭暗室](Aster111/Review/Thumbs/Black.png)<br>密闭暗室 | [全景](Aster111/Review/Images/Old_Black_Wide.png) · [特写](Aster111/Review/Images/Old_Black_Close.png) | [全景](Aster111/Review/Images/New_Black_Wide.png) · [特写](Aster111/Review/Images/New_Black_Close.png) | 新版全黑，检查眉眼和鼻尖残光 |
| ![单支手电筒](Aster111/Review/Thumbs/Torch.png)<br>单支手电筒 | [全景](Aster111/Review/Images/Old_Torch_Wide.png) · [特写](Aster111/Review/Images/Old_Torch_Close.png) | [全景](Aster111/Review/Images/New_Torch_Wide.png) · [特写](Aster111/Review/Images/New_Torch_Close.png) | 高亮区域的虹膜与睫毛 |

## 单独检查角色太阳投影

| 0.11.1 关闭投影接收 | 0.11.1 开启投影接收 |
|---|---|
| ![关](Aster111/Review/Images/NoCast_Eaves_Close.png) | ![开](Aster111/Review/Images/New_Eaves_Close.png) |
| [全景](Aster111/Review/Images/NoCast_Eaves_Wide.png) | [全景](Aster111/Review/Images/New_Eaves_Wide.png) |

保持屋檐、光源和间接光不变。对照画面左边的外翘暗发和额前受光的刘海。取样框及通道均值见[实拍测量](Aster111/Review/Stats/light.json)。

## 检出验证

2026 年 12 月 29 日，在 Windows 上从已经推送的 [ce0253d9d](https://github.com/MagicFoxDemon/Aster-UE5.9/commit/ce0253d9d979cdc825a7ae945a054eabe64b6d85) 独立检出项目。使用官方 UE 5.9.0 安装版和本项目的私有着色器映射构建 AsterEditor。05-Audit.cmd 回读通过，确认 Lumen、VSM、一个角色、15 个材质槽和 24 个表情。03-Capture.cmd -AsterPilot 重新拍摄了屋檐、冷窗暖灯和码头的 8 帧。与原始截图比较，整张图的 RGB 平均绝对差在 0.187 至 0.615 之间，色阶范围为 0 至 255。

范围限于开发环境的示例与着色器，不含从源码构建整套编辑器、烹饪或移动端测试。查看[编辑器回读记录](Aster111/Review/Stats/editor.json)和[整帧 GPU 测量](Aster111/Review/Stats/timing.csv)。
