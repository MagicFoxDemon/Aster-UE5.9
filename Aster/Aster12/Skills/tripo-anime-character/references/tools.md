# 本地工具与母版选择

## 读取选定文件

先核对用户明确指定的输入。下例在 Windows PowerShell 中运行。把路径变量换成本轮的真实文件。脚本位置优先按当前 SKILL.md 所在目录解析，用户级安装在默认位置时也可这样调用。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skillDir = Join-Path $base 'skills\tripo-anime-character'
$inspect = Join-Path $skillDir 'scripts\inspect_asset.py'
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python $inspect -- $model --report $newJson
```

- `$blender` 是已经核实的 Blender 可执行文件。先看项目设置、BLENDER 和 PATH。脚本在独立后台进程里载入一个文件，不连接用户正在编辑的场景。
- `$model` 是一个明确的 .blend、.fbx、.glb 或 .gltf。每次给 `$newJson` 使用已存在目录下的新 .json 路径，省略 `--report` 则输出到终端。对带 VRM 设置的 .blend 可加 `--enable-vrm`，在读入前加载已安装的 VRM Add-on。需要的插件不可用时，仍可检查几何，但不要据此断定物理不存在。
- 直接检查已导出的 VRM 1.0 时可用 `python $inspect $vrm --report $newJson`。只需 Python 3 标准库。不下载内容。它检查容器、预设和自定义绑定计数、索引、非零默认值、LookAt 及弹簧概要。空 neutral 可以是正常中性脸。此检查不能证明动作或碰撞有效。
- 重点核对骨架根节点、非中性姿势、活动形态键、丢失贴图、UV 层、边界、无权重和未归一化顶点。影响数仅统计与当前可变形骨同名的顶点组。`--limit` 默认 4，仅用于提示。负 UV 方向、开放边界、独立分件以及鼻尖特殊反面逐项判断。报告读取活动场景的基础网格，不测 UV 重叠、最终细分、外观或穿插。
- 读入只为检查，不保存模型。若导入器可能解包纹理或创建旁文件，先在工作目录放入资产与依赖副本。另保留一份同机位图用于修改后对比。

## 将身体权重试传给新衣

[skin_outfit.py](../scripts/skin_outfit.py) 是 Blender Python 模块。只用于同一世界空间、同一绑定姿势、已经贴合、尚未绑定的衣装网格。以下变量由本轮资产检查确定。不要原样猜测物体名。以下例子在后台工作副本的 Python 脚本里调用。

```python
import sys
from pathlib import Path
import bpy

# skill_dir 为 SKILL.md 所在目录，body_name 和 garment_name 为本次实际对象名称。
sys.path.insert(0, str(Path(skill_dir) / "scripts"))
from skin_outfit import transfer

body = bpy.data.objects[body_name]
garment = bpy.data.objects[garment_name]
# area 为身体来源区的顶点组名。独立身体网格也可以用 None。
_, stats = transfer(body, garment, region=area, limit=limit, max_gap=gap)
print(stats)
```

- 先检查三角形来源、距离中位数、P95、最大间距、影响骨列表、无权重顶点和距离异常点。gap 按场景世界坐标指定，首次未知可用 None。来源区只纳入三个顶点掩码均不低于 0.5 的三角形。若身体和脸在同一网格，明确限定身体区域。
- 先处理干扰项。重合内外层、身体错误侧、腋下靠近袖筒、宽松下摆和固定扣件需分区。脚本读取基础网格，修改器、绑定空间、父级非均匀缩放或约束改变所见位置时，先在副本里建立对齐的参考网格。不要自动清掉已有绑定。
- 试算符合预期才用 `new_obj, stats = transfer(body, garment, region=area, limit=limit, max_gap=gap, create=True)`。函数在当前集合新建带蒙皮的衣装副本，不保存文件、不隐藏输入。处理结果时隔离旧件，避免叠加。调整刚性件和局部权重，核对姿势与动作后由助手将验收版保存到新文件。
- 已有绑定的衣服按问题区域局部修。这个工具不替代重布线、衣装贴合、动态裙摆绑定或动作检查。

## 复用已有母版

按用户指定的项目选择保留骨架、贴图和驱动的母版。预览姿态与实际绑定姿态分别检查，保留实时物理配置。动作回放用的烘焙副本仅用于参考。

[模型检查脚本](../scripts/inspect_asset.py) 与权重模块可独立使用，无需示例工程。
