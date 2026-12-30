---
name: aster-bloom-skin
description: 为 Aster 的二次元角色制作、重绘或检查 Bloom Skin 身体控制贴图、固有色和换装接触图。适用于给定 Blender 模型、身体 UV 或已有 SkinPaint、PaintAndContact、六张分离图时的美术处理。
---

# Aster Bloom Skin 身体贴图

先查当前角色的身体材质、UV、面颈接缝和服装版本。按[身体绘制与交付](references/bloom-skin.md)先判断是否需要新图。成品彩绘保留原画，已有血色处减弱或关闭额外血色。自制简化底图按需补画。仅在采用重绘版时交付可编辑通道和两张打包图。换装保留已验收的身体图，按需更新接触图。已有美术手修时保留副本。

- 用 [bloom_uv.py](scripts/bloom_uv.py) 从 Blender 副本导出 UV 线框、定位数据和可选的接缝检查。
- 用 [bloom_maps.py](scripts/bloom_maps.py) 初始化、拆分、打包并逐通道核对线性数据。只做检查时用 check。
- 在 Aster12 检出中，默认样板位于 Pipeline/Bloom/Layers/Paint，运行规范见 Docs/BloomPaint.md。该样板的解剖坐标只适配拉塞塔。需要补画的角色按自身中性网格和 UV 定位。

仅处理用户指定的资产与交付范围。区分在源图上验证的项目、在 Blender 检查过的项目和实际 UE 复测结果。
