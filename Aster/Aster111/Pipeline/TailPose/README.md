# 拉塞塔龙尾姿态

该目录提供 Aster 0.8 的直尾与卷尾参考数据。直尾保留绑定时的形状，卷尾取自 `Laseta.blend` 的 `Laseta_TailCurl` 动作第 1 帧。可以在这两个姿态间插值，实际转动节奏由调用端控制。

## 骨链与坐标

骨架 `Laseta_Rig` 中的层级为 `J_Bip_C_Hips → LD_TailAim → LD_Tail01 … LD_Tail12 → LD_TailEnd`。其中 01 至 12 参与蒙皮。`LD_TailAim` 保持原位，`LD_TailEnd` 继承第 12 节的转动。两个辅助骨无需额外施加旋转。若 FBX 省略辅助骨，读取导入骨架中第 1 节的实际父骨。

- `TailCurl.inl` 中的 `TailWorldDelta[0..11]` 依次对应第 1 至 12 节，每项按 UE 的 XYZW 顺序记录从直尾到卷尾的世界旋转差。
- `TailCurl.json` 列出 14 根骨各自的起点、终点、旋转差矩阵和 UE 四元数。矩阵按行存储，数学计算使用列向量。
- 参考场景为 Terrace，角色位于原点，偏航 −90°，统一缩放 1.5。将 Blender 米坐标转换为 UE 世界厘米坐标时，取 `C(x,y,z) = (-y,-x,z)` 和 `pUE = 150 C(pBlender)`。世界旋转差按 `D = C R卷 R直ᵀ Cᵀ` 换基。角色平移时，表中的位置加上角色偏移即可。

## 接入姿态

在上述参考朝向的直尾姿态下，用 `GetSocketQuaternion` 记录每节及其父骨的世界旋转 `Q0[i]`。设 `D[i]` 为数组中对应的世界旋转差，链首父骨的旋转差为单位四元数。按 UE 的 `FQuat` 乘法求局部姿态。

```text
Q1[i]      = D[i] * Q0[i]
Local0[i]  = inverse(Q0[parent]) * Q0[i]
Local1[i]  = inverse(Q1[parent]) * Q1[i]
Local[i,t] = normalize(Slerp(Local0[i], Local1[i], clamp(t, 0, 1)))
```

缓存两套局部旋转，保持原局部位移和缩放，按骨链顺序求姿态。这样角色转身时尾巴跟随父骨，每帧从参考姿态计算可避免旋转累积。如果在其他朝向采集直尾，先用参考朝向到当前朝向的旋转 `A` 将数组换为 `A * D[i] * inverse(A)`。若 FBX 的导入轴向发生变化，需要重新确认换基。

下列数据为数学重建的 UE 世界坐标，单位为厘米。第 12 节末端是 `LD_TailEnd` 的起点。用于对照骨骼位置时，UE 骨骼插槽通常返回该骨的起点。

|检查点|X|Y|Z|
|---|---:|---:|---:|
|第 1 节起点|−9.00|0.00|85.35|
|直尾第 12 节末端|−141.00|0.00|85.35|
|局部球面插值 50% 时第 12 节末端|−107.32|−41.39|78.76|
|卷尾第 7 节末端|−42.64|−19.20|26.59|
|卷尾第 12 节末端|−52.31|−31.50|55.80|

## 从原始动作重建数据

在此目录打开 PowerShell 并运行以下命令。脚本仅在独立 Blender 后台进程的内存中调整姿态，保持原始工程不变，重新生成同目录的 `TailCurl.inl` 和 `TailCurl.json`。

```powershell
& 'C:/Drives/3DArt/modeling/blender5.2/blender.exe' --background --factory-startup --disable-autoexec -t 3 'C:/Drives/3DArt/三维美术资产/角色模型/拉塞塔/龙翼直尾精修版/Laseta.blend' --python-exit-code 7 -P .\export_tail.py
```

全程将 `Tail clearance` 置零。脚本分别采样直尾、`Tail curl = 1` 的约束结果和 `Tail curl = 0` 时的动作结果，避免重复施加卷曲。Blender 5.2.0 LTS 验证中，约束与动作之间的最大骨端偏差为 0.0000100 cm，经四元数重建的骨链最大骨端偏差为 0.0000217 cm。此处数值仅对应离线验证，UE 中的实际导入朝向和网格表现需结合场景检查。
