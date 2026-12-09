# MAP-011 接入说明
以 MAP-010 完整目录为基准，本轮改动 `landscape.js`、`politics.js`、`viewer.js`、`index.html` 和 `tools/render_landscape.py`；新增 `tools/test_static_art.cjs`、验收文档及预览。可直接使用完整目录；若手动合并需同时替换上述源码。不要覆盖原仓库的其他Agent成果。

`LandscapeLayer.groveAt(x,z)` / `landscapeMix(forest,farm,x,z)` 为地图显示权重，不是人口、林业产量或土地所有权。使用现有世界坐标（地图公里），保持相同公式。GLSL以连续纹理采样且随屏幕足迹淡出，JS用原有离散cover采样，因此分布接近而非逐像素一致。树木候选与树冠尺寸仅供艺术化显示。

`PoliticalLayer.set(mode,span)` 只控制显示，不修改区域编号和归属；行政色彩覆盖降低，仍从原有政治/行政ID纹理查询边界。边缘锯齿未根治。所有历史政治规则仍应与地图计算区分离。

Unity移植应保持同一坐标、实际网格法线和线性颜色空间。先完成实机着色器编译、资源加载和画质截图验证，再考虑动态系统。
