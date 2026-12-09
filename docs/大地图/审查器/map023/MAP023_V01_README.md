# 新纪元 MAP-023 · 历史战略地图融合版 v0.1
完整独立累积包，以 MAP-022 为工程基线，吸收用户提供的 DeepChater_MAP006_v0.6 的历史地图美术方向，不移植其动态系统。

## 运行
解压整个目录，Windows 双击 START_MAP.bat，或在目录中执行 `python -m http.server 8765`，访问 http://localhost:8765/。需要支持 WebGL2 的浏览器。左键拖动、滚轮缩放、右键旋转、单击查询。四种地图模式、地图定位菜单、显示与审查菜单。离线回退不是实时渲染。

## 融合内容
- 原有大陆与连续近景地形、森林、农田、水系、建筑、静态桥梁、多级区划及点击 ID 均保留。
- `detail.js` 在 300–1800 地图km视野渐变加强坡面光影与已有底图色彩，近景不加此远景效果。
- `politics.js` 增强大陆政治色彩，保留地形光影；`landscape.js` 远景深蓝海色，近景保持原色。没有新增纹理采样器。
- `strategic.js`、`viewer.js` 提高国名层级、采用衬线字体回退，保留统一碰撞排版。`index.html` 使用深绿、暖金历史风格，并收纳定位与审查按钮。字体使用设备字体，不附带字体文件。
- 本轮5张实际网格CPU离线渲染：Europe_AtlasTerrain.jpg、Europe_AtlasPolitical.jpg、Europe_AtlasAdministration.jpg、Tuscany_AtlasAdministration.jpg、Florence_AtlasTerrain.jpg。其他图片为历史版本留档。

## 复现
`node tools/test_strategic.cjs`、`node tools/test_detail.cjs`、`node tools/test_political.cjs`、`node tools/test_boundary_detail.cjs`、`node tools/test_relief.cjs`、`node tools/test_farm.cjs`、`node tools/test_site_integration.cjs`。在任意目录导出 Europe、Tuscany、Florence 网格（`node tools/export_integration_views.cjs /tmp/map023_fusion Europe`，另两地同理），再 `python tools/render_atlas.py /tmp/map023_fusion`。离线渲染需 NumPy、SciPy、Numba、Pillow 与 Noto CJK 系统字体。

## 局限
本融合分支没有纳入另一个 MAP-023 ContinentalGeography 实验分支。没有新 DEM、历史疆界或正式建筑资产；原地图覆盖不足、边缘裁切、近景比例与历史归属问题仍在。CPU 图与 GPU 着色、字体及采样可能不同；没有完成 WebGL2 实机及 Unity 验收。不是 Unity 项目。继续静态地图优先。
