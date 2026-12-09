# 《新纪元》 MAP-007 地域建筑与聚落 v0.1
本包基于 MAP-006，完整独立运行，不需要覆盖主工程。增加六种艺术化地域风格、六种聚落类型，两级网格，以及佛罗伦萨、威尼斯、布鲁日三个特制地标轮廓，共78个 GLB 模型与252个原图集聚落的展示配置。所有模型是程序生成的低多边形战略代理，不是最终场景建筑或实测城市模型。

## 运行
完整解压后在包根目录运行 `python -m http.server 8765`，用支持 WebGL 的桌面浏览器打开 `http://127.0.0.1:8765/index.html`。选择佛罗伦萨近景，或在欧洲图上移动/缩放。立体聚落按钮可关闭模型，原地名依旧保留。视野>520地图公里不加载立体聚落；140~520显示中级，<=140显示近级。中/近景最多96/64座，模型+基础平台预算14万三角形（不含地形），按重要性和距离筛选。距离过近的微缩建筑会省略部分，保留地名逻辑。模型本体共享网格，当前尚非GPU实例化。

离线预览：`Regional_Architecture.jpg`、`Landmark_Models.jpg`、`Settlement_Types.jpg` 使用真实模型顶点和颜色的 CPU 深度缓冲渲染，背景与地台为展示用途；没有声称这些是地图实时截图。原版 WebGL 不可用时显示继承自 MAP-006 的离线地形图（不含聚落）。

## 数据
`settlements/placements.json`：原始地理位置 u/v 不变，renderU/renderV 独立展示锚点；14个原坐标位于遮罩水域像素的聚落使用4地图公里以内最近陆地像素。只用于视觉原型，港口与威尼斯必须逐个手工核对后替换，不能用于旅行、政治或地理定位。`models.json` 为网页顶点色代理数据；`glb/` 为独立模型资产。历史归属审核状态来自 MAP-003，不修改国家或政权。地域分配基于宽泛经纬度规则，不是历史文化地图。

## 复现
`python tools/build_settlements.py`（numpy、Pillow、trimesh），会覆盖自定义代理模型，请先备份。`python tools/render_settlements.py`（numpy、Pillow、Noto CJK 字体，按系统调整字体路径）。`node tools/test_settlements.cjs`、`node tools/test_layer.cjs`、`python tools/test_models.py`。
地形与清晰度限制继承 MAP-006；此前近景几何对比及测试工具保留。真实30/90米DEM仍未取得，没有修改历史地图或主仓库。
