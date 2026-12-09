# 新纪元 MAP-008 · 政治版图与行政规划视图 v0.1

这是 MAP-007 的完整独立升级副本，优先响应“没有行政区划”的反馈。未修改主工程或旧版。不是1450年正式历史政区数据库。

## 运行
解压后，在目录中运行 `python -m http.server 8765`，用支持 WebGL2 的浏览器打开 `http://localhost:8765/`。不要直接双击 HTML（fetch 加载数据需要 HTTP）。默认显示国家旧底稿。左键拖动，滚轮缩放，右键旋转，单击地表查询。自然 / 国家旧底稿 / 行政规划 / 史实控制点四种模式。GPU 最大纹理尺寸需至少6144；不支持时保留自然地图或离线图，不代表实时交互已验收。

## 数据与渲染
- `politics/source/` 原样保存 MAP-003 的7个JSON。45个旧版政治面；49个政体目录记录；17个已核对的城市控制点；参考日期1450-09-01，不代表已确定开局。
- `politics/political_ids.png` RGB：R=政治底稿ID，G+B*256=一级规划区；`district_ids.png`：R+G*256=二级规划区，B=地方规划区。0未分配；政治255=旧底稿重叠。两张6144×3840 ID纹理，不是直接上色的图；使用线性编码、nearest、无mipmap；地图坐标与既有地形一致。
- 国家边界强于规划区线。行政规划在跨度>900显示一级，120–900显示二级，≤120优先显示18个地方区域，没有地方区时回退二级。两级旧计算格不保证严格父子嵌套；海面不画区划。规划区不授予所有权。
- `Europe_Political.jpg` 等6张图由真实MAP-007 LOD三维网格、同一套ID图和城市模型离线渲染；CPU材质近似，不是实机画面。`tools/export_political_views.cjs` / `tools/render_political.py` 可复现。
- 原包几何和高程的许可、出处仍需核实，见 `THIRD_PARTY.md` 与政治源数据manifest。未经授权不得直接作为正式发行素材。

## 复现与测试
Python需 numpy、Pillow、rasterio、affine、shapely、scipy、numba；Node 22验证过。运行 `python tools/build_political.py`、`python tools/validate_political.py`、`node tools/test_political.cjs`。离线预览：`node tools/export_political_views.cjs /tmp/political_views`，`python tools/render_political.py /tmp/political_views`（中文预览需 Noto CJK 字体）。既有地图说明见 MAP007_README.md。
