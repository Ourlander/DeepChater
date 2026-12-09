# 新纪元 MAP-014 · 静态地表重构 v0.1
动态开发暂停。继承 MAP-013 的连续地形、区划、聚落、森林和水系。只修改地表色彩与材质混合。
## 运行
解压至独立目录，执行 `python -m http.server 8765`，在支持 WebGL2 的浏览器访问 `http://localhost:8765/`。地表细节默认打开；关闭回到继承的旧大陆底图，但不是完整 MAP-013 画质切换。地表美术图加载失败或设备最大纹理尺寸小于4096时保留原近景颜色图。旧离线图仍保留，不代表本版效果；新离线图为 `*_SurfaceArt.jpg`、`*_SurfaceCompare.jpg`。托斯卡纳新版图为行政规划模式，佛罗伦萨、博登湖为自然模式。
## 变化
- 新4096×2560艺术化地表反照率图：从既有高程与林地权重计算草地、山地、浅色高山和色彩变化。独立海岸遮罩不变；不是实测土地利用。
- 全缩放范围使用新地表底色，利用既有坡面法线与纹理细节。新林地独立着色，田野增强，农田坡度过滤除去12倍垂直夸张的影响（地图投影比例仍为原设定）。
- 保留原始地理与区划，不改城市、树木或水面模型。新增艺术参数不等于地理考证。
## 复现
`python tools/build_surface_art.py` (numpy, scipy, Pillow)。`node tools/export_landscape_views.cjs /tmp/map014_views` 然后 `python tools/render_surface_art.py /tmp/map014_views` (另需numba及CJK字体)。本轮使用此前相同场景的实际网格导出 `/tmp/map011_views`（同一地形与景观），CPU 近似渲染不等同于 GPU。对比使用 MAP-013 同镜头离线图。
