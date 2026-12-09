# MAP-018 Agent接入说明

以本包为独立开发基线，不需叠加MAP-017。`data/manifest.json`、`data/tiles`、`native_dem`、`politics`、`landscape`、`water_art`、`settlements`保持旧数据。`near/manifest.json`增加3条父块记录，`relief/manifest.json`同步。地理ID及投影不变。

- `MultiNear.select(manifest, nearManifest, cx, cz, span)`：选取至多4个父块，180地图公里外返回空列表。
- `MultiNear.plan(manifest, [{p,h}], cx, cz, span)`：共享三角形预算，输出子块`parent/id/x/z/i/j/n/adj`与上界。`h`为父块1025²小端int16米。入场前必须做 `NearTerrain.checkBoundary`。只有完整公共边相同时允许精细跨父块拼接；否则使用4段/子块的公共粗边。非激活父块仍采用粗格16段。
- 保持 `TerrainLOD.geometry` 的全局晶格坐标及原有shoreAdjust，勿重复应用湖岸高度修正。
- `viewer.js`负责当前目标、异步读取、加载失败保留粗模、mesh释放以及刷新实际三角网格高度查询。`detailLayer.setNear`仍只处理最近一块法线贴图；下一轮可设计多父块坡面纹理图集。
- 检查 `multi_near_test_results.json` 与验证报告。实机需测试快速跨块拖动、放大缩小、故障请求、贴地和GPU性能；CPU验证不替代Unity。现有LOD预算只计算地形，不包括树木建筑。
