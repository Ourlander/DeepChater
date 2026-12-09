# 新纪元 MAP-023 RC1 · Renaissance Art Direction & Visual Integration
**文艺复兴战略地图美术融合与视觉重构。候选完整工程，未完成GPU/Unity验收。**

以 MAP-022 技术骨架与 MAP-023 v0.1 融合版为基础，吸收MAP-006的美术设计规则。全部数据、连续地形、现有行政区划、森林、水系、田野、建筑与静态桥梁保留。未添加军队/商队/动态水纹。暂不进入 MAP-024。

## 运行
解压完整目录，双击 `START_MAP.bat`，或执行 `python -m http.server 8765`；浏览器访问 `http://localhost:8765/`。需要 Python 和可用 WebGL2 的浏览器。`index.html?view=game` 为精简游戏预览，`index.html` 为完整审查器。左键拖动，滚轮缩放，右键旋转，点击查询。若无法建立WebGL2，界面显示明确标注的离线图，不是实时互动。

## 文档与复现
- `ART_BIBLE_v1.0.md`：美术规范候选；`art_profile.js`：权威配置，`art_profile.snapshot.json`：工具用导出快照。
- `INTEGRATION.md`：接口与接入约束；`VALIDATION.md`、`PERFORMANCE_REPORT.md`、`CHANGELOG_RC1.md`：测试、限制和变更记录。
- `node tools/test_art_profile.cjs`；其他继承回归测试见 VALIDATION。更新快照：`node -e "require('fs').writeFileSync('art_profile.snapshot.json',JSON.stringify(require('./art_profile.js').profile,null,2)+'\\n')"`。
- `python tools/capture_art.py --out visual_review_actual --baseline /path/to/MAP022 --chromium /path/to/chromium`：实际GPU环境固定镜头采集；不以旧图替代。
- 新离线诊断图：`Europe_RC1Terrain.jpg`、`Europe_RC1Political.jpg`、`Europe_RC1Administration.jpg`、`Tuscany_RC1Administration.jpg`、`Florence_RC1Terrain.jpg`；`Europe_RC1_CPUCompare.jpg` 为同大陆相机的MAP022留档与RC1 CPU图对比。其余图片是历史版本留档。离线重现：`node tools/export_integration_views.cjs /tmp/maprc Europe --art-profile`（另两地 Tuscany、Florence 同理）；`python tools/render_art_rc1.py /tmp/maprc`，需要 NumPy/SciPy/Numba/Pillow 与本地 Noto CJK 字体。

## 限制
本版是独立 WebGL2 审查器而非 Unity 工程。真实着色器与实机画质未验收，当前环境默认及软件WebGL2探测均失败。未新增真实DEM或历史疆界，原地图范围裁切、未定归属、艺术化植被及城市比例仍需处理。CPU图不完全等价于GPU渲染；未生成其余固定地区的实际新截图。四级权重连续，但既有LOD、水面网格、标签布局存在离散切换；实例片元淡出在GPU尚未验收。必须先完成实际验收再冻结正式美术基线。
