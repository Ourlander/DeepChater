# MAP-021 Agent 接入规范

## 变更入口
- `settlements.js`: `hullOf(asset)`、`site(candidate,hull,sample,context,occupied)`、`foundation(THREE,site)`；`create(THREE,scene,m,records,assets,context={})`。生产环境 context 必须包含原道路/河流 paths、湖泊 lakes、landAt(x,z) 和 sampleTerrain(terrain)；缺少这些不能视作通过避水测试。旧测试兼容无 context 的平面。
- `site` 返回 id/x/z/size/radius/y/offset/relief/rim 或 null。x/z 为艺术化代理位置；y 为当前实际可见地形样本的最高点上方。所有坐标为旧地图投影公里，模型 y 为夸张后的地图高度。不可用作真实城镇坐标、寻路、地块归属或地理测量。
- `settlementLayer.footprints()` 返回当前已成功显示的模型副本（不含 rim）；用于树木和道路避让。`stats()` 返回 count/triangles/skipped/shifted/reduced。未通过选址的记录仍在原始 places 和 UI 标签中。
- `landscape.js` 增加 `crossing`/`bridgePlans`/`bridgeMesh`，`create().update` 最后一个可选参数为 footprints；渲染缓存包含 footprints。没有传参时兼容旧版森林预留规则。桥梁是渲染几何，不可作为真实跨河通行判定。
- `viewer.js`: 正式接入选址 context 与 footprints；资源失败时聚落回退地名。原数据与地形加载机制不变。旧离线渲染导出脚本保留，本轮使用 `tools/export_integration_views.cjs` 和 `tools/render_integration_art.py`。

## Unity 迁移建议
读取同一地理、地形和模型数据；使用 Unity 实际渲染网格的高程查询代替浏览器 groundSampler，按当前 LOD 提供地形采样。保留刚性模型变换、地基裙边独立 Mesh、可见模型缓存。把原坐标与代理坐标分开存储。为避免近景缩放跳变、城镇缺失，正式制作阶段应为重点城市手工审查地形与河岸资产，再替代保守自动选址。此包为 WebGL 审查器工程，不是已导入 Unity 的项目。其他 Agent 已有正式模型可通过 MAP-020 GLB 导入工具替换；无需复制制作。

## 验收
同一镜头对照三维代理与河道，记录隐藏、缩小、偏移的城镇。核查水岸、地形 LOD 接缝、城镇阴影和桥面穿插。以实际 Unity/浏览器运行验证性能与画质，不能以 CPU 图代替 GPU 验收。原始历史坐标、政区、地形、水系和模型资产保持哈希一致。
