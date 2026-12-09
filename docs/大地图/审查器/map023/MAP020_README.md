# 新纪元 MAP-020 · 精细历史聚落 v0.1
完整独立的累积地图包，以 MAP-019 为基线。保持静态地图优先；没有新增人物、军队、商队、船只或动态经济。

## 运行
解压全部文件，Windows 运行 START_MAP.bat，或在解压目录执行 `python -m http.server 8765`，访问 http://localhost:8765/ 。需支持 WebGL2 的浏览器；无法运行时显示明确标注的离线预览。左键拖动、滚轮缩放、右键旋转。佛罗伦萨自然视角、托斯卡纳行政视角更新为本轮预览；其他区域的离线图可能来自旧版。

## 改造
- 39套近景战略聚落代理重建，39套中景代理完全不变。六种地域风格和六类聚落及佛罗伦萨、威尼斯、布鲁日专属代理仍然保留。
- 新增八边形城墙、城门开口、圆塔、城垛、街道和广场、烟囱、四面窗户、屋顶坡度和木构饰带。佛罗伦萨保留无完成版灯亭的穹顶轮廓，威尼斯为象征性宫殿，布鲁日保留方塔；不是历史建筑测绘。已有建筑史参考见 MAP007_INTEGRATION.md。
- 所有252条原始聚落位置、原始坐标与视觉锚点均未变，14万三角形独立建筑调度预算未变。旧版树木和农业算法、地形、区划及水系未变。由于近景代理更复杂，受预算影响的聚落选择及林地排除可能变化。
- `tools/import_city_glb.py` 提供正式代理转换：默认预检，--apply 才替换既有模型键；保持位置记录不变。仅支持静态无贴图、无透明材质的三角网格，不能用来直接导入全尺寸PBR城市。
- 新预览：Florence_CityArt.jpg、FlorenceClose_CityArt.jpg、Tuscany_CityArt.jpg、Florence_CityCompare.jpg；模型图集 Landmark_CityArt.jpg、Regional_CityArt.jpg、Settlement_CityArt.jpg。全部由实际模型CPU离线渲染，非实时Unity截图。

## 复现
`python tools/build_city_art.py`（numpy、trimesh、Pillow）；`node tools/test_settlements.cjs`；`node tools/test_layer.cjs`；`python tools/test_models.py`；`python tools/test_city_import.py`（隔离临时目录测试）；`node tools/export_city_views.cjs /tmp/map020 Florence`（也可 Tuscany、FlorenceClose），`python tools/render_city_art.py /tmp/map020 --only Florence`。渲染另需 numba、scipy 与 Noto CJK 字体。旧版预览保留，不代表新版每个地点已重新渲染。

## 限制
仍是艺术化战略微缩代理，低模非完整城市。城市地台仍为旧版方形地基，存在坡面、河流穿插；佛罗伦萨12地图公里近景中可见这一问题。港口不伪造海岸朝向，桥梁、真实街区和潟湖未重建。尚未接入其他Agent的实际建筑资产；仍没有新增真实30/90米DEM，历史政治疆界和行政区未完成历史考证。实时GPU和Unity帧率/画质未验证，第三方许可见 THIRD_PARTY.md。下一轮优先地台、河流与道路静态衔接而不是动态玩法。
