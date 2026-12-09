# Agent 接入 MAP-015
以MAP-014为底，替换 landscape.js 与 index.html，新增 tools/render_forest.py、tools/test_forest.cjs、forest_scene_stats.json、forest_test_results.json 和 forest_preservation.json；tools/test_landscape.cjs 仅调整预算断言。完整包可独立运行。
`LandscapeLayer.treeMesh(type,lod,H,seed,tone)` 输出局部坐标和RGB顶点色，`speciesAt` 艺术化分类，`lakeContains` 多边形中心点判定。现有 `create` API保持不变。Unity端建议把三种树模型按LOD/变体导入后做GPU instancing，不应每棵树每帧重建；本轮没有实际实现Unity版。
静态验收：三种缩放级别确认林冠连续且不遮蔽地名、河道、湖泊、田野及行政边界；检查道路与河流周围树冠穿插，检查地图移动时树木突变；在1080p/1440p实机记录帧率、峰值内存与重建耗时。森林密度/高度/树种均为艺术化参数，未经1450年土地利用考证。不得直接将其用于游戏资源量推断。
