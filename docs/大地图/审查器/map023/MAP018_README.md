# 新纪元 MAP-018 · 连续近景地形 v0.1
MAP-017 的独立累积升级包。不需要安装旧版本。仅静态地图；不开发人物、军队、商队或船只。

## 运行
解压完整目录，运行 START_MAP.bat 或 `python -m http.server 8765`，在支持 WebGL2 的浏览器中打开 http://localhost:8765/。左键拖动、滚轮缩放、右键旋转、点击区划。使用“意大利跨块近景”预设观察本轮变化；“近景几何”开关可退回大陆LOD（不是严格的MAP-017单块模式）。若 WebGL 初始化失败显示有标注的离线图；非所有预设均已重绘。

## 本轮变化
- `multi_near.js` 在180地图公里及以内按距离选择最多4个精细父块，统一分配650000个地形三角形上限。父块包含4×4子块，分级16/32/64/128/256。原始父块8块，恢复已有Italy源覆盖的5_6、5_7、7_5后共11块。新增数据由旧DEM重采样，不是新测量数据。父块边缘融合带仍12地图公里，旧数据不改写。
- 两个父块完整边缘相同才允许精细邻接；否则回退共同粗边。对外部大陆粗模保留原有16格父块边。邻接块加载成功前维持粗模。父块加载结果根据当前目标过滤；旧网格与材质由既有机制释放。
- 城市标签和镜头中心优先使用实际可见三角网格高度，森林、道路和建筑沿用原来的贴地方法。状态栏报告中心网格实际采样间隔。
- 沿用同一坐标投影、高程夸张12倍、行政和政治数据、河湖、森林及静态光照。现有历史疆界并不完整，行政区是规划区。

## 审查
`Seam_GeometryArt.jpg` 和 `Seam_GeometryCompare.jpg` 来自实际导出三维网格，旧单父块对新双父块；同一中心、视野95地图公里、镜头高度4.5、太阳方向与材质。自然景观随地形重新贴地，树种选择可能受地形影响。`Tuscany_GeometryArt.jpg` 为120地图公里的行政规划视角。均CPU离线近似渲染，非GPU或Unity截图。

运行 `node tools/test_multi_near.cjs`、`node tools/test_near.cjs`。渲染复现：`node tools/export_multi_views.cjs /tmp/map018_old Seam --single-parent`，`node tools/export_multi_views.cjs /tmp/map018_new Seam`，分别运行 `python tools/render_multi.py /tmp/map018_old --only Seam --out /tmp/map018_oldimg` 与 `python tools/render_multi.py /tmp/map018_new --only Seam`。Tuscany同理。依赖numpy/scipy/Pillow/numba和Noto CJK字体。新增局部坡面图可用 `python tools/build_relief.py --missing-only` 生成；原始近景生成器默认覆盖全部Italy、Lazio、Flanders源范围，若有自行导入的数据应先备份。

## 未解决问题
未取得30/90米新DEM；几何密度不等于测量精度。精细父块覆盖有限、外缘仍衔接粗模；多个近景父块同时加载时，非近景父块仍全局使用大陆粗模，局部坡面纹理只选择镜头最近的已加载父块，其他父块使用全局坡面纹理。未实现连续无感LOD动画，仍可有LOD跳变。原始海岸、河道及历史区划需要新数据。GPU实时浏览器和Unity尚未验收，包内旧预览保留历史版本名称。第三方许可见 THIRD_PARTY.md。
