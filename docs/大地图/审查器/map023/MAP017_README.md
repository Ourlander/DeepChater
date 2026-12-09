# 新纪元 MAP-017 · 完整静态地图与光影 v0.1
MAP-016 完整基线的独立可运行升级包；无需安装旧包。无人物、商队、军队或其他动态系统。

## 运行
解压并保留目录结构，在目录内双击 START_MAP.bat 或执行 `python -m http.server 8765`，用支持 WebGL2 的浏览器打开 http://localhost:8765/。左键移动/单击区划，右键旋转，滚轮缩放。“静态阴影”开关可对照。若不能初始化 WebGL，显示标记为离线的图片。部分预设仍为 MAP-016 或更早的存档；佛罗伦萨、托斯卡纳行政规划与博登湖有本轮新预览。

## 新增
`static_light.js` 使用固定太阳方向、2048²上限的深度纹理与3×3 PCF软边。地形、森林、聚落投影，路带与水面只接收。140地图公里以内完整显示，140–320渐弱，320以上停用。GPU不足16个片元采样器或纹理尺寸不足1024时禁用。相同镜头和遮挡网格使用缓存。使用原坐标、12倍高程夸张、已有地理及政治资料，无新DEM。

## 审查与复现
三张 `*_StaticLight.jpg`、三张 `*_LightCompare.jpg` 是同一实际网格的 CPU 离线近似渲染；并非GPU/Unity截图。Node测试：`node tools/test_static_light.cjs`、`node tools/test_water_art.cjs`、`node tools/test_boundary_detail.cjs`。依次执行 `node tools/export_landscape_views.cjs /tmp/map017_views Florence`（另两处 Tuscany、Lakes），再执行 `python tools/render_static_light.py /tmp/map017_views`。依赖 numpy/scipy/Pillow/numba 与 Noto CJK。旧版说明见 MAP016_README.md。

现存缺陷：仍有低模建筑、人工河道、粗糙地形与史料缺失，GPU着色器实编译和帧率未验收；本轮没有改变高程几何。历史疆界为混合年代底稿，行政为计算规划，不可直接初始化1450年政治数据。资料许可见 THIRD_PARTY.md。
