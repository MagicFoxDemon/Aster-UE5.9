# 拉塞塔 · 衣装材质分区

这六张图均为 1024 × 1024 单通道 8 位线性数据，使用 UV0。它们只选择材质响应，保留既有颜色图、AO、网格和槽位。每个像素数值等于分区号乘以 32。UE 使用 Grayscale、sRGB 关闭、Clamp、Nearest 和 NoMipmaps。材质按 `round(sample.r * 255.0 / 32.0)` 还原编号。分区号不连续，避免双线性过滤和自动平均 mip。

| 编号 | 灰度 | 归类 |
| --- | --- | --- |
| 1 | 32 | 蓝银大甲片、银护臂、护膝、侧甲、铰轴 |
| 2 | 64 | 亮银雕花、胸针托座、扣框、铆钉与银边 |
| 3 | 96 | 棕色皮带、手套、靴面、鞋带与皮革束环 |
| 4 | 128 | 象牙褶裙与衬布 |
| 5 | 160 | 琥珀主石 |
| 6 | 192 | 后颈金色连接钉 |
| 7 | 224 | 暗皮鞋底、鞋跟及暗色扣眼 |

## 拉塞塔 UV 定位

- 在 LA_Trim 内取 `q = (UV0*1024 - float2(4,306)) / float2(358,344)`，只作用于 ID 5。琥珀为经纬 UV，U 周向一圈，正前位于 q.x = 0.25，q.y 从底部 0 增至顶部 1。宝石中心世界坐标约为 Blender 米制 (0, −0.04125, 0.78847)。
- 在 LA_Pleats 内取 `q = (UV0*4096 - float2(10,10)) / float2(4076,1134)`，只作用于 ID 4。裙外侧从腰至裙摆为 q.y = 0–1，正前位于 q.x = 0.5。外侧 16 褶，反折内侧位于原图 V 约 1147/4096 至 1502/4096。布料高频细节在远处需要逐像素衰减。
- LL_Gauntlet_Boot 的右下方是两手共用的手套岛，左右靴和护臂分别成对共用。不要按整个图集统一赋予金属参数。

## 重建与检查

[build_ids.py](build_ids.py) 读取原始 Paint 目录的 Armor_Index.csv 与 Lower_Index.csv。两个索引都未列出的手套和衬布按源网格的实际 UV 包围框补入。各裁片间按最近矩形延展编号。最紧的混合材质边距位于靴子与护臂图集，分辨率为 1024 时距边界至少 1.5 个像素。[charts.json](charts.json) 保存原始像素范围和逐片分类，目录内 PNG 带 ID 后缀。换新角色需重写对应的材质名、裁片表及编号逻辑。

用含 NumPy 和 Pillow 的 Python 运行 `python build_ids.py --paint "源模型目录\Paint"` 后，再用 Blender 运行 `blender -b "源模型目录\Laseta.blend" --disable-autoexec --python-exit-code 2 -P check_uv.py`。脚本写入该目录，不保存 Blender 源模型。[check_uv.py](check_uv.py) 按 Non-Color 读取 PNG，检查每个三角形完整落在同一裁片内、各个 UV 顶点采样编号正确、所有图集区块都对应几何。[verified.json](verified.json) 记录实测的 133 个分区与 124,856 个三角形。
