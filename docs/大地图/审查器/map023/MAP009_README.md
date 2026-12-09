# 新纪元 MAP-009 · 自然景观与道路水系 v0.2
MAP-008 完整独立升级，保留原国家/行政规划/已核对城市控制图层和252聚落配置。新增森林农田材质、低多边形树木、贴地陆路及河流，非正式历史地图。默认仍为国家旧底稿。

## 运行
解压完整目录，运行 `python -m http.server 8765`，在支持 WebGL2 的浏览器访问 `http://localhost:8765/`。选择托斯卡纳或佛罗伦萨近景，再选自然模式，点击“自然景观与水系”切换。行政规划模式仍可显示景观。鼠标左键拖动、滚轮缩放、右键旋转。离线回退图不能交互。浏览器政治图层依旧需要最大纹理尺寸>=6144。

## 实际内容
- 2048×1280艺术化林地/农田/陆地遮罩；512×512可平铺农田纹理。使用现有低精度高程、坡度、聚落距离及确定性噪声，不代表1450土地利用。
- 原始地图路线与现代河流投影裁切后共2648条：183主路、496次级路线、1854小道、115河流（含阿尔诺示意）。非经过历史考证的导航网。不显示海路。v0.2 增加85个裁切后现代来源湖泊面、8192×5120独立水系纹理；近景使用三维河流线带，超过420地图公里切换到加宽的符号化河流纹理。湖泊是地形着色，尚未做水平水面。
- 近中景最多4500棵象征性微缩树及12000条细分线段，理论新增几何上限186000三角形。不是实际帧率。超过420地图公里关闭3D景观；远景保留林田区域色彩，近景强化覆盖与田块纹理。
- 树木与道路顶点采样实际可见地形，内部规则三角形用重心插值，边界过渡条使用实际射线。路径跨越三角形时仍可能出现断点、悬空/穿插等细小视觉问题，桥梁未建模。
- 世界坐标锁定的布局，分级采样、视野量化与缓存，旧几何释放。跨LOD并非无缝过渡，树木数量/大小可能跳变。

## 预览与复现
`Tuscany_Landscape.jpg`、`Florence_Landscape.jpg`、`Tuscany_LandscapeAdministration.jpg` 及 `Lakes_Landscape.jpg`、`Lakes_LandscapeAdministration.jpg` 使用实际Three.js网格离线导出，CPU近似材质与光照；不是实机截图。原有MAP-008预览保留作为回退。
`python tools/build_landscape.py` 使用包内继承来源。`node tools/test_landscape.cjs`；`node tools/export_landscape_views.cjs /tmp/map009_views`；`python tools/render_landscape.py /tmp/map009_views`。依赖Python numpy、Pillow、scipy、shapely、numba；Node 22。中文预览需Noto CJK字体。

完整历史政区未补齐、真实30米DEM未取得、实时GPU及Unity未验证。参见 INTEGRATION.md、VALIDATION.md、THIRD_PARTY.md。
