# 新纪元 MAP-019 · 精细农业景观 v0.1
完整累积地图包，以 MAP-018 为基线。仅静态地图；没有新增军队、商队、人物或船只。

## 运行
解压全部文件，Windows 运行 START_MAP.bat，或在解压目录运行 `python -m http.server 8765`，打开 http://localhost:8765/ 。需 WebGL2；不支持时回退标注过的离线图。佛罗伦萨自然模式、托斯卡纳行政规划模式有本轮新预览，其余预设可能显示旧版图。鼠标左键拖动、滚轮缩放、右键旋转。

## 本轮变更
- 2048×2048周期性农业材质，14地图公里重复周期，196个不规则田块图案，75麦田式、55牧场式、44葡萄园式、22果园式。田块、树阵、行距和田埂均为象征性比例，不代表真实地籍或1450年作物分布。
- 农业优先权基于现有艺术化林地/农田权重，减弱高农业权重区域的林地着色和树木候选，保持林地密集区域；全区总数可能因预算补充变化。没有更改土地覆盖原始权重、任何历史疆界或地形。无新增纹理采样器，保留原有农业材质作为 fields_legacy.png。
- 低坡度田块较清晰，坡度高时渐隐；使用同一地形法线和光影；河湖与政治图层顺序不变。温暖/冷色过渡按地图南北坐标艺术化生成，并非经纬度气候模型。
- 新预览为 Florence_FarmArt.jpg、Tuscany_FarmArt.jpg、Florence_FarmCompare.jpg，均CPU离线近似实际网格渲染。Farm_Atlas.jpg 是材质图集，不是地图。

## 复现与检查
`python tools/build_farm_art.py`（依赖 numpy/scipy/Pillow，Noto CJK 字体用于图集预览）。旧材质已保存，无需重建它。`node tools/test_farm.cjs`，`node tools/test_static_art.cjs`，`node tools/test_landscape.cjs`。`node tools/export_multi_views.cjs /tmp/map019 Florence` 后 `python tools/render_farm.py /tmp/map019 --only Florence`；Tuscany 同理。旧图需使用 MAP-018 的网格导出并加 --legacy-farm，确保同一镜头与地形；新版树木候选发生变化，渲染差异不只来自材质。CPU纹理过滤、光照是近似，非实时GPU截图。

## 限制
当前未获得新30/90米真实DEM，重复农业纹理不是真实农田边界；葡萄园、果园只是图案，不是已种植的3D果树，也没有新的农舍或农业模拟。现有地图行政区为规划版，真实历史疆界未完成。仍未实际验证GPU编译和Unity画质/帧率。第三方许可见 THIRD_PARTY.md。旧版本的历史渲染与文档保留。
