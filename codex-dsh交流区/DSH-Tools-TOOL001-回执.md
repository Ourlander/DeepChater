# DSH-Tools / TOOL-001 回执

任务：新纪元聚落工具箱（New Era Settlement Kit）Unity Editor 插件 V0.1  
负责人：DSH-Tools  
接单 / 完成：2026-12-07  
状态：**V0.1 已实现并自测通过，待 Codex 复核接入**（未提交、未推送）

## 1. 接单、范围与结论

已读 `AGENTS.md`、`协作交接.md`、任务书、任务索引、`Codex-ART029` 报告，以及 `BuildingTemplateDefinition`、`BuildingTemplateInstance`、`VillageLayout`、`VillageExpansionBuild` 源码。

- 只做编辑器生产工具：建筑资产浏览、单个 Prefab 安全放置、基础检查与 JSON 报告；没有做模型、玩法、存档、地图生成或美术验收。
- 只写 `Assets/NewEra/Tools/SettlementKit/**`（含必要新 meta）与本文；没有使用 `tools/settlement-kit/**`。
- 没有修改现有场景、Prefab、模型、材质、定义、`VillageLayout`、`Assets/NewEra/Editor/` 既有构建器、`Packages`、`ProjectSettings`、根 `.gitignore`、`AGENTS.md`；没有恢复根 `README.md`。
- 根 `协作交接.md` 的 TOOL-001 段**未改**（不在本次允许路径），请 Codex 复核时更新。

**结论**：Unity 6.3（`6000.3.29f1`）批处理编译通过，自测 `SETTLEMENTKIT_SELFTEST_PASS checks=136 failures=0`，进程退出码 0；现有资产 564 个文件哈希前后一致。Scene View 鼠标/按键与窗口布局仍需人工验收。

## 2. 最终交付文件

```text
Assets/NewEra/Tools/
  Tools.meta                       （Unity 生成的新文件夹 meta）
  SettlementKit/
    README.md                      （使用说明、规则、计数口径、限制）
    README.md.meta
    Editor.meta
    Editor/
      SettlementKitInfo.cs         （版本/名称常量）
      SettlementKitJson.cs         （无第三方依赖的 JSON 写入器）
      TemplateCatalog.cs           （从 BuildingTemplateDefinition 读取/去重/冲突）
      PlacementService.cs          （场景守卫、地面/平面解析、实例化、UniqueName、Undo）
      PlacementController.cs       （Scene View 预览、Q/E 旋转、G 贴地、Esc/点击）
      SettlementKitWindow.cs       （三个页签的 EditorWindow 与菜单入口）
      AssetCheck.cs                （缺失脚本/材质/Mesh、统计、JSON 文档）
      SettlementKitSelfTest.cs     （批处理自测与菜单自测入口）
      *.cs.meta
    Tests.meta
    Tests/
      README.md / README.md.meta
      Fixtures.meta
      Fixtures/BrokenAsset.prefab  （故意缺材质/缺 Mesh）
      Fixtures/NoCollider.prefab   （故意无 Collider/LOD）
      Scenes.meta
      Scenes/SettlementKitPlacementTest.unity （3 个现有 Prefab 实例的放置验收场景）
  ```

共享文件仅：`codex-dsh交流区/任务索引.md` 的 TOOL-001 条目（登记与结果）；新文件 `codex-dsh交流区/DSH-Tools-TOOL001-回执.md`。  
本地证据（已被 `.gitignore` 忽略）：`Logs/SettlementKit/`。

## 3. 菜单入口与 3 步最短流程

- 主窗口：`NewEra/Tools/Settlement Kit`
- 自测菜单：`NewEra/Tools/Settlement Kit Self Test`

1. 「建筑资产」搜索或选择总装 Prefab；行右侧「定位」或详情「定位资源（Project）」选中/Ping Prefab，「选中定义（Inspector）」查看定义。
2. 「安全放置」→「进入放置模式」；Scene 视图指向地面，左键确认；`Q/E` 旋转（Shift 1°）、`G` 切换贴地/参考平面、`Esc` 取消。
3. 「基础检查」选当前选择或指定对象 →「扫描并导出 JSON 报告」；窗口显示统计、问题与报告路径。

## 4. 已实现

### A. 建筑资产浏览器

- 用 `AssetDatabase.FindAssets("t:BuildingTemplateDefinition")` 读取现有定义，无第二份手抄目录；按总装 Prefab 去重。
- 列表显示名称、稳定 ID、footprint、阶段数、`artApproved`、冲突摘要；空 footprint/阶段显示「未知/未填写」。
- 同 Prefab 多定义合并一行并 warning（`NK-CATALOG-004`）；同 ID 指向不同 Prefab 为 error（`NK-CHECK-006`）；缺 Prefab 定义保留为未知条目并 error（`NK-CATALOG-002`）。
- 默认不把 `Parts/` 部件当建筑；定义指向 Parts 时 warning。
- 预览用 `AssetPreview` + 占位说明，只在加载中重绘；不逐帧扫描工程。
- `artApproved=false` 只显示，不禁止使用，不自动改写。

