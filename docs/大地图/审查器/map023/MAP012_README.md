# 《新纪元》MAP-012 · 静态地图精细区划 v0.1
继续暂停所有动态世界功能。基于 MAP-011 完整原型，只修改显示层、静态地名和局部行政边界。原始地形、森林、田野、水系、城镇和历史记录不变。

## 运行
解压进入本目录，执行 `python -m http.server 8765`，在支持 WebGL2 的浏览器打开 `http://localhost:8765/`。选择托斯卡纳、佛罗伦萨或博登湖，然后切换行政规划模式。局部编号图和边界距离图按需载入；离开局部范围或返回自然模式会释放资源。加载失败保留大陆底稿（刷新后可重试）。右键旋转、左键拖动、滚轮缩放、单击查询。默认欧洲国家旧底稿。

## 本轮内容
- 三个2048×2048局部图层，每处独立政治编号、地方区编号、边界距离纹理。佛罗伦萨80×80、托斯卡纳320×320、博登湖240×240地图公里。从原始矢量重绘，不是旧栅格插值。
- 使用原有编号与重叠规则，未分配地区仍未分配。边界距离以半格界面为零点，四分之一纹素编码；局部线宽按屏幕采样变化，实际GPU效果待验收。
- 选择镜头能覆盖的最细局部图层，未覆盖则使用大陆图层。单次激活一个局部图层；三张RGBA8纹理若展开约48 MiB，不含上传临时空间、其他纹理或请求切换峰值。无全欧高精度区划覆盖。
- 同一图层供显示与点击查询，增加托斯卡纳具名地方规划区标签。实际地名与规划区标签不代表历史归属考证。
- 新图：Florence_LandscapeAdministration.jpg、Tuscany_LandscapeAdministration.jpg、Lakes_LandscapeAdministration.jpg、Tuscany_BoundaryCompare.jpg；使用MAP-011实际导出网格与本轮区划数据的CPU近似渲染。其他图片是继承的旧预览。

## 复现
`python tools/build_boundary_detail.py`（numpy/Pillow/scipy/rasterio/shapely/affine）生成局部图层；`python tools/validate_boundary_detail.py` 核查；`node tools/test_boundary_detail.cjs` 测试调度与资源失败；`node tools/test_political.cjs`、`node tools/test_static_art.cjs`、`node tools/test.cjs` 复测继承功能。
`node tools/export_landscape_views.cjs /tmp/map012_views` 后 `python tools/render_landscape.py /tmp/map012_views` 生成三张实际网格CPU预览（另需numba与本地CJK字体）。

当前不是史实行政地图，未增加真实高程/新湖岸/历史领地数据。实机GPU与Unity性能尚未验收。详见 VALIDATION.md、INTEGRATION.md、STATIC_ACCEPTANCE.md。
