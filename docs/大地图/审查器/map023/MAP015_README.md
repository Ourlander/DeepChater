# 新纪元 MAP-015 · 森林与地域植被 v0.1
静态地图迭代，动态功能暂停。继承 MAP-014 完整地图与区划，仅重构植被网格与林地着色。
## 运行
解压到独立目录，在该目录执行 `python -m http.server 8765`，使用支持 WebGL2 的浏览器访问 `http://localhost:8765/`。自然景观开关继续有效。旧版本预览图仅作历史记录，新图为 `*_ForestArt.jpg` 和 `*_ForestCompare.jpg`。
## 变化
- 三类艺术化树木：针叶树、阔叶树、柏树；三级网格复杂度、种子驱动的冠幅轮廓与色调。柏树依据偏南位置和高度的粗略规则，不是地理物种实测分布。
- 近/中/远景候选点间隔0.15/0.34/1.0地图公里；采用林地权重、农田避让、城镇避让及中心优先筛选。已绘制道路和河段的中心网格占位以及湖泊轮廓排除。不能保证全部树冠不跨水面或道路。
- 单次近景景观更新上限12000棵、森林42万三角形；在预算不足时跳过候选模型。旧landscape/meta.json原样保留，其中8500是MAP-010历史参数；当前预算以landscape.js为准。
- 独立林冠明暗纹理随像素覆盖范围淡出，不增加GPU纹理采样器。保持所有行政、水系、高程及建筑数据不变。
## 复现
Node执行 `node tools/export_landscape_views.cjs /tmp/map015_views`，Python执行 `python tools/render_forest.py /tmp/map015_views`（numpy、scipy、Pillow、numba、Noto CJK字体）。CPU近似渲染，不等同GPU效果。
测试见 VALIDATION.md；建议在正式Unity工程先验收森林分块、实例化、GPU画质及帧率，现有浏览器模型为合并的非索引网格，尚非优化完成版。