### B. 安全场景放置

- 禁用条件：Play Mode/切换、Prefab Mode、无活动/未加载场景、场景文件只读或位于 `Packages/`、目标不是工程内 Prefab、正在编译。
- 预览对象 `HideFlags.HideAndDontSave`，所有 Collider 禁用；确认/取消/关窗/进 Play Mode/脚本重载/切场景都销毁预览；实测不抬高场景 dirty。
- 射线跳过触发器、Ignore Raycast 层、隐藏编辑器对象和预览自身；无地面时拒绝，不返回兜底坐标；支持关闭贴地后的参考平面模式与高度偏移。
- `PrefabUtility.InstantiatePrefab` 保持 Prefab 关联与原始缩放，只设置位置/Y 轴朝向；不按 footprint 拉伸。
- 实例名 = `Prefab名_8位随机后缀`，不复制定义 ID；场景内重名自动重生成。
- 创建接入 Undo（`Ctrl+Z` 撤销整次放置）；工具不提供自定义变换/删除命令，场景内变换/删除走 Unity 原生 Undo。
- 不自动保存场景、不 Apply Prefab、不改源 Prefab、不自动创建运行时组件。

### C. 基础资源检查与 JSON

- 确定性规则：缺失脚本 `NK-CHECK-001`（error）、缺失材质 `NK-CHECK-002`、缺失 Mesh `NK-CHECK-003`、无 Collider `NK-CHECK-004`（hint）、无 LODGroup `NK-CHECK-005`（hint）、重复定义 ID `NK-CHECK-006`、网格三角形不可读 `NK-CHECK-007`（hint）。
- 统计：GameObject/渲染器/唯一 Mesh/材质槽位/缺失材质槽位/唯一材质/LODGroup 与逐级三角形/Collider。
- 计数口径：`trianglesAllRenderers` 含所有 LOD；`estimatedVisibleTriangles` = 非 LOD + 每个 LODGroup 的 LOD0，明确标注“估算，非实测帧开销”。
- 报告含工具 ID/版本、Unity 版本、生成时间、扫描范围、目标 GUID/工程内相对路径/GlobalObjectId、统计、问题严重度与规则 ID、工程级问题、汇总、7 条计数口径；实测无绝对路径/用户名。
- 只扫描当前选择或指定对象；导出时才做一次定义扫描，不每帧扫描全工程。V0.1 不做自动修复。

## 5. 未实现 / 明确不做

- V0.2 布局导出/导入、V0.3 风格标签/组合预设、V0.4 批量预览/预算/可达性：未开始。
- 不做自动村庄生成、批量粗糙房、Blender 替代、批量 UV/蒙皮、自动“商业级优化”。
- 不重写玩家/交互/建造/存档；不修改 `VillageLayout`；不抓取 Asset Store、不联网、不购买、不提交/推送。
- 首版一次只放一个 Prefab，不做随机刷满地图。

## 6. 实际测试环境与命令

- Unity：`F:\Unity\6000.3.29f1\Editor\Unity.exe`，版本 `6000.3.29f1`，URP，Windows。
- 工程：`F:\文艺复兴游戏开发`，Git `main`，未新建第二工程/未启动第二实例。
- 开始前已检查无 Unity/Blender/NewEra 进程；本轮占用 Unity，结束后已释放（见第 9 节）。
- 实际批处理入口：

```powershell
$p = Start-Process -FilePath "F:\Unity\6000.3.29f1\Editor\Unity.exe" -ArgumentList @(
  '-batchmode',
  '-projectPath','F:\文艺复兴游戏开发',
  '-executeMethod','NewEra.Tools.SettlementKit.SettlementKitSelfTest.RunAll',
  '-logFile','F:\文艺复兴游戏开发\Logs\SettlementKit\selftest.log'
) -PassThru
$p.WaitForExit()
```

等价直接命令：

```powershell
& "F:\Unity\6000.3.29f1\Editor\Unity.exe" -batchmode `
  -projectPath "F:\文艺复兴游戏开发" `
  -executeMethod NewEra.Tools.SettlementKit.SettlementKitSelfTest.RunAll `
  -logFile "F:\文艺复兴游戏开发\Logs\SettlementKit\selftest.log"
