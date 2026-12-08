# -*- coding: utf-8 -*-
"""打包地图文件，方便发给别人。

包含：codex-map3d 主页面与全部依赖、数据文件、生成脚本、说明文档。
不包含：卫星/高程缓存的 .npy（几个 GB）、瓦片目录、__pycache__。
"""
import io
import os
import sys
import zipfile

ROOT = r'F:\文艺复兴游戏开发'
OUT = os.path.join(ROOT, '交付', '新纪元-地图包-20261208.zip')
README = os.path.join(ROOT, '交付', '地图包说明.md')

MUST_DEPENDENCIES = [
    'docs/大地图/审查器/three.min.js',
    'docs/大地图/审查器/vector_l1.js',
    'docs/大地图/审查器/l1_provinces.js',
    'docs/大地图/审查器/l1_cities.js',
    'docs/大地图/审查器/l1_roads.js',
    'docs/大地图/审查器/l1_roads_natural.js',
    'docs/大地图/审查器/l1_water.js',
    'docs/大地图/审查器/l1_lakes_10m.js',
    'docs/大地图/审查器/l1_hamlets.js',
    'docs/大地图/审查器/l1_provinces_lod2.js',
    'docs/大地图/审查器/l2_vectors.js',
    'docs/大地图/审查器/l2_detail.js',
    'docs/大地图/审查器/l1_province_names.js',
    'docs/大地图/审查器/l1_armies.js',
    'docs/大地图/审查器/l1_land.js',
    'docs/大地图/审查器/l1_places.js',
]

README_TEXT = '''# 《新纪元》大地图 —— 文件包说明（2026-12-08）

## 一、这是什么

一张**可缩放、可旋转的 3D 战略地图**（网页版原型，不是 Unity 工程），
范围覆盖欧洲，可一路缩放到托斯卡纳级别；时间设定 1450 年。

## 二、怎么打开

1. 解压到任意目录（路径不要有特殊符号也可以，但**必须用本地服务器**，不能双击 html）
2. 在这个目录打开命令行，执行：

   ```
   python -m http.server 8765
   ```

3. 浏览器访问：

   ```
   http://127.0.0.1:8765/docs/大地图/审查器/codex-map3d/index.html
   ```

   如果解压后没有外层 `docs` 目录，路径相应改成 `codex-map3d/index.html` 所在位置。

操作：鼠标左键拖动平移，滚轮缩放，右键（或 Shift+拖动）旋转。

## 三、目录结构

```
docs/大地图/审查器/codex-map3d/     地图主程序
    index.html                      入口（渲染、相机、图层开关）
    layers.js                       图层：国界/行省/道路/河流/湖泊/城市
    settlements.js                  聚落 3D 模型（含托斯卡纳 87 个、无名小聚落）
    campaign.js / world-state.js    迷雾、时间、存档
    terrain.js                      地形网格数据（欧洲 + 意大利 + 拉齐奥 + 佛兰德斯四块）
    cartography.js                  政体/行省/城市图集
    city-tiers.js                   城市分级
    drape_europe.jpg                欧洲底图（卫星艺术化，8192×5120）
    drape_italy.jpg                 意大利底图（2048×2151）
    drape_lazio.jpg                 拉齐奥底图
    drape_flanders.jpg              佛兰德斯底图
    drape_france.jpg                法国区域 overlay 底图（4096×4678）

docs/大地图/审查器/                地图数据（被主程序引用）
    three.min.js                    three.js r149
    l1_provinces.js                 一级省格 860
    l1_provinces_lod2.js            二级省格 3410
    l1_roads.js / l1_roads_natural.js  道路（后者沿地形弯曲）
    l1_water.js / l1_lakes_10m.js   河流 163 / 湖泊 252
    l1_cities.js                    历史城市 172
    l1_hamlets.js                   无名小聚落 3410
    l2_vectors.js / l2_detail.js    托斯卡纳细节

tools/map/                          数据生成脚本（可选，能重跑）
交付/地图包说明.md                  本文件
```

## 四、数据来源与可信度（重要）

| 内容 | 来源 | 性质 |
| --- | --- | --- |
| 地形高程 | NASA SRTM / 欧洲 DEM | 真实数据 |
| 地形底图 | Esri World Imagery（卫星）+ 艺术化处理 | 真实数据，已做降饱和/晕渲 |
| 河流湖泊 | Natural Earth 10m | 真实（现代水系） |
| 城市位置 | 现代坐标对照历史城市 | 位置真实，年代为 1450 年设定 |
| 国界/政体 | 历史地理整理 | **近似**，非精确史料 |
| 行省/省格 | **算法生成**（Voronoi 风格） | **非史实**，仅作视觉分区 |
| 道路 | 按城市连接 + 地形扰动 | **示意**，非史料路线 |
| 无名小聚落 | 按省格代表点生成 | **纯为视觉密度，不是史料** |
| 森林 | 卫星底图自带植被 + 程序化补充 | 示意 |

**不要把这些行政区划和道路当成真实历史边界使用。**

## 五、当前状态与已知问题

已完成：
- 欧洲全图、连续缩放、旋转、迷雾、城市点击、时间推进
- 国界/行省/道路/河流/湖泊分层，颜色可区分
- 区域高清贴图（意大利、拉齐奥、佛兰德斯、法国）
- 托斯卡纳 87 个聚落有 3D 模型；其他地区城市已有模型，密度较低

已知问题：
1. 尚未覆盖高清贴图的区域（德意志、伊比利亚、巴尔干等）近看仍偏糊
2. 区域贴图与欧洲底图交界处有色调差
3. 道路是"噪声扰动"，不是真正按坡度寻路
4. 行省、道路、小聚落均为算法生成，不是史料
5. 海岸线/湖泊是现代数据，15 世纪海岸线与现代略有差异

## 六、想要继续改的话

生成脚本都在 `tools/map/`：
- `build_satellite_region.py` 下载区域卫星瓦片（Esri，公开服务）
- `build_tile_drapes.py` 按地形块生成贴图
- `build_l1_roads_natural.py` 道路沿地形弯曲
- `patch_codex_*.py` 对 codex-map3d 的补丁脚本

依赖：Python 3 + numpy + Pillow。
'''


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(README, 'w', encoding='utf-8', newline='\n') as f:
        f.write(README_TEXT)

    include = list(MUST_DEPENDENCIES)
    include.append('交付/地图包说明.md')

    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, 'docs', '大地图', '审查器', 'codex-map3d')):
        dirnames[:] = [d for d in dirnames if d not in ('__pycache__', 'evidence')]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT).replace('\\', '/')
            include.append(rel)

    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, 'tools', 'map')):
        dirnames[:] = [d for d in dirnames if d not in ('__pycache__', 'source', 'codex_map3d_review')]
        for fn in filenames:
            if fn.endswith('.py') or fn.endswith('.js') or fn.endswith('.md'):
                full = os.path.join(dirpath, fn)
                include.append(os.path.relpath(full, ROOT).replace('\\', '/'))

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        added = 0
        for rel in sorted(set(include)):
            full = os.path.join(ROOT, rel.replace('/', os.sep))
            if not os.path.exists(full):
                print('缺失（跳过）', rel)
                continue
            z.write(full, rel)
            added += 1
    print('打包完成 %s' % OUT)
    print('文件数 %d，体积 %.1f MB' % (added, os.path.getsize(OUT) / 1024 / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
