# 新纪元 MAP-023 RC2 · 城镇层级、道路与行政区划
完整独立 WebGL2 地图审查器；基于 RC1。静态地图优先，不加入动态系统。保留地图投影、原始 DEM、地理坐标、行政 ID、全部原有地图资产与 LOD。新渲染效果来自实际代码与网格，非 AI 概念图。

## 运行
解压整个目录；双击 START_MAP.bat（Windows）或执行 `python -m http.server 8765`，访问 http://localhost:8765/ 。需要 Python 和支持 WebGL2 的浏览器。`index.html?view=game` 为精简游戏预览，默认入口为完整审查器。左键拖动，滚轮缩放，右键旋转，选择自然/政治/行政规划模式，点击查询。无 WebGL2 时显示明确标注的离线预览，不可交互。

## RC2 变化
- 聚落规模以实际凸包占地半径为基准，六种类型分别设定目标；安全选址可缩小或仅保留标签；首府附近的普通城市、港口受首府实际半径约束。历史记录与原始坐标不变。
- 主道、次道、小径使用不同宽度的土色路肩与浅色路面；树林避让路廊，沿既有路线渲染，不新造路线。
- 行政区采用源 ID 邻接图分配的 12 色色板；近景填色明显增强，区划边线增加对比度。政治模式仍使用原政体配色，远景自然模式不加行政色。
- ArtProfile 仍为权威配置，保持连续四级权重。新配置包含 districtPalette、settlementRadii、roadStyles。

## 复现与测试
`node tools/test_rc2.cjs`；`node tools/test_art_profile.cjs`；`node tools/test_settlements.cjs`；`node tools/test_political.cjs`；更多见 VALIDATION.md。
`python tools/build_zone_colors.py` 以已有 ID 纹理重建邻接色板，不改 ID 文件。更新配置后用 `node -e "require('fs').writeFileSync('art_profile.snapshot.json',JSON.stringify(require('./art_profile.js').profile,null,2)+'\n')"` 同步快照。
实际网格导出：`node tools/export_integration_views.cjs /tmp/maprc2 Florence --art-profile`（同理 Tuscany、Europe；FlorenceClose 用不带 --art-profile 的命令）；`python tools/render_art_rc2.py /tmp/maprc2`（需 NumPy、SciPy、Numba、Pillow、Noto CJK 本地字体）。
新离线图：Europe_RC2{Terrain,Political,Administration}.jpg、Tuscany_RC2{Terrain,Administration,Compare}.jpg、Florence_RC2{Terrain,Administration,Compare}.jpg。其余图片为历史留档。实际浏览器验收：`python tools/capture_art.py --out visual_review_actual --baseline /path/to/MAP022 --chromium /path/to/chromium`。

## 限制
现有 WebGL2 环境未通过实际渲染验收，RC2 不冒充已验证 GPU/Unity 版本；CPU 图为诊断用。没有新增高程、历史疆界或人口数据。规划区不是历史行政领地，目标城镇半径是地图美术参数，不是历史面积。部分聚落仍因安全落点限制缩小或隐藏，首府之间不强制同大小；道路仍有原路线折角、局部重叠及未解决的河岸衔接。未将生成式 AI 概念图加入工程。未上传仓库。