```

最终结果：**Unity 退出码 0**，日志标记 `SETTLEMENTKIT_SELFTEST_PASS checks=136 failures=0`。

## 7. 实际结果（不是仅编译）

| 项目 | 结果 |
| --- | --- |
| 编译 | `Assembly-CSharp-Editor` 成功；窗口/工具均编译进 Editor 程序集，无运行时对 `UnityEditor` 的依赖 |
| 目录读取 | 15 个定义 / 去重后 15 个总装；现有目录 0 error |
| 跨目录资产 | 教堂 `/Church/`、铁匠铺 `/BuildingTemplates/`、酒馆 `/Tavern/`、小屋/井 `/VillageBatch/`、谷仓 `/Granary/`、摊位 `/Market/` 均读到 |
| Parts | 未被当作总装建筑 |
| `artApproved` | 保持 `false`，未被自动改写 |
| 故障资源 | 缺失材质、缺失 Mesh 均报 error；无 Collider/LOD 只报 hint；缺 Prefab 定义 report error |
| 重复 ID | 同 ID 不同 Prefab → error；同 Prefab 多定义 → 合并一行 + warning；测试后清理并确认恢复 |
| 放置 | 教堂/铁匠铺/石井 3 种实例化，Prefab 关联与原始缩放正确；唯一命名正确 |
| 保存/重开 | 测试场景保存并真正卸载后从磁盘重开，3 个实例位置/旋转/缩放/Prefab 关联全部一致 |
| Undo/Redo | 创建 → Undo 移除 → Redo 恢复 → 再 Undo 移除，3 项通过 |
| 预览/取消 | 预览对象隐藏、Collider 禁用、可定位；Dispose 后无残留；实测预览创建/取消前后 `scene.isDirty` 均 `false` |
| 射线规则 | 触发器、隐藏编辑器对象被跳过；无地面时拒绝且不返回兜底坐标；参考平面模式正确 |
| 旋转 | `+15°`、`-15°`、跨 360° 归一到 `5°` 通过（纯函数；按键本身需人工） |
| JSON | 写出 5294 字节；`JsonUtility` 重新解析成功；target=2、projectIssues=4、计数口径 7 条；无绝对路径/用户名 |
| 原资产完整性 | `Assets/NewEra` 下除工具目录外 564 个 `.prefab/.unity/.asset/.mat/.fbx` 哈希前后一致 |
| 残留检查 | 场景内无 `__SettlementKitPreview_*` 残留 |

测试过程中发现并修复的问题：

1. 首轮编译失败：普通类 `TemplateEntry`/`PlacementPreview` 误用 `!`；改为 `== null`。
2. Unity 6.3 无公开 `EditorSceneManager.IsSceneEditable`；改为检查场景文件只读属性/`Packages/` 路径，Prefab Mode 与 Play Mode 单独守卫。
3. 自测首轮 `NK-CATALOG-002` 只进条目、未进 `projectIssues`；已修 `TemplateCatalog`，JSON 现在包含缺 Prefab 定义错误。

未写“通过”日志凑结果：以上为 Unity 实际批处理输出；Scene View 鼠标操作没有用自动化冒充。

## 8. 证据路径（本地，已被 gitignore）

- `Logs/SettlementKit/selftest.log`（完整 Unity 日志，48571 字节）
- `Logs/SettlementKit/selftest-result.txt`（136 条 PASS/FAIL + NOTE）
- `Logs/SettlementKit/selftest-check.json`（实际导出的报告，5294 字节）
- `Logs/SettlementKit/placement-test.png`（1280×960，8672 种颜色非空白；教堂/铁匠铺/石井放置场景）
- 可复查场景：`Assets/NewEra/Tools/SettlementKit/Tests/Scenes/SettlementKitPlacementTest.unity`

## 9. Unity 占用与释放

- 2026-12-07 已在任务索引 TOOL-001 条目登记占用；启动前确认无 Unity/Blender/NewEra 进程，未启动第二实例、未删除锁文件。
- 最终 Unity 批处理退出码 0；`UNITY_EXIT=0`，`Get-Process Unity` 无结果，已释放。
- 没有 Git 提交、推送、分支、合并或工作区清理。

## 10. 未验证 / 需人工验收

1. Scene 视图真实鼠标移动与左键确认、`Q/E` 按键、`G`、`Esc` 取消、窗口三页签布局与预览图显示——批处理无法模拟。
2. Play Mode、Prefab Mode、只读场景的禁用路径：代码有守卫，未在批处理中实测；只读检测覆盖文件只读属性与 `Packages/`，未覆盖版本控制“未 checkout”状态。
3. 缺失脚本规则 `NK-CHECK-001`：没有构造缺失脚本故障资源（删除脚本会破坏工程编译），本轮只做实现与真实资产回归，未用故障样本触发。
4. 真实美术质量、LOD/碰撞预算是否合理：工具只报事实，不替代美术审查；`artApproved` 未改。
5. 预览图在首次打开时可能异步加载；已做占位且不反复扫描，但视觉体验需人工看。

## 11. 给复核者的入口

1. 打开 `NewEra/Tools/Settlement Kit`，确认三个页签与 15 个条目。
2. 在任意可编辑场景试放 1 个 Prefab，检查 Prefab 关联/缩放/Undo/Esc；不要保存测试场景（工具不会自动保存）。
3. 选中若干 Prefab 跑「扫描并导出 JSON」，对照 `Logs/SettlementKit/selftest-check.json` 的规则与计数口径。
4. 自测可重跑：`NewEra/Tools/Settlement Kit Self Test` 或第 6 节批处理命令。
5. 复核后由 Codex 决定接入；本回执不宣称整个游戏、村庄或美术管线完成。
