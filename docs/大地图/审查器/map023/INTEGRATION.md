# MAP-023 RC2 工程接入规范
使用本完整独立包，不混用其他 MAP-023 分支文件。接入方可直接继承地图数据和模型。禁止用 MAP-006 替换 MAP-022 架构、扩大范围、回写艺术坐标或改地理ID。动态系统暂停。

## API
`MapArt.profile` 深冻结权威配置；`weights(span)` 以对数视野 smoothstep 插值；`visibility(span)` 对建筑、森林、道路线应用既有预算内的淡出；`tint(mode,span)`；`country(p)` 返回独立RGB数组；`labelOpacity(kind,span)`；`fadeMaterial(mat)` 返回权重 setter。Node 使用 require，浏览器在各地图模块前加载 art_profile.js。修改配置后重新导出快照及运行测试。`viewer` 的 camera/交互、LOD、区划点击、数据契约沿用旧版。

材质注入顺序保留：detail→political/landscape→water→static_light（实际 landscape 在政治前混合覆盖，水在政治后混合，参见 install）。`dcSunDir`、`dcAtlasRelief` 在基础层声明，政治和景观共享；不得改 ShaderChunk 版本或重复声明。新的实例淡出只影响显示，不改变场景位置/物体数据。既有 static light 的阴影只在近景工作，淡出区间主要在其关闭区间内；交界需实测。原纹理采样器数量不增加。保留低能力回退和旧版资源管理。

## 验收
先运行 Node 及资产校验，再在实际GPU运行 `tools/capture_art.py`，按 Art Bible 同条件审查；捕获无错误仍须人工签核。Unity需自行移植材质参数、投影、标签、相机、资源流式加载并做真实GPU测试；不得用CPU离线图冒充实机。详见 MAP022_INTEGRATION.md 及历史文档。

## RC2 接口增补（以本节为准）
- `MapArt.profile.settlementRadii`：单位为渲染地图公里的凸包半径；`SettlementLayer.targetRadius(kind,span)` 和 `assetRadius(asset)` 分离资源尺寸与规模等级，安全落点返回实际 `radius`、`kind`；原坐标、kind、ID 只读。普通城市/港口在已放置首府附近受其实际半径约束。
- `MapArt.profile.roadStyles` / `LandscapeLayer.roadStyle(kind,span)`：三类道路的半宽、路肩和路面；维持 18,000 段预算，每段由 2 三角形变为 6（河流原为 6）；树冠避让带扩大，近景森林数可能减少。原始路径及拓扑不变，桥梁宽度同步适配；不可将渲染宽度当通行能力。
- `MapArt.profile.districtPalette`：由 `tools/build_zone_colors.py` 生成，JSON 镜像 `politics/zone_colors.json`；全局及局部有效区域邻接图共 3651 个已着色区，L1 与 L2/地方独立索引。`dcPalette` 由 256x1 扩展到 256x23（同一采样器）；第0行为政体，其余为区划；L1 偏移4608，地方偏移4096。区划颜色仅行政模式使用；未定/争议归属不着区划色。原 `pick` 与 `decode` 接口不变。
- `zoneMix` 与 `administration` 为连续视野参数，旧的 L1/L2/local 切换阈值不变；标签延长显示范围至165，但取决于局部图层可用性。保持远景地图风格。不可宣称 GPU 编译通过；先在可用 GPU 跑固定镜头验收，再考虑正式冻结。
