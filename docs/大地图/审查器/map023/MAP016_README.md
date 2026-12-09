# 新纪元 MAP-016 · 完整静态战略地图 v0.1
独立完整浏览器地图原型，包含MAP-001至015累积的当前地形、聚落、行政规划、植被和水系；不要求先安装旧包。动态世界开发暂停。

## 运行
1. 解压整个ZIP到独立目录，保留目录结构。
2. 在含index.html的目录执行 `python -m http.server 8765`（Windows也可双击 START_MAP.bat，macOS/Linux可运行 `sh START_MAP.sh`）。
3. 在支持WebGL2的浏览器访问 http://localhost:8765/。不要直接双击index.html；本地fetch可能被浏览器拦截。
4. 左键拖动、滚轮缩放、右键旋转。自然、国家底稿、行政规划、史实控制点四种地图模式可切换；预设含博登湖、加尔达湖、威尼斯海岸。禁用WebGL时显示离线预览，部分旧预设会回退历史图，图片标题标明版本或模式。

## 本轮最新预览
`Europe_WaterArt.jpg`、`Europe_WaterArtAdministration.jpg`、`Tuscany_WaterArt.jpg`（行政规划）、`Florence_WaterArt.jpg`、`Lakes_WaterArt.jpg`、`Garda_WaterArt.jpg`、`Coast_WaterArt.jpg`。均为实际三维网格CPU离线近似渲染，非实时GPU/Unity截图。其余图片为历次审查存档。

## 内容与限制
- 160块大陆地形、8个精细父块、252具名聚落、49个政治实体目录、4270算法规划区与18个托斯卡纳地方规划区；不是正式1450年历史疆界。原地图坐标与12倍高程夸张保持不变。
- 原85个湖泊面校准3个、补充6个，现91个；GSHHG中等分辨率现代岸线数据与参考湖面高度，不代表1450年实际岸线/水位。河流原路线仍为原地理参考/示意，不新增历史路线证据。
- 湖泊、海洋色彩根据距岸距离产生，不是测深数据。河流增加连续岸带；仍未完成真实河谷挖掘、精确海岸/潟湖重建、水面反射。
- 没有新增真实30米DEM，行政史料缺失、建筑低模与近景光影不足仍然存在。GPU着色器实际编译、实时交互、Unity实机与帧率未验证。没有动态系统。

## 复现
Node.js运行 `node tools/test_water_art.cjs`、`node tools/test_water.cjs`、`node tools/test_boundary_detail.cjs`。`node tools/export_landscape_views.cjs /tmp/map016_views` 导出实际网格；Python运行 `python tools/render_water_art.py /tmp/map016_views` 生成地区图，再运行 `python tools/render_water_art.py /tmp/map016_views --europe-only` 生成大陆图（numpy/scipy/Pillow/numba及环境中Noto CJK字体）。`tools/build_water_art.py` 是可选水系生成工具，另需basemap-data 2.0.0、opencv-python、shapely；运行地图无需这些依赖。旧测试与旧生成器保留供追溯，不应直接覆盖当前水系。

数据许可见THIRD_PARTY.md，继承地图第三方发布权未清查，仅供开发审查。
