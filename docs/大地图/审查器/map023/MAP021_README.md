# 新纪元 MAP-021 · 聚落与自然地形融合 v0.1
完整独立累积地图包。基于 MAP-020，保留静态开发方向；无人物、军队、商队、船只、动态经济或其他动态模拟。

## 运行
解压全部文件，Windows 运行 START_MAP.bat；或在解压目录运行 `python -m http.server 8765`，浏览器打开 http://localhost:8765/。需支持 WebGL2。左键拖动、滚轮缩放、右键旋转。切换自然、政治、行政规划、史实控制点。实时环境失败时显示明确标注的离线图。佛罗伦萨、托斯卡纳行政、威尼斯近岸预览更新；其他区域仍可能显示旧预览。

## 本轮改造
- 使用 78 个现有模型的水平凸包（向外扩 4.5%），替换固定方盒底座。沿轮廓每约 0.16 地图公里采样，内部补充网格采样；刚性模型位于采样最高点上方 0.012，轮廓侧裙向下到地表。不是对原 DEM 的平整或改写。
- 视觉锚点候选：原视觉位置及 0.4/0.8/1.2/1.6 地图公里环形候选、100/82/66/52/40% 原模型比例。按位移加比例惩罚排序，检查河道、湖泊、海陆覆盖、采样地形起伏及其他实际聚落。无法满足时保留原地名、隐藏三维代理。所有原始聚落编号、历史坐标及旧视觉锚点保持不变。偏移上限相对于 MAP-020 的 renderU/renderV，而非历史点（部分海岸旧锚点本身已有视觉偏移）。
- 地基及模型共同受 14 万三角形预算约束；缓存基于实际候选及地形网格 ID。地形分块或缩放变动可能触发重新选址。未实现位移动画，位置可能跳变。
- 森林避让实际选中模型的水平轮廓包围圆，增加与树冠尺寸相关的余量。道路渲染段按实际城市范围裁减；原始道路数据保持不变。没有保证每条道路直达城门。
- 近景的道路/河流现有线交点生成静态桥梁代理（斜交角、坡度、水陆、城镇与重复交点过滤；近景加载区最多48座），包含桥面、侧栏、两端斜坡。不是历史石桥考证，也不增加可通行路网或动力学。
- 预览 `FlorenceClose_IntegrationArt.jpg`、`Florence_IntegrationArt.jpg`、`Tuscany_IntegrationArt.jpg`、`Coast_IntegrationArt.jpg` 和 `Florence_IntegrationCompare.jpg`：由实际网格导出并 CPU 离线渲染，非 AI 概念图或 Unity 实机截图。

## 复现
`node tools/test_site_integration.cjs`；`node tools/test_layer.cjs`；`node tools/test_settlements.cjs`。导出：`node tools/export_integration_views.cjs /tmp/map021 FlorenceClose`（另支持 Florence、Tuscany、Coast）。渲染：`python tools/render_integration_art.py /tmp/map021 --only FlorenceClose`。渲染依赖 numpy、scipy、numba、Pillow、Noto CJK 字体。原始生成工具和 MAP-020 文档保留。

## 限制
目前地图仍是战略微缩代理。地基只做有限点采样，不保证每个三角面的精确接触；遇到陡坡可能有明显侧裙。城市可能缩小或偏移（佛罗伦萨12/35地图公里视野：模型比例40%，相对旧视觉锚点移动0.8地图公里），一些聚落没有安全模型落点。道路裁减可能留出断口，桥面为符号化代理，不是精确历史桥梁；尚未实现真实河谷、码头、港池、道路城门逐一匹配或完整城市街区。未获得新 DEM 或历史疆界数据，未验证 GPU 着色器实际编译、浏览器运行帧率、Unity 画质/性能。详见 VALIDATION.md。动态系统暂停。
