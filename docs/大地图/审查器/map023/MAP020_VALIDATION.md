# MAP-020 实际验证
- `node tools/test_settlements.cjs`: 78个模型、252条记录、2016组镜头调度通过，最大139998三角形，最多96个代理；坐标、视觉偏移、LOD与间距约束检查通过。
- `python tools/test_models.py`: 78个GLB实际重新读取，合计148540三角形（MAP-019为70088）。39个中景模型JSON未变，39个近景模型已替换。全部模型位置有限、地面高度与水平边界检查通过。
- `node tools/test_layer.cjs`: Three.js实际构造模型、地形射线检测、关闭及无地形清理通过；测试场景8个代理、18086三角形。
- `python tools/test_city_import.py`: GLB读取、限制拒绝、隔离临时目录--apply与重新读取通过。
- `node tools/test_farm.cjs`: 10201组农林优先权及田块类型检查通过；JS语法检查 viewer.js 与 export_city_views.cjs 通过。
- 281个继承地形、区划、景观、水体及中景GLB等文件 SHA256 一致（范围见 city_art_validation.json 的统计）。两处新旧视图各三份地形网格二进制（position/uv/index）完全相同。252条聚落位置JSON逐字节不变。
- 实际网格导出: Florence 26个代理49790建筑三角形；Tuscany 57个代理139660三角形；FlorenceClose 3个代理8172三角形。数量包含地台，不是屏幕内可见数。CPU实际网格渲染3张地图及3张模型图集、1张新旧对比。色彩和阴影是GPU管线近似，不是实机截图。
- 未实际验证WebGL GPU着色器编译、交互性能或Unity画质/帧率；未获得新DEM、未完成历史区划或河岸/地台衔接。其他Agent真实资产未提供，只验证导入器处理本包模型。新增艺术模型仍为低模。动态世界暂停。
