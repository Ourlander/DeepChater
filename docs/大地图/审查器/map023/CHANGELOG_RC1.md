# MAP-023 RC1 技术变更
- 以 MAP-023 v0.1 融合包为直接基线（其数据及结构来自 MAP-022）。未合并旧MAP-006技术或动态演示。
- 新增 `art_profile.js`（冻结配置、色板、连续参数、实例淡出、固定镜头）、`art_profile.snapshot.json`（导出快照）。
- `detail.js`：引用统一坡面光照、山岩积雪与温带/地中海色彩、宏观权重和细节频段。
- `politics.js` / `strategic.js`：共用政治/行政强度与政治显示色，行政线连续权重，保留ID解码和标签碰撞。
- `landscape.js`：林地/农业独立权重、统一海色、树和道路片元淡出。`settlements.js`：近景建筑/地基片元淡出、光源集中。`static_light.js`：统一方向与阴影参数。
- `viewer.js` / `index.html`：统一相机定位、地名透明度、简洁游戏预览链接、完整审查模式。保留原接口。
- `tools/capture_art.py`：真实浏览器固定镜头、资源/错误检查、性能采样、可选MAP022对照；本环境未生成真实截图。
- `tools/test_art_profile.cjs`：连续参数、端点、调色不改源数据、材质注入模拟测试；`tools/export_integration_views.cjs --art-profile`：按配置导出；`tools/render_art_rc1.py`：CPU诊断渲染（仅欧洲、托斯卡纳、佛罗伦萨；近似，不含片元淡出/浏览器文字透明度的完全等价实现）。
- 322个 MAP-022 数据/资产文件与原包 SHA256 相同。未新增DEM、地理数据、历史归属、新动态内容。
