# 新纪元 MAP-022 · 战略地图整体排版 v0.1
基于 MAP-021 的完整独立累积静态地图包。无动态单位、经济或世界模拟。

## 运行
解压，运行 START_MAP.bat（Windows），或 `python -m http.server 8765`，访问 http://localhost:8765/。需要支持 WebGL2。左键拖动、滚轮缩放、右键旋转、单击查询。自然/国家/行政规划/史实控制点切换。离线回退不等于实时运行。

## 本轮
- `strategic.js` 统一标签级别、面积阈值、优先级、实际 Canvas 文字宽度测量、确定性排版、城市锚点标记及四方向候选标签；同一屏幕碰撞系统统一国家、规划区、聚落和自然地名。无法安放的名称自动隐藏；保留所有原始位置。村庄仅视野≤65地图km才出现。
- 增加10个手工布置的大陆海域/山脉参考标签（非边界或历史归属数据），随模式与缩放显示。右下比例尺为投影地图km（不是经纬大地测量距离），箭头为投影网格北向，随旋转和俯角修正，不代表各处真北。
- 政治填色降低不透明度，区域色差及大陆行政线减弱，国家轮廓仍保留。未知区域与争议区域仍用原有ID，无新史实数据。
- 远景在已有高程上加入渐变的高山浅色调（模拟积雪视觉，并非观测雪线），近景不改动。没有修改地形几何。
- 五张 MAP-022 CPU 离线图：Europe_StrategicTerrain、Europe_StrategicPolitical、Europe_StrategicAdministration、Tuscany_StrategicAdministration、Florence_StrategicTerrain。现有其他地区图仍为继承的旧预览。

## 复现
`node tools/test_strategic.cjs`；`node tools/test_detail.cjs`；`node tools/test_political.cjs`；`node tools/test_boundary_detail.cjs`。
`node tools/export_integration_views.cjs /tmp/map022 Europe`（另导出 Tuscany、Florence）；`python tools/render_strategic.py /tmp/map022`（需 NumPy、SciPy、Numba、Pillow、Noto Sans CJK）。CPU 使用与浏览器相同的 JS 标签排版函数，字体、纹理筛选、坡面采样及GPU渲染可能不同。

## 局限
大地图边缘裁切、混合年代政治底稿、地理覆盖不足等仍未修复，行政规划不是历史行政区。标签排版为屏幕空间即时计算，缩放时可能跳变；地图图例和比例尺不代表地理测量。没有取得新 DEM，没有运行 WebGL2 GPU 实机或 Unity；离线图不是实时截图。参见 VALIDATION.md。静态开发优先。
