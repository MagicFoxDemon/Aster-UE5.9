# 拉塞塔 · 刘海阴影深度

在 `/Game/AO051/MI_AO_Petal` 中，**FringeShadowDepth 默认是 1.15**。设为 1.00 可恢复原来的合并效果。两版都保留同一张三方向刘海 SDF、原有的面部暗色和 0.80 的投影强度。看眉毛上方和中央发尖下方，暗面能辨认出一层更深的发影。

[![拉塞塔逆光实拍，左为 1.00，右为 1.15](Comparison.png)](After/Shade.png)

[离线对照](index.html) · [面部规范](../../Docs/FaceSpec.md) · [主光与阴影合并](../../Docs/ShadowStandard.md) · [复核记录](check.json)

## 九组 UE 5.9 实拍

每一组都采用相同的相机、光照和曝光设置。两版均开启 Chroma、Silk 珍珠、Aster Eye 与 Nocturne 自动适配。下表链接直接打开 2560 × 1440 原始 PNG。

| 场景 | 原版 1.00 | 默认 1.15 | 观察位置 |
|---|---|---|---|
| 逆光暗面 | [原图](Before/Shade.png) | [原图](After/Shade.png) | 看两眼之间的发尖和眉毛上方 |
| 侧逆光 | [原图](Before/Profile.png) | [原图](After/Profile.png) | 看发影沿额头弧面过渡 |
| 右侧光 | [原图](Before/East.png) | [原图](After/East.png) | 看亮面与阴影的接缝 |
| 左侧光 | [原图](Before/West.png) | [原图](After/West.png) | 看两类阴影相交时的层次 |
| 正光亮面 | [原图](Before/Sun.png) | [原图](After/Sun.png) | 确认原有亮面保留 |
| 拂晓 | [原图](Before/Dawn.png) | [原图](After/Dawn.png) | 检查低角度来光 |
| 海边夜灯 | [原图](Before/Night.png) | [原图](After/Night.png) | 检查 Nocturne 下的额头和眼周 |
| 关闭刘海影 | [原图](Before/Off.png) | [原图](After/Off.png) | 两版都将 CPD 26 设为 1 |
| 全黑 | [原图](Before/Black.png) | [原图](After/Black.png) | 两版 RGB 峰值均为 0 |

下载本目录后，打开 `index.html`。按 1、2 切换单版，3 拖动分界，4 同步并排，0 恢复全幅。左右方向键切换机位。

## 参数与复核

1.15 是[面部材质](../../Pipeline/AO/PetalAO.ush)中线性暗端的上限。刘海覆盖且脸部完全背光时，线性底色最低可到原值的 85%。半影按覆盖率过渡，主光可见度仍按原有规则合并。最终屏幕亮度还会受间接光和后期影响。

- `38-FringeLab.cmd -VerifyFringe` 回读面部实例、贴图与材质参数。修改源码后，运行 `38-FringeLab.cmd` 更新面部父材质。
- `39-FringeStudy.cmd` 复拍两组各九张。原版临时覆盖材质参数，新版读取已保存的默认值。检查通过后更新同名 PNG、缩略图和校验记录。顶部是本次发布的相册截屏。
- `40-FringeAudit.cmd` 通过 Python、NumPy 和 Pillow 离线复核 PNG 散列、全黑画面和对照数据。统计区取原图坐标 [880, 1648) × [384, 928)，按 16 × 16 像素分块，比较原版减新版的显示亮度均值，`maxBlock` 为最大的亮度下降值，`tiles` 为下降超过 3 个色阶的块数。两次实拍允许少量时域采样波动。
