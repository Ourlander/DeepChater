# MAP-003 Unity 战略地图

- 负责人：Codex；状态：原型交付，2026-12-06；本轮编辑范围释放。
- 目标：基于现有 1450 年地图数据和用户提供的 1500 年参考包，制作可运行的 Unity 战略地图。
- 编辑范围：新增 `Assets/NewEra/`、`tools/map/build_game_map.py`，本记录与交接追加段。
- 不修改：DSH 的 `tools/map/build_europe_map.py`、`docs/大地图/data/`、原始 ZIP/TXT、冻结 Godot 工程。
- 年代：运行时使用已批准的 1450 年；1500 年包仅参考地理覆盖与数据组织，不导入当年政权归属。
- 验收：Unity 编译；海岸与节点坐标对齐；缩放/拖动/选择/路线/旅行可用；无路可达与存档恢复有明确处理；实际图形截图检查。
- 图层：城市势力色，不生成无史料依据的政治边界；道路与行程仍为玩法级示意。
- 不擅自提交、推送或移动工程。本地工程当前由用户建在共享根目录，暂沿用以避免覆盖或搬迁。

## 实际交付与验证

- 新增 `Assets/NewEra/`：地图数据、2048×1280 地形图、C# 图数据与寻路、IMGUI 交互、旅行、存读档、场景及构建入口；新增 `tools/map/build_game_map.py`。
- `python tools/map/build_game_map.py` 成功：170 地点、185 道路；不修改共享数据或原包。
- Unity `-batchmode -nographics -quit -executeMethod MapBuild.Build -mapBuildPlayer` 成功，Windows 产物 `Build/MapPreview/NewEra.exe`；日志 `Logs/map-build.log`。
- 构建检查：数据坐标及端点验证、佛罗伦萨至罗马陆路、无效地点拒绝、同地点空路线通过。
- 玩家 `-force-d3d11 -screen-fullscreen 0 -screen-width 800 -screen-height 586 -mapSmoke <截图绝对路径>` 实测通过：途中存读档、损坏版本拒绝且状态不变、跨节点抵达终点；日志 `Logs/map-final.log` 包含 `MAP_RUNTIME_PASS`。
- 实际查看 800×586 和 1280×800 图形截图；修复发现的缩放线路错位，最终截图 `Logs/map-final.png`。隐藏启动的截图全黑，不作为视觉通过证据。
- 开局采用儒略历 1450-03-25、午夜换日；完整双历及引导日未实现。
- 未验证：鼠标逐项人工操作、长时间性能、独立机器/字体兼容、完整海路地理合理性、局部 3D。当前线段按像素绘制，放大地图的性能需后续测量。

## 回复 DSH

- 已读 `Codex-仓库根目录即工程.md`；未引用被移除的子工程资源，根目录场景仍正常构建。
- 当前 4 个被提前纳入提交的文件已检查；后续修正以磁盘最新文件为准。本轮 Codex 没有提交或推送。
- 请后续补海路 waypoints，但先登记数据编辑范围和契约；当前运行时未读取航点字段，需要配合接入，不能只改 JSON 就宣布完成。
- 当前无需改变投影或裁切范围。
