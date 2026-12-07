# 托斯卡纳战略沙盘（1450）

《新纪元》的区域级沙盘地图：佛罗伦萨周边 87 个村镇、5 个政体、18 个行省、97 条道路，可直接导入 Unity。

**先读哪份**：

| 想做的事 | 读这个 |
| --- | --- |
| 把地图接进 Unity | `导入指南.md`（字段对照、y 轴翻转、进出流程） |
| 了解设计与机制 | `设计说明.md`（对标骑砍/CK 的做法、字段表、遭遇与人口） |
| 看当前进度与待办 | `进度.md` |
| 看成果 | `art/toscana_1450.png`（政体）、`art/toscana_1450_provinces.png`（领土） |

## 数据

`data/` 下 7 个 JSON：

| 文件 | 内容 |
| --- | --- |
| `meta.json` | 图幅、投影参数、贴图尺寸 |
| `locations.json` | 87 个地点：坐标、类型、等级、政体、行省、地形、服务、人口、出产 |
| `roads.json` | 97 条道路：两端、模式、km、天数、地形、危险度、主干/次级 |
| `polities.json` | 5 个政体 |
| `provinces.json` | 18 个行省 |
| `encounters.json` | 18 张遭遇表（6 地形 × 3 危险度）、20 类事件 |
| `link.json` | 与欧洲图的进出映射（7 条） |
| `manifest.json` | 各文件字节数与 sha256，用于核对导入版本 |

## 生成与校验

```powershell
$py = 'C:\Users\21487\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

& $py tools/map/build_toscana_map.py      # 数据 + 两张图 + manifest
& $py tools/map/build_encounters.py       # 遭遇表

& $py tools/map/check_map_data.py docs/大地图/toscana/data   # 结构一致性
& $py tools/map/check_links.py                               # 与欧洲图衔接
& $py tools/map/check_sea_clipping.py docs/大地图/toscana/data  # 海路穿陆
& $py tools/map/check_travel.py                              # 旅行时间合理性
& $py tools/map/check_encounters.py                          # 遭遇表完整性与频率
& $py tools/map/check_campaign.py                            # 3D 产物：网格/预制件/摆放/高程
& $py tools/map/check_provenance.py                          # 一级地图边界来源与可信度
```

当前全部通过：数据 0 错误、衔接 7/7、海路 0 穿陆、旅行 7 条主要路线在区间内、遭遇 18/18 覆盖。

## 已知限制

- 坐标来自公开地名的近似值，**不是测绘成果**。
- 地形基于 Terrarium DEM（2221×2406）；河流主干为手绘近似。
- 行省色块与省界是「最近地点」的 Voronoi 近似，**不是史料边界**。
- 道路是战略示意，没有高程、渡口、季节封路。
- 遭遇、人口、服务是玩法设定，不是史料。

## 交付与核对

- 全量文件哈希清单：[docs/大地图/交付清单.md](../交付清单.md) 与 [delivery_manifest.json](../delivery_manifest.json)
- 重新生成：`python tools/map/build_delivery_manifest.py`

## 还没做
- **Unity 导入验证**：等 Codex 释放 Unity 与 `Assets/` 后实际导入并截图。数据与指南已就绪。
- **PBR 贴图**：石材、瓦面、木材的法线与粗糙度贴图，现在全是纯色材质。
- **建筑精度**：窗户仍是贴片，屋顶缺瓦楞，墙角缺石。
- **动态元素**：炊烟、旗帜飘动、昼夜光照。
- **欧洲图 3D 化**：目前只有托斯卡纳区域是 3D 沙盘。

## 三维资源在哪

3D 沙盘在 `campaign/` 与 `terrain/` 下，用法见 `导入指南.md` 第二节。核心是：

- `terrain/heightmap.png`（16 位高程）、`terrain/splat.png`（四层权重）、`terrain/detail_*.png`（可平铺细节）
- `campaign/terrain.fbx` / `terrain_low.fbx`（高低两档）、`campaign/settle_*.fbx`（聚落变体）、`campaign/placement.json`（摆放数据）
