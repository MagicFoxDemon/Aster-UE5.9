# Aster · UE 5.9.0

**Independently maintained modified fork of Unreal Engine.** This is the Aster rendering project, independently maintained by the repository owner. Epic does not maintain this fork. Unreal Engine source and its modifications are licensed to recipients only as Licensed Technology under the [Unreal Engine EULA](LICENSE.txt). Downloading or using the engine constitutes acceptance of that agreement. Royalties or seat fees may apply.

**本仓库是独立维护的 Unreal Engine 修改分支。** 引擎及其修改适用随库附带的 [Epic 最终用户许可协议](LICENSE.txt)。保留上游版权、许可与第三方声明。此处提供源码、项目资产与实拍资料。

Aster 将日系角色的脸部距离场、分层头发、合并受影、衣装材质与 Lumen 环境光放进同一套经典延迟渲染流程。引擎基线为 [5.9.0-release](https://github.com/UnrealEngine/UnrealEngine/commit/3eff67728f3af055923319b71972e86b39cc77bd)。

## Aster 0.12 · 海岸余晖

**[Aster Weave 默认规范](Aster/Aster12/Docs/Weave.md)**　拉塞塔沿用象牙色原裙，夕阳下以褶面和粗糙度控制织物反光，强彩灯下保留脸与身体的固有色。另有同色靛蓝裙逆光测试。[实机对照](Aster/Aster12/Review/Weave/README.md) · [全画幅](Aster/Aster12/Review/Weave/Laseta.mp4) · [同步对照](Aster/Aster12/Review/Weave/Compare.mp4) · [复测脚本](Aster/Aster12/65-WeaveRegression.cmd)

**[Aster Veil 薄布与湿布贴肤](Aster/Aster12/Docs/VeilSpec.md)**　独立实验模块，包含干态轮廓透光、湿态贴肤/内衣/裙布透色、安全内收形变、动态流痕与任意宽高比双层实时捕获对齐（仓库仅发布代码、着色器、管线脚本、通用后期材质与规范文档，不含测试 VRM 派生资产与视频）。

![拉塞塔同色逆光与霓虹实拍](Aster/Aster12/Review/Weave/Keyframes.jpg)

### Bloom Skin · 拉塞塔皮肤重绘

**普通 Play 和 Crowd 默认使用重绘版。** 身体读取 SkinPaint 与 PaintAndContact。按素体地标绘制的肤色和起伏可与衣缘接触分开更新。使用 `-BloomOff` 可回到加入 Bloom Skin 之前的材质。

[默认规范](Aster/Aster12/Docs/BloomPaint.md) · [16 组实拍与三版对照](Aster/Aster12/Review/BloomPaint/README.md) · [多人复验](Aster/Aster12/Review/BloomDefault/README.md) · [制作技能](Aster/Aster12/Skills/aster-bloom-skin/SKILL.md) · [六张源图](Aster/Aster12/Pipeline/Bloom/Layers/Paint/Channels/)

[![拉塞塔 · 上一轮与默认重绘版](Aster/Aster12/Review/BloomPaint/Highlights.jpg)](Aster/Aster12/Review/BloomPaint/README.md)

### Crowd · 多角色独立受光

**Aster Crowd 默认启用。** 同一镜头中的每个角色独立选择主灯、计算遮挡并保留自己的测光历史。角色交错时，脸、发束、翅膀、尾巴和衣装按可见像素读取所属角色的光照。

[多人独立受光规范](Aster/Aster12/Docs/Crowd.md) · [拉塞塔多人实拍](Aster/Aster12/Review/Crowd/README.md) · [同屏动态视频](Aster/Aster12/Review/Crowd/Laseta-Crowd.mp4) · [场景图板](Aster/Aster12/Review/Crowd/Scenes.jpg)

[![拉塞塔多人同屏实拍](Aster/Aster12/Review/Crowd/Scenes.jpg)](Aster/Aster12/Review/Crowd/README.md)

### Lantern 与 Azure · 角色局部光与夜景肤色

**Lantern 与 Azure 已纳入角色默认光照。** Lantern 让脸和发束共用一个主灯方向，其余灯光补色。Azure 只在双色霓虹和弱月光下调整肤色与交界藏色。保留 Chroma、Silk 珍珠、Aster Eye、Nocturne 自动测光和刘海影深度 1.15。

[局部光规范](Aster/Aster12/Docs/Lantern.md) · [夜景肤色规范](Aster/Aster12/Docs/Azure.md) · [13 组局部光实拍](Aster/Aster12/Review/Lantern/README.md) · [16 组夜景与日照对照](Aster/Aster12/Review/Azure/README.md) · [双灯交接](Aster/Aster12/Review/Lantern/Handoff.mp4) · [连续转头](Aster/Aster12/Review/Azure/Turn.mp4)

| 拉塞塔 · 密闭暖灯 | 双色霓虹与弱月光 |
|---|---|
| [![局部灯前后对照](Aster/Aster12/Review/Lantern/Warm.jpg)](Aster/Aster12/Review/Lantern/README.md) | [![夜景面部前后对照](Aster/Aster12/Review/Azure/Portrait.jpg)](Aster/Aster12/Review/Azure/README.md) |

使用已有检出时先运行 [00-Build.cmd](Aster/Aster12/00-Build.cmd) 更新项目模块，再用 [01-Play.cmd](Aster/Aster12/01-Play.cmd) 查看当前默认效果。按 J 对照整套局部光处理，N 切换自动测光，R 复位。专项对照可运行 [47-LanternPlay.cmd](Aster/Aster12/47-LanternPlay.cmd) 和 [50-AzurePlay.cmd](Aster/Aster12/50-AzurePlay.cmd)。

### Nocturne · 夜间着色与自动测光

**默认启用 Nocturne 与自动测光。** 日照充足时保留原有画风。拉塞塔走进暗处后，脸颊和发束逐渐恢复底色，衣料在彩灯下仍有层次。常规模式按 N 依次切到关闭、仅昼夜、自动。

[夜间着色与自动测光规范](Aster/Aster12/Docs/Nocturne.md) · [拉塞塔 12 组实拍](Aster/Aster12/Review/Nocturne/README.md) · [12 秒进出书屋](Aster/Aster12/Review/Nocturne/Crossing.mp4)

| 霓虹 · 珍珠原版 | 霓虹 · Nocturne 自动适配 |
|---|---|
| ![拉塞塔 · 原版](Aster/Aster12/Review/Nocturne/Before/Neon.png) | ![拉塞塔 · 自动适配](Aster/Aster12/Review/Nocturne/After/Neon.png) |

### Chroma 与 Silk · 珍珠

**基础画风**　Chroma 处理角色受光与明暗交界，Silk 头发默认使用珍珠精修预设，保留 Aster Eye。普通启动即可使用。按 P 对照整体画风，K 单独切换藏色，R 恢复默认。

刘海影深度默认 **1.15**。逆光时，额头暗面仍能看清发梢的投影。见[拉塞塔九组实拍](Aster/Aster12/Review/Fringe/README.md)与[面部规范](Aster/Aster12/Docs/FaceSpec.md)。

[Chroma 规范](Aster/Aster12/Docs/Chroma.md) · [Silk 珍珠规范](Aster/Aster12/Docs/Silk.md) · [11 组光影实拍](Aster/Aster12/Review/Chroma/README.md) · [14 组发丝实拍](Aster/Aster12/Review/Silk/README.md) · [移动投影](Aster/Aster12/Review/Chroma/LightSweep.mp4) · [发丝动态演示](Aster/Aster12/Review/Silk/Silk.mp4)

| 叶隙暖阳 · 珍珠 | 暮蓝 · 珍珠 | 正午 · 侧面 |
|---|---|---|
| [![暖阳](Aster/Aster12/Review/Silk/Thumbs/Canopy.jpg)](Aster/Aster12/Review/Silk/After/Canopy.png) | [![暮蓝](Aster/Aster12/Review/Silk/Thumbs/Lapis.jpg)](Aster/Aster12/Review/Silk/After/Lapis.png) | [![侧面](Aster/Aster12/Review/Silk/Thumbs/Profile.jpg)](Aster/Aster12/Review/Silk/After/Profile.png) |

### Aster Eye · 拉塞塔

拉塞塔默认使用 Aster Eye，按 `E` 切换新旧五官材质。眼白、虹膜、瞳孔和高光独立调节，眨眼时随眼睑闭合。

[着色模块](Aster/Aster12/Pipeline/AsterEye) · [眼部制作与验收规范](Aster/Aster12/Docs/EyeSpec.md) · [12 组实机对照](Aster/Aster12/Review/Eye/README.md) · [连续眨眼、转头与变距视频](Aster/Aster12/Review/Eye/Compare.mp4)

**0.12 后期基线**　角色与场景统一使用 0.12 后期，沿用 0.11.1 的实际环境受光、合并阴影及彩色描边。[40 组实机画面索引](Aster/PostReview.md) · [项目检出与运行](Aster/README.md)

[运行与操作](Aster/Aster12/README.md) · [后期参数与测量](Aster/Aster12/Docs/PostSpec.md) · [20 秒同步实拍](Aster/Aster12/Review/Laseta-Afterlight12.mp4) · [40 组对照](Aster/Aster12/Review/index.html)

| 0.11.1 · 落日近景 | 0.12 · 落日近景 |
|---|---|
| ![0.11.1](Aster/Aster12/Review/Images/Old_Sunset_Close.png) | ![0.12](Aster/Aster12/Review/Images/New_Sunset_Close.png) |

## 0.11.1 基线与前期调研

- [角色与海岸测试工程](Aster/Aster111/README.md) · [运行与版本索引](Aster/README.md)
- [默认环境光规范](Aster/Aster111/Docs/LightSpec.md) · [主光与自身 AO](Aster/Aster111/Docs/ShadowStandard.md) · [制作手册](Aster/Aster111/Docs/index.md)
- [风格与管线调研 PDF](Aster/Aster59/ArtDirection/Aster-Study.pdf) · [来源表](Aster/Aster59/ArtDirection/Sources.csv) · [第一版管线选型](Aster/Aster57/Pipeline/Design.md)
- [Aster 核心着色](Engine/Shaders/Private/AsterLighting.ush) · [局部灯与投影](Engine/Shaders/Private/DeferredLightingCommon.ush) · [Lumen 漫反射合成](Engine/Shaders/Private/DiffuseIndirectComposite.usf)
- [11 景在线对比](Aster/Review.md) · [前后对比视频](Aster/Aster111/Review/Laseta-Light111.mp4) · [下载后用浏览器打开交互对照](Aster/Aster111/Review/index.html)

| 0.11 · 原版 | 0.11.1 · 环境光与单层受影 |
|---|---|
| ![旧版屋檐](Aster/Aster111/Review/Images/Old_Eaves_Close.png) | ![新版屋檐](Aster/Aster111/Review/Images/New_Eaves_Close.png) |
| ![旧版霓虹](Aster/Aster111/Review/Images/Old_Neon_Close.png) | ![新版霓虹](Aster/Aster111/Review/Images/New_Neon_Close.png) |

## Epic 上游说明

Unreal Engine
=============

Unreal&reg; Engine, Copyright 1998 - 2026, Epic Games, Inc. All rights reserved.

Welcome to the Unreal Engine source code!

> [!IMPORTANT]
> UE 5.9 introduced a new EULA that will govern this and subsequent releases. Depending on how you use Unreal Engine, you may be obligated to pay Epic either royalty payments, or seat subscription fees, or a combination. Please review the [EULA here](https://www.unrealengine.com/eula), or in [LICENSE.txt](LICENSE.txt) in the root of this repository, and make sure you understand how it applies to you. By downloading or using UE 5.9 or later, or by otherwise indicating your acceptance of the EULA, you are agreeing to be bound by its terms. If you do not or cannot agree to the terms of the EULA, please do not download or use Unreal Engine 5.9 or later. 

With the code in this repository, you can build the Unreal Editor for Windows, Mac, and Linux; compile Unreal Engine games for a variety of target platforms, including desktop, consoles, mobile, and embedded devices; and build tools like Unreal Lightmass and Unreal Frontend. Modify the code in any way you can imagine, and share your changes with others as the EULA allows!

We have a vast amount of [official documentation](https://docs.unrealengine.com) available for the engine. If you're looking for the answer to something, you may want to start in one of these places:

*   [Programming and Scripting in Unreal Engine](https://docs.unrealengine.com/unreal-engine-programming-and-scripting)
*   [Development Setup](https://docs.unrealengine.com/setting-up-your-development-environment-for-cplusplus-in-unreal-engine/)
*   [Working with the GitHub source code distribution](https://docs.unrealengine.com/downloading-unreal-engine-source-code)
*   [Unreal Engine C++ API Reference](https://docs.unrealengine.com/API)

If you need more, just ask! Many Epic developers read the [Discussion](https://forums.unrealengine.com/latest?exclude_tag=question) and [Q&A](https://forums.unrealengine.com/tag/question) forums on the [Epic Games Dev Community](https://dev.epicgames.com/community/) site, and we're proud to be part of a well-meaning, friendly, and welcoming community of thousands.


Branches
--------

We publish source for the engine in several branches:

*   Numbered branches identify past and upcoming official releases, and the **[release](../../tree/release)** branch always reflects the current official release. These are extensively tested by our QA team, so they make a great starting point for learning Unreal Engine and for making your own games. We work hard to make releases stable and reliable, and aim to publish a new release every few months.

*   Most active development on UE5 happens in the **[ue5-main](../../tree/ue5-main)** branch. This branch reflects the cutting edge of the engine and may be buggy - it may not even compile. We make it available for battle-hardened developers eager to test new features or work in lock-step with us.

    If you choose to work in this branch, be aware that it is likely to be **ahead** of the branches for the current official release and the next upcoming release. Therefore, content and code that you create to work with the ue5-main branch may not be compatible with public releases until we create a new branch directly from ue5-main for a future official release.

*   The **[master branch](../../tree/master)** is the hub of changes to UE4 from all our engine development teams. It's not subject to as much testing as release branches, so if you're using UE4 this may not be the best choice for you.

*   Branches whose names contain `dev`, `staging`, and `test` are typically for internal Epic processes, and are rarely useful for end users.

Other short-lived branches may pop-up from time to time as we stabilize new releases or hotfixes.


Getting up and running
----------------------

The steps below take you through cloning the repository, then compiling and running the editor yourself:

### Windows

1.  Install **[GitHub Desktop for Windows](https://desktop.github.com/)** then **[clone our repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)**. 

    Other options:

    -   To use Git from the command line, see the [Setting up Git](https://help.github.com/articles/set-up-git/) and [Cloning a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) articles.

    -   If you'd prefer not to use Git, you can get the source with the **Download ZIP** button on the right. Note that the zip utility built in to Windows marks the contents of .zip files downloaded from the Internet as unsafe to execute, so right-click the .zip file and select **Properties...** and **Unblock** before decompressing it.

1.  Install **Visual Studio 2022**.

    All desktop editions of Visual Studio 2022, **17.4** or later, **17.8** recommended, can build UE5, including [Visual Studio Community](https://www.visualstudio.com/products/visual-studio-community-vs), which is free for small teams and individual developers.

    To install the correct components for UE5 development, please see [Setting Up Visual Studio](https://docs.unrealengine.com/en-US/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine/).

1.  Open your source folder in Windows Explorer and run **Setup.bat**. This will download binary content for the engine, install prerequisites, and set up Unreal file associations.

    On Windows, a warning from SmartScreen may appear. Click **More info**, then **Run anyway** to continue.

    A clean download of the engine binaries is currently 18+ GiB, which may take some time to complete. Subsequent runs will be much faster, as they only download new and updated content.

1.  Run **GenerateProjectFiles.bat** to create project files for the engine. It should take less than a minute to complete.  

1.  Load the project into Visual Studio by double-clicking the new **UE5.sln** file.

1.  Set your solution configuration to **Development Editor** and your solution platform to **Win64**, then right click the **UE5** target and select **Build**. It may take anywhere between 10 and 40 minutes to finish compiling, depending on your system specs.

1.  After compiling finishes, you can run the editor from Visual Studio by setting your startup project to **UE5** and pressing **F5** to start debugging.


### Mac

1.  Install **[GitHub Desktop for Mac](https://desktop.github.com/)** then **[clone our repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)**. 

    Other options:

    -   To use Git from the Terminal, see the [Setting up Git](https://help.github.com/articles/set-up-git/) and [Cloning a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) articles.

    -   If you'd prefer not to use Git, use the **Download ZIP** button on the right to get the source directly.

1.  Install the latest version of [Xcode](https://itunes.apple.com/us/app/xcode/id497799835).

1.  Open your source folder in Finder and double-click **Setup.command** to download binary content for the engine. You can close the Terminal window afterwards.

    If you downloaded the source as a .zip file, you may see a warning about it being from an unidentified developer, because .zip files on GitHub aren't digitally signed. To work around this, right-click **Setup.command**, select **Open**, then click the **Open** button.

1.  In the same folder, double-click **GenerateProjectFiles.command**. It should take less than a minute to complete.  

1.  Load the project into Xcode by double-clicking the **UE5.xcworkspace** file. Select the **ShaderCompileWorker** for **My Mac** target in the title bar, then select the **Product > Build** menu item. When Xcode finishes building, do the same for the **UE5** for **My Mac** target. Compiling may take anywhere between 15 and 40 minutes, depending on your system specs.

1.  After compiling finishes, select the **Product > Run** menu item to load the editor.


### Linux

1.  Install a **[visual Git client](https://git-scm.com/download/gui/linux)**, then **[clone our repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)**.

    Other options:
    
    -   To use Git from the command line instead, see the [Setting up Git](https://help.github.com/articles/set-up-git/) and [Cloning a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) articles.

    -   If you'd prefer not to use Git, use the **Download ZIP** button on the right to get the source as a zip file.

1.  Open your source folder and run **Setup.sh** to download binary content for the engine.

1.  Both cross-compiling and native builds are supported.

    -   **Cross-compiling** is handy for Windows developers who want to package a game for Linux with minimal hassle. It requires a cross-compiler toolchain to be installed. See the [Linux cross-compiling page in the documentation](https://docs.unrealengine.com/linux-development-requirements-for-unreal-engine/).

    -   **Native compilation** is discussed in [a separate README](Engine/Build/BatchFiles/Linux/README.md) and [community wiki page](https://unrealcommunity.wiki/building-on-linux-qr8t0si2).


### Additional target platforms

*   **Android** support will be downloaded by the setup script if you have the Android NDK installed. See the [Android Quick Start guide](https://docs.unrealengine.com/setting-up-unreal-engine-projects-for-android-development/).

*   **iOS** development requires a Mac. Instructions are in the [iOS Quick Start guide](https://docs.unrealengine.com/setting-up-an-unreal-engine-project-for-ios/).

*   Development for consoles and other platforms with restricted access, like **Sony PlayStation**, **Microsoft Xbox**, and **Nintendo Switch**, is only possible if you have a registered developer account with those third-party vendors.

    Depending on the platform, additional documentation or guidance may be available in the [Unreal Developer Network support site](https://udn.unrealengine.com/s/), or as a downloadable archive in the section of the [Unreal Engine Forums](https://forums.unrealengine.com/c/development-discussion/platforms/130) that is dedicated to your platform.

    If you don't have access to these resources, first register a developer account with the third party vendor. Then contact your Epic Games account manager if you have one, or fill out and submit the [Console Development Request form](https://forms.unrealengine.com/s/form-console-access-request) for Unreal Engine if you don't. Epic will contact you with a formal agreement to digitally sign. Once this is approved, you will receive instructions on how to access source code, binaries, and additional instructions for your platform.


Licensing
---------

Your access to and use of Unreal Engine on GitHub is governed by the Unreal Engine End User License Agreement (EULA), which is in [LICENSE.txt](LICENSE.txt) in the root of this repository. For the latest terms and conditions, see the license and FAQ on the [Unreal Engine download page](https://www.unrealengine.com/download). If you don't agree to the terms in the EULA, you are not permitted to access or use Unreal Engine.

Contributions
-------------

We welcome contributions to Unreal Engine development through [pull requests](../../pulls) on GitHub. You only need a [fork](https://help.github.com/articles/fork-a-repo/) of this repository if you want to submit a pull request.

We prefer to take pull requests in our active development branches, particularly for new features. For UE5, use the **ue5-main** branch; for UE4, use the **master** branch. Please make sure that all new code adheres to the [Epic coding standards](https://docs.unrealengine.com/epic-cplusplus-coding-standard-for-unreal-engine/).

For more information on the process and expectations, see [the documentation](https://docs.unrealengine.com/contributing-to-the-unreal-engine/).

All contributions are governed by the terms of the EULA, including Section 5. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before you submit a pull request.


Additional Notes
----------------

The first time you start the editor from a fresh source build, you may experience long load times. The engine is optimizing content for your platform and storing it in the _[derived data cache](https://docs.unrealengine.com/derived-data-cache/)_. This should only happen once.
