# MAP-023 Fusion 接入规范
使用本完整包替代 MAP-022 的浏览器审查器，不要混合覆盖不同 MAP-023 分支。本版保留原地理数据、坐标、ID、近景资产、桥梁和避水规则，不向地理数据库回写显示用坐标或艺术化颜色。

变更文件：detail.js、politics.js、landscape.js、strategic.js、viewer.js、index.html；离线生成工具 tools/render_atlas.py；标签回归 tools/test_strategic.cjs。原 MAP-022 文档以 MAP022_* 留档。

- 远景风格系数 `dcStrategicFar` 由 span 300–1800 地图km 的 smoothstep 得到；`dcAtlasRelief` 在基础地表着色中声明，政治着色随后引用，海洋着色最后叠加。不要打乱既有材质注入顺序。政治填色函数在 JS 两处保持同一参数范围，近景仍使用原有强度。
- 标签 `style()` 新增可选 serif 字段。布局仍基于实际文字度量、屏幕碰撞、原地理坐标；注意系统宋体/衬线字体回退。
- UI 保留既有按钮 ID、data-mode 和 data-preset，采用原生 details 收纳。无动态单位或动态水纹。
- Unity 接入方需自行移植材质与标签排版、验证真实 shader 编译、不同显卡、分辨率、旋转和缩放。不得把 CPU 渲染图当作实机截图。地理、LOD、聚落、水体接入协议详见此前 MAP022_INTEGRATION.md 和更早留档。
