# MAP-023 RC1 工程接入规范
使用本完整独立包，不混用其他 MAP-023 分支文件。接入方可直接继承地图数据和模型。禁止用 MAP-006 替换 MAP-022 架构、扩大范围、回写艺术坐标或改地理ID。动态系统暂停。

## API
`MapArt.profile` 深冻结权威配置；`weights(span)` 以对数视野 smoothstep 插值；`visibility(span)` 对建筑、森林、道路线应用既有预算内的淡出；`tint(mode,span)`；`country(p)` 返回独立RGB数组；`labelOpacity(kind,span)`；`fadeMaterial(mat)` 返回权重 setter。Node 使用 require，浏览器在各地图模块前加载 art_profile.js。修改配置后重新导出快照及运行测试。`viewer` 的 camera/交互、LOD、区划点击、数据契约沿用旧版。

材质注入顺序保留：detail→political/landscape→water→static_light（实际 landscape 在政治前混合覆盖，水在政治后混合，参见 install）。`dcSunDir`、`dcAtlasRelief` 在基础层声明，政治和景观共享；不得改 ShaderChunk 版本或重复声明。新的实例淡出只影响显示，不改变场景位置/物体数据。既有 static light 的阴影只在近景工作，淡出区间主要在其关闭区间内；交界需实测。原纹理采样器数量不增加。保留低能力回退和旧版资源管理。

## 验收
先运行 Node 及资产校验，再在实际GPU运行 `tools/capture_art.py`，按 Art Bible 同条件审查；捕获无错误仍须人工签核。Unity需自行移植材质参数、投影、标签、相机、资源流式加载并做真实GPU测试；不得用CPU离线图冒充实机。详见 MAP022_INTEGRATION.md 及历史文档。
