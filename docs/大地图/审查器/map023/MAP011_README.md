# 《新纪元》MAP-011 · 静态地图美术 v0.1
基于 MAP-010 的独立完整网页原型。按用户要求暂停动态人物、军队、商队、船只、经济等地图动态开发。本轮仅优化现有静态地图材质与植被分布；原始地理、行政、聚落、资产文件不变，不修改原仓库。

## 运行
解压，进入本目录执行 `python -m http.server 8765`，在支持 WebGL2 的浏览器打开 http://localhost:8765/ 。点击托斯卡纳、佛罗伦萨、博登湖，然后切换自然/行政规划模式。左键拖动、右键旋转、滚轮缩放、单击查询。政治图层需支持6144像素纹理；GPU实际运行未验收。

## 本轮变化
- 森林：统一世界坐标上的连续林团权重，在树木布置与地表材质共享；近景树木候选间距0.22→0.19地图公里，中景0.55→0.46；树冠更大，仍限制8500棵，不等于真实树木密度。艺术化算法，不是历史土地利用。
- 山丘与田野：基于实际网格法线的坡面光照也作用于农田，不再以平面田野完全替换山坡明暗；陡坡农田权重下降，林地与田野互相排斥。没有添加真实高程或改变地形几何。
- 行政图层：近景国家填色混合权重0.46、行政规划0.29，随缩小逐步提高至0.80/0.42；边线与水系优先级保留。边界仍是旧栅格近似，不是新考证或矢量化成果。
- 预览：模式切换时离线回退保留已选地区；新生成4张实际网格CPU渲染和2张对照图。其他旧图是继承的历史预览，不代表本轮渲染。

## 复现
`node tools/test_static_art.cjs`、`node tools/test_landscape.cjs`、`node tools/test_political.cjs`、`node tools/test_nature_upgrade.cjs`、`node tools/test_water.cjs`、`node tools/test.cjs`。
`node tools/export_landscape_views.cjs /tmp/map011_views` 后 `python tools/render_landscape.py /tmp/map011_views`（numpy/scipy/Pillow/numba、Noto CJK）。CPU着色近似并非实时截图。

见 STATIC_ACCEPTANCE.md、INTEGRATION.md、VALIDATION.md。旧地理精度、缺失边界和低多边形建筑仍需解决。不开启动态开发直到用户确认静态地图方向。
